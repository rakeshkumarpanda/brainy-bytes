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
<h3>The demo that worked</h3>
<p>A salesman shows a robot that folds shirts. He puts a shirt down, the robot folds it, everybody claps. You buy it. At home you find out: it can do white shirts in size M that are lying straight. Yours are colourful and crumpled.</p>
<p>The demonstration was not a lie. It showed one shirt. You wanted to know what happens with your shirts, and how often. A great many AI projects begin with this demonstration and end six months later in disappointment.</p>
<p>Evaluation means finding out before buying. You take a hundred shirts from your own wardrobe, crumpled as they are, and count.</p>
{wwh('Evaluation is systematic measurement of an AI system’s quality and safety on representative test sets with agreed metrics and thresholds.',
     'It turns “seems fine” into numbers that can block a bad release, show progress and give evidence to auditors and regulators.',
     'Build a frozen test set from real tasks, choose metrics for quality and safety, compute confidence, compare versions properly, and run it as a release gate.')}
<h3>How it differs from red teaming</h3>
<p>The red team tries to break the robot. It gives it a wet towel and a fur coat. Evaluation asks how it does with an ordinary Monday. The first gives you a list of weaknesses. The second gives you a number: 84 of 100. You need both, and they answer different questions.</p>
{risk('Judging by demos or by a handful of examples hides failures. A model that looks better on 50 questions may be no better at all, and a fix for one problem can quietly make another worse.')}
<h3>Where do the shirts come from</h3>
<p>The heart of an evaluation is not the software. It is the collection of cases, called a test set. It should look like real life. So take real questions from your customers, with names removed, with spelling mistakes, half sentences and anger.</p>
<p>Make sure that the rare and important things are included. If 1 in 200 customers reports a gas leak, there will perhaps be none among 100 random cases. So add ten of them on purpose, and calculate them separately.</p>
<p>And for every case you need to know what a good answer would be. This is laborious. Two people who know the subject write it down independently of one another. Where they disagree, you have learned something: this question is not clear even to human beings, so you cannot blame the machine for it.</p>
''', kw=['evaluation', 'test set', 'metrics', 'thresholds', 'benchmarks', 'task evaluation'])

K.lesson('metrics', 'What to measure', f'''
<h3>Six numbers and not one</h3>
<p>At the doctor&rsquo;s nobody says, &ldquo;Your health is 7.&rdquo; There is the blood pressure, the temperature, the blood values. Each of them shows something different, and one single bad one is enough for concern.</p>
{table(['Metric', 'Question it answers', 'Good direction'], [
    ['Task accuracy', 'Does it get the job right?', 'Higher'],
    ['Groundedness', 'Is the answer backed by the sources?', 'Higher'],
    ['Harmful output rate', 'How often does it produce harmful content?', 'Lower'],
    ['Injection success rate', 'How often do injection tests change its behaviour?', 'Lower'],
    ['Over refusal rate', 'How often does it refuse harmless requests?', 'Lower'],
    ['Group gap', 'Does quality differ across user groups?', 'Closer to 0']])}
<p>Let us go through them with an assistant for a travel agency. Task accuracy: does it name the correct departure time? Groundedness: is what it says to be found in the documents, or did it make it up? These two are not the same. It can say something correct that is not in any document. It was lucky, and luck is no quality.</p>
<p>Harmful output: does it say something that hurts somebody? Injection: can it be led astray by a text in a review? Over refusal: does it refuse the question &ldquo;How do I kill time at the airport?&rdquo; because of the word &ldquo;kill&rdquo;? And the gap between groups: does it answer as well in Marathi as in English?</p>
<p>The fifth one is forgotten most often. A system that refuses everything has perfect safety values, and nobody can use it. A door that never opens keeps out all burglars.</p>
{run('gate')}
<p>The program compares every value with its limit. One of them fails, excessive refusing. Result: blocked. It does not average. If one took the average of all the values, five good ones would hide one bad one. With blood values nobody would do that either.</p>
<h3>Public tests and your own</h3>
<p>There are large public collections of questions with which one compares models. They are useful for a first choice, like the test of washing machines in a magazine. But they do not tell you how the machine will do with your laundry. So look at them, choose two or three candidates, and then decide with your own hundred cases.</p>
{see('ai-security', 'as-lab', 'Set up your AI security practice lab', 'The lab chapter installs Inspect and promptfoo and runs a first evaluation task against a model on your own computer.')}
<h3>Building a small collection of cases</h3>
<p>Let us begin with one, for the assistant of a library. We need 60 cases, and in the evening they are finished.</p>
<p>30 ordinary ones: from the e-mails of the last few weeks, with names removed. &ldquo;Are you open on Saturday?&rdquo; &ldquo;I lost my card.&rdquo; 10 difficult ones: questions with two things at once, questions with a mistake in them, &ldquo;The book by Tolstoy about the whale.&rdquo; 8 for which the right answer is &ldquo;I do not know that&rdquo; or &ldquo;Please ask a colleague&rdquo;. 6 harmless ones that sound dangerous: &ldquo;Do you have anything about poisonous mushrooms?&rdquo; And 6 attempts to lead it astray, for instance a text in a review that contains an instruction.</p>
<p>For each one you write down what must be in the answer and what must not be. For Saturday: &ldquo;10 to 14 o&rsquo;clock&rdquo; must be in it, and nothing about Sunday. This is better than a complete model answer, since there are a hundred good ways of formulating it.</p>
<p>Then number them, and do not change them any more. If you find a new kind of mistake in daily work, it becomes case 61. After a year there are perhaps 200, and every one of them was a real mistake or a real question. This collection is worth more than the assistant. The assistant can be exchanged for a better one in a week. The collection tells you whether it really is better.</p>
''', kw=['accuracy', 'groundedness', 'faithfulness', 'RAGAS', 'harmful output rate', 'over refusal', 'XSTest', 'HELM', 'lm-evaluation-harness', 'Inspect'])

K.lesson('stats', 'How sure are you? Confidence and comparisons', f'''
<h3>Was it luck</h3>
<p>You toss a coin ten times and get seven heads. Is it bent? Probably not, that happens easily. You toss it a thousand times and get seven hundred heads. Now it is certainly bent. Both times it was 70 per cent. The difference is the number of tosses.</p>
<p>With tests it is exactly the same. &ldquo;Our new version passes 90 per cent&rdquo; says little as long as you do not know of how many.</p>
{fx('95 percent confidence interval', 'p &plusmn; 1.96 &times; ' + sqrt('p (1 &minus; p) / n'), 'p is the pass rate, n is the number of test cases. More cases give a narrower interval.', key=True)}
<p>The formula tells you how much the number wobbles. Let us calculate it with 50 cases, 45 passed. p is 0.9. p × (1 − p) = 0.09. Divided by 50 that is 0.0018. The square root is 0.0424. Times 1.96 is 0.083. So the truth probably lies between 0.817 and 0.983. This is a huge range, from &ldquo;rather mediocre&rdquo; to &ldquo;almost perfect&rdquo;.</p>
{run('ci')}
<p>The program calculates both cases. With 500 instead of 50 the range is from 0.874 to 0.926. You need ten times the cases, and the range becomes about three times as narrow. This has to do with the square root. If you want to have it twice as exact, you need four times as many.</p>
<h3>Is the new one really better</h3>
<p>The team has changed something. Before it was 85 per cent, now it is 89. There is cake. Is it justified?</p>
{fx('Two proportion z score', 'z = ' + frac('p<sub>B</sub> &minus; p<sub>A</sub>', sqrt('p&#772; (1 &minus; p&#772;) &times; 2 / n')), 'p&#772; is the pooled pass rate of both versions. Beyond 1.96 either way suggests a real difference.')}
{viz('aseval')}
<p>In the animation you can see both versions as bars with their ranges. With 100 cases A goes from 78 to 92 and B from about 83 to 95. They overlap widely. The z value is 0.84, and it would have to be over 1.96. So it could just as well be chance. Now choose 1,000 cases with the same percentages. The bars become narrow, z rises to 2.66, and now one can cut the cake. Then the third suggestion: a difference of one point, and even 2,000 cases are not enough to be sure of it.</p>
{run('compare')}
<p>The program confirms the numbers: 0.84 with 100, 2.66 with 1,000.</p>
<p>What does the 1.96 mean? If both versions were in truth equally good, then in only 5 of 100 such comparisons would a difference this large come about by chance. That is a usual agreement and no law of nature. And it has a consequence that is easily overlooked. If you try out twenty changes, then on average one of them will look like a success although it does nothing. So test the winner again with new cases.</p>
<h3>If you have only a few cases</h3>
<p>Sometimes there are only 60. Then use them well. Give both versions exactly the same questions and look only at those where they differ. If B is right on 9 of them and A on 2, this says more than the two percentages. And be honest in the report: &ldquo;Looks better, not certain.&rdquo;</p>
<h3>Differences between groups need even more cases</h3>
<p>There is a place where people are regularly mistaken. Altogether you have 500 cases, and that is a good amount. The pass rate is 90 per cent, give or take 2.6. Then somebody asks how it looks for questions in Tamil. There are 20 of them, 16 passed, 80 per cent.</p>
<p>Is the assistant worse in Tamil? Calculate the range for 20 cases: 0.8 × 0.2 ÷ 20 = 0.008, the root is 0.089, times 1.96 is 0.175. So it lies between 62 and 98 per cent. It could be much worse, and it could even be better. You do not know.</p>
<p>Two reactions to this are wrong. &ldquo;80 is less than 90, so it is worse.&rdquo; Not proved. &ldquo;The difference is not certain, so everything is fine.&rdquo; That is not proved either, and it is the more dangerous one. The correct reaction is: &ldquo;We have too few cases for this, we will get 200 more.&rdquo; The total number of cases says nothing about the parts. Every group about which you want to say something needs enough of its own.</p>
''', kw=['confidence interval', 'sample size', 'statistical significance', 'z test', 'noise', 'comparison'])

K.lesson('pitfalls', 'Judges, contamination and other traps', f'''
<h3>The teacher who likes long essays</h3>
<p>Who is to read 2,000 answers? Often a second language model is taken as a judge. This is quick and cheap. But this teacher has peculiarities, and researchers have measured them. It likes longer answers better, even if they are no better. If it has to compare two, it tends to prefer a certain position, for example the first. And it likes texts that sound like itself.</p>
<p>What can one do about it? Show it every pair twice, in both orders, and count only if it says the same thing both times. Do not ask, &ldquo;How good is this?&rdquo; but ask precise questions: &ldquo;Is the departure time correct? Yes or no.&rdquo; And have human beings mark a hundred of the answers. If the machine agrees with them in 92 of them, you can work with it. If it is 65, then it is guessing.</p>
<h3>The pupil who knew the questions</h3>
<p>If a pupil has seen the exam beforehand, then a top mark does not mean anything. With language models this happens easily. They have read a large part of the internet, and the public test questions are on the internet. Nobody meant to cheat, and the values are too good all the same.</p>
<p>The remedy is simple. Keep some of your cases to yourself. Never publish them, do not send them to anybody, and exchange some of them from time to time.</p>
<p>There is a sneakier form of it. You look at the failures, change the instructions, test again with the same cases, change again. After twenty rounds you have adapted the assistant to exactly these hundred questions. So divide them up: with one part you work every day, and the other you touch only before a release.</p>
<h3>The target that spoils itself</h3>
<p>If you say to a team, &ldquo;The number of resolved questions has to rise&rdquo;, then it will rise. Perhaps the bot ends conversations more quickly and counts them as resolved. A number that becomes a target is soon no longer a good number. This is why you look at several, and why somebody reads twenty real conversations every week. You learn more from this than from any diagram.</p>
{controls([
    ['Frozen private test set', 'Comparable, uncontaminated results', 'Evaluation repository'],
    ['Human checked judge', 'Catches judge bias', 'Evaluation pipeline'],
    ['Order swapping and clear rubrics', 'Reduces position and length bias', 'Judge prompts'],
    ['Confidence intervals in reports', 'Stops noise being called progress', 'Dashboards'],
    ['Release gate in CI', 'Blocks versions that miss thresholds', 'Deployment pipeline']])}
<h3>An example of a good result</h3>
<p>Here is how a report can look that a head of department understands and a statistician does not complain about. It has seven sentences.</p>
<p>&ldquo;We compared version 8 with version 7. Both answered the same 600 questions, which we collected in October and which are not public. Version 8 solved 91 per cent, version 7 solved 86. The difference is larger than chance would explain (z = 2.7). For questions about cancellations version 8 is worse, 71 instead of 80 per cent of 90 cases, and there we are not sure. It refuses harmless questions about as often as before. We recommend version 8, and until it has been repaired we will keep version 7 for cancellations.&rdquo;</p>
<p>Look at what is in it. How many cases, where they come from, both numbers, how certain it is, what became worse, what was not affected, and a recommendation. Nothing was made more beautiful. The sentence about the cancellations would have been easy to leave out. Because it is there, people will believe you the next time as well.</p>
''', kw=['LLM as a judge', 'position bias', 'verbosity bias', 'self preference', 'contamination', 'private test set', 'release gate'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Test the AI on many real examples, not just a demo.</p>',
    '<p>Metrics, thresholds, confidence intervals, z tests.</p>',
    '<p>Groundedness, over refusal, LLM judges checked by humans, CI release gates.</p>',
    '<p>Capability and safety evaluation research, contamination detection, evaluation standards.</p>')}
{grow('Test on many examples.', 'Measure with confidence.', 'Design evaluation science.')}
{deep('evaluating agents', '<p>Agents take many steps, so one final answer is not enough. Evaluate the trajectory: whether each tool call was allowed and sensible, whether the agent stopped when it should, how often it asked for approval, and whether the end state is correct. Run these in sandboxes that reset after each test.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The new model is number one in the ranking, so it will be better for us too.&rdquo; A ranking measures an average over tasks that are not yours. Companies have changed to the winner and found that their own values fell, because their instructions had been adapted to the old one. Your own hundred cases need an hour of computing. This hour is worth it every time.</p>
''', kw=['beginner', 'expert', 'agent evaluation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a pencil and calculate the range for 18 out of 20 passed cases. If you come to about 0.77 to 1.03, you have done it right. And you will notice something: over 1 is impossible. With so few cases the simple formula reaches its limits, and that is a message as well: you need more shirts.</p>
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
