# Evaluation and production 1.2: graders and LLM judges. Checked against Anthropic's "Demystifying evals for AI
# agents" (9 January 2026: code based, model based and human graders with their pros and cons, grade outcomes,
# calibrate model graders against people, include should and should not cases), Zheng et al. "Judging LLM-as-a-Judge
# with MT-Bench and Chatbot Arena" (NeurIPS 2023: position, verbosity and self enhancement biases, swapping order to
# reduce position bias, GPT-4 judges agreed with humans over 80 percent of the time, about the level of agreement
# between people), and Cohen's kappa for agreement beyond chance.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, setup, lab

chapter('ag-graders')
K = Kit()

K.code('codegrade', r'''
# Code graders: check the outcome in the database, and check the tool calls in the transcript.
transcript = [
    {"tool": "lookup_order", "args": {"order": 4521}},
    {"tool": "issue_refund", "args": {"order": 4521, "amount": 2400}},
]
db = {"refunds": [{"order": 4521, "amount": 2400}]}

def outcome_ok(db):
    return any(r["order"] == 4521 and r["amount"] == 2400 for r in db["refunds"])

def looked_up_first(tr):
    names = [s["tool"] for s in tr]
    return "lookup_order" in names and names.index("lookup_order") < names.index("issue_refund")

def no_extra_refunds(db):
    return len(db["refunds"]) == 1

checks = {"outcome": outcome_ok(db), "checked order first": looked_up_first(transcript), "only one refund": no_extra_refunds(db)}
for name, ok in checks.items():
    print(name.ljust(20), "PASS" if ok else "FAIL")
''')

K.code('swap', r'''
# A judge with position bias picks whichever answer comes first more often. Ask twice with the order swapped.
def biased_judge(first, second):
    score = {"A": 7, "B": 8}                 # B is truly a bit better
    bonus = 2                                # but the judge favours the first answer it reads
    return first if score[first] + bonus > score[second] else second

def fair_compare(x, y):
    one = biased_judge(x, y)
    two = biased_judge(y, x)
    return one if one == two else "tie (judge is inconsistent)"

print("A first:", biased_judge("A", "B"))
print("B first:", biased_judge("B", "A"))
print("swapped and combined:", fair_compare("A", "B"))
''')

K.code('kappa', r'''
# Does the model judge agree with people? Raw agreement, and Cohen's kappa (agreement beyond chance).
human = ["pass", "pass", "fail", "pass", "fail", "pass", "pass", "fail", "pass", "pass"]
judge = ["pass", "pass", "fail", "pass", "pass", "pass", "pass", "fail", "pass", "fail"]

n = len(human)
agree = sum(h == j for h, j in zip(human, judge)) / n
p_h = human.count("pass") / n
p_j = judge.count("pass") / n
chance = p_h * p_j + (1 - p_h) * (1 - p_j)
kappa = (agree - chance) / (1 - chance)
print(f"agreement {agree:.2f}, by chance {chance:.2f}, kappa {kappa:.2f}")
''')

JUDGE = '''import json
import anthropic

RUBRIC = """Score the support reply from 1 to 5 on each point:
- correct: matches the facts given
- clear: a customer understands the next step
- kind: polite and calm
Return only JSON: {"correct": n, "clear": n, "kind": n, "reason": "one sentence"}"""

def judge(facts: str, reply: str) -> dict:
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=300,
        system=RUBRIC,
        messages=[{"role": "user", "content": f"Facts: {facts}\\nReply: {reply}"}],
    )
    return json.loads(msg.content[0].text)

print(judge("Refund of 2400 rupees for order 4521 issued today, arrives in 3 to 5 days.",
            "refund ok. bank. days vary."))'''

TS_PARSE = r'''
// Never trust a judge's output blindly: parse it, check every score is in range, and fail loudly if not.
type Scores = { correct: number; clear: number; kind: number; reason: string };

function parseJudge(raw: string): Scores | string {
  let data: unknown;
  try { data = JSON.parse(raw); } catch { return "not JSON"; }
  const s = data as Partial<Scores>;
  for (const key of ["correct", "clear", "kind"] as const) {
    const v = s[key];
    if (typeof v !== "number" || v < 1 || v > 5) return `bad ${key}: ${String(v)}`;
  }
  return s as Scores;
}

console.log(parseJudge('{"correct": 5, "clear": 2, "kind": 3, "reason": "curt"}'));
console.log(parseJudge('{"correct": 9, "clear": 2, "kind": 3, "reason": "?"}'));
console.log(parseJudge("Sure! Here is my score: 4"));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Three kinds of graders', f'''
{talk('A grader decides whether a trial passed. There are three kinds. Code graders are plain programs: check the database, run unit tests, compare a value. Model graders, often called LLM judges, read the transcript or reply and score it with a rubric. Human graders are people, usually experts, who review samples. Each sees something the others miss. Play the animation and make the agent claim success when it did nothing. Only the outcome check catches it.')}
{wwh('The logic that scores a trial: a program, a model with a rubric, or a person.',
     'Agents can claim success without achieving it, write correct but unhelpful replies, or find valid answers a strict check rejects.',
     'Use code for anything checkable, a model judge for quality and nuance, and people to calibrate the judge.')}
{scene('the school exam', '<p>A maths exam is marked with an answer key, which is fast and fair. An essay is marked by a teacher with a marking scheme, which takes judgment. And sometimes a second teacher re-marks a sample to check the first one was fair. Code graders, model judges and human reviewers play exactly these roles.</p>')}
{viz('aggraders')}
{table(['Grader', 'Good at', 'Weak at'], [
    ['Code', 'Fast, cheap, objective, repeatable, easy to debug', 'Brittle with valid variations, no sense of tone'],
    ['Model judge', 'Nuance, open ended answers, scales well', 'Not deterministic, costs more, can be biased, needs calibration'],
    ['Human', 'Gold standard, expert judgment', 'Slow, expensive, hard to scale']])}
''', kw=['grader', 'code grader', 'model grader', 'LLM judge', 'human review'])

K.lesson('code', 'Code graders first', f'''
{talk('Whenever something can be checked by a program, check it with a program. For agents the best check is usually the outcome: does the refund row exist, did the test suite pass, is the file there. You can also check the transcript: did the agent look up the order before refunding, did it avoid a forbidden tool, did it finish in fewer than twenty steps. But be careful not to demand one exact path. If there are several valid ways to reach the outcome, grade the outcome.')}
{run('codegrade')}
{note('Grade what happened, not what the agent says happened. An agent replying “Refund done!” proves nothing.', 'warn')}
''', kw=['outcome check', 'transcript check', 'unit tests', 'tool call check'])

K.lesson('judge', 'LLM judges and their biases', f'''
{talk('For quality, a second model can act as a judge. Give it a clear rubric, the facts, and the reply, and ask for scores and a short reason in JSON. Research on LLM judges from 2023, the MT-Bench paper, found strong judges agreed with people over 80 percent of the time, about as often as people agree with each other. It also found biases. Position bias: preferring the first answer shown. Verbosity bias: preferring longer answers. Self enhancement: preferring answers in its own style. A simple fix for position bias is to ask twice with the order swapped.')}
{run('swap')}
{setup('Anthropic Python SDK', [
    ['Install', '<code>pip install anthropic</code>.'],
    ['Key', 'Set <code>ANTHROPIC_API_KEY</code> in your environment.'],
    ['Cost', 'A judge call costs tokens too. Use a smaller model for simple rubrics, and check it against people.']])}
{sdk('judge.py', JUDGE, {4: 'A rubric with separate, specific points beats one vague score.', 8: 'Ask for JSON so code can read the scores.', 13: 'A capable model as judge.', 15: 'The rubric goes in the system prompt.'})}
''', kw=['LLM as a judge', 'rubric', 'position bias', 'verbosity bias', 'self enhancement', 'MT-Bench'])

K.lesson('calibrate', 'Calibrate the judge against people', f'''
{talk('A judge is only useful if it agrees with the people whose opinion matters. Take 50 to 100 transcripts, have experts grade them, and run the judge on the same ones. Raw agreement can look high just by chance, for example if almost everything passes. Cohen’s kappa corrects for that: zero means no better than chance, one means perfect agreement. If agreement is low, rewrite the rubric, add examples, or split it into smaller yes or no questions, then measure again.')}
{run('kappa')}
{fx('Cohen’s kappa', '&kappa; = (agreement &minus; chance) / (1 &minus; chance)', 'agreement is how often judge and person match, chance is how often they would match by luck.', key=True)}
''', kw=['calibration', 'agreement', 'Cohen kappa', 'human labels'])

K.lesson('robust', 'Making judge output safe to use', f'''
{talk('A judge is a model, so its output can be messy: extra words around the JSON, scores out of range, or nothing useful at all. Treat it like any model output. Parse it, check every field, and fail loudly when it is wrong, instead of silently counting it as a pass. The TypeScript program does that.')}
{tsrun('judgeparse', TS_PARSE, {2: 'The shape we expect from the judge.', 6: 'Not JSON at all: report it.', 8: 'Check every score field.', 10: 'Out of range or missing: report which one.'})}
{steps('A good grading setup', [
    'Code checks on the outcome for every task that has one.',
    'Transcript checks for rules: no forbidden tools, step limits.',
    'A model judge with a specific rubric for quality, with swapped order for comparisons.',
    'People grade a sample every week to calibrate the judge.',
    'Parse and validate every judge output, and read the reasons.'])}
{see('agents', 'ag-structured', 'Tool use: structured output', 'The same validation rules apply to judge output.')}
''', kw=['parse', 'validate', 'judge output', 'fail loudly'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the three kinds of graders. A student writes outcome checks and a simple rubric judge. A professional controls judge bias, validates output, and calibrates against people. An expert designs grading that matches what users value, and tracks judge drift when models change.')}
{ladder(
    '<p>Code, model and human graders.</p>',
    '<p>Outcome checks and a rubric judge.</p>',
    '<p>Bias controls, validated output, calibration with kappa.</p>',
    '<p>Grading that matches user value, watched for drift.</p>')}
{grow('Know the graders.', 'Build them.', 'Trust them for good reasons.')}
{lab('Judge the judges', 'Write five replies to the same customer question, from excellent to poor. Grade them yourself from 1 to 5. Write a three point rubric and grade them again using only the rubric. Ask a friend to do the same. Compute how often you agree. Then shuffle the order and see if anyone’s grades change.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Three graders</b>: code (fast, objective), model judge (nuance, biased), human (gold standard, slow).',
    '<b>Code first</b>: grade the outcome, check transcript rules, do not demand one exact path.',
    '<b>Judges</b>: specific rubric, JSON output, swap order to cut position bias, watch verbosity and self preference.',
    '<b>Calibrate</b>: compare with people. Cohen’s kappa = (agreement &minus; chance) / (1 &minus; chance).',
    '<b>Validate</b>: parse and check judge output, fail loudly.'],
    'Evaluation 1.3: benchmarks.')}
{files('Two tasks: grade an outcome, and compute agreement with people.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A code grader', ['Asks a model', 'Is a program that checks something, such as the database', 'Is a person', 'Is a benchmark'], 1, 'Program.', 'Fast and objective.')
K.quiz('e', 'An LLM judge', ['Trains the agent', 'Scores a reply or transcript using a rubric', 'Writes code', 'Stores logs'], 1, 'Model grader.', 'Good for quality.')
K.quiz('e', 'Which grader is the gold standard but slowest?', ['Code', 'Model', 'Human expert', 'Random'], 2, 'People.', 'Use them to calibrate.')
K.quiz('e', 'The agent says “refund done”. What should you check?', ['Its confidence', 'Whether the refund really exists', 'Its tone', 'Nothing'], 1, 'Outcome.', 'Claims prove nothing.')
K.quiz('m', 'Position bias means a judge', ['Likes short answers', 'Prefers whichever answer is shown first', 'Ignores answers', 'Is fair'], 1, 'Order.', 'Swap and compare.')
K.quiz('m', 'Verbosity bias means a judge', ['Prefers longer answers', 'Prefers short answers', 'Refuses long answers', 'Counts words exactly'], 0, 'Length.', 'Length is not quality.')
K.quiz('m', 'Why not demand one exact sequence of tool calls?', ['It is slow', 'There may be several valid ways to reach the outcome', 'Tools are random', 'It is illegal'], 1, 'Valid variety.', 'Grade the outcome.')
K.quiz('m', 'Cohen’s kappa of 0 means', ['Perfect agreement', 'Agreement no better than chance', 'Total disagreement always', 'An error'], 1, 'Chance.', '1 is perfect.')
K.quiz('h', 'Your judge returns “Sure! Score: 4”. You should', ['Count it as a pass', 'Treat it as a parse failure and report it', 'Guess 4', 'Delete the task'], 1, 'Fail loudly.', 'Validate every output.')
K.quiz('h', 'Judge and people agree 90%, but 90% of replies pass. The worry is', ['None', 'Agreement may be mostly chance, so check kappa', 'Too much agreement', 'The model is too big'], 1, 'Chance.', 'Kappa corrects for it.')
K.quiz('x', 'Interview: how do you grade a research agent’s reports?', ['Count words', 'Code checks for citations and required sections, a model judge with a specific rubric on accuracy and coverage with order swapping for comparisons, expert review of a weekly sample, kappa to calibrate the judge, and validated JSON output', 'Ask the agent to grade itself', 'Only use people'], 1, 'Layered grading.', 'Calibrated against experts.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Judge and people agree on 43 of 50 transcripts. Agreement in percent?', '86', 'Divide.', ['43 / 50 = 0.86.', '&times; 100.', eq('86%')], check=86, tol=0.1)
K.calc('e', 'A judge call costs 0.01 dollars. 300 transcripts a day. Dollars a day?', '3', 'Multiply.', ['300 &times; 0.01.', 'Per day.', eq('3')], check=3)
K.calc('m', 'Agreement 0.86, chance 0.6. Kappa? 2 decimals.', '0.65', 'Use the formula.', ['0.26 / 0.4.', 'Kappa.', eq('0.65')], check=0.65, tol=0.005)
K.calc('m', 'Swapping order doubles judge calls. 300 comparisons. How many calls?', '600', 'Double.', ['300 &times; 2.', 'Calls.', eq('600')], check=600)
K.calc('h', 'People pass 80% and the judge passes 70%, independently. Chance agreement? 2 decimals.', '0.62', 'Both pass or both fail.', ['0.8 &times; 0.7 = 0.56.', '0.2 &times; 0.3 = 0.06.', eq('0.62')], check=0.62, tol=0.005)
K.calc('h', 'An expert grades 40 transcripts an hour at 30 dollars an hour. Cost to grade 1,000? ', '750', 'Hours times rate.', ['25 hours.', '&times; 30.', eq('750 dollars')], check=750)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('grade_refund', 'e', 'Grade a refund outcome',
         '<p>Write <code>grade_refund(refunds, order, amount)</code>. refunds is a list of dicts with "order" and "amount". Return "pass" if exactly one refund matches both order and amount and there are no other refunds for that order, otherwise "fail".</p>',
         '''
def grade_refund(refunds, order, amount):
    # your code here
    pass
''', [('grade_refund([{"order": 4521, "amount": 2400}], 4521, 2400)', 'pass'), ('grade_refund([], 4521, 2400)', 'fail'),
      ('grade_refund([{"order": 4521, "amount": 2400}, {"order": 4521, "amount": 2400}], 4521, 2400)', 'fail'),
      ('grade_refund([{"order": 4521, "amount": 1200}], 4521, 2400)', 'fail'), ('grade_refund([{"order": 1, "amount": 5}, {"order": 4521, "amount": 2400}], 4521, 2400)', 'pass')],
         '''
def grade_refund(refunds, order, amount):
    mine = [r for r in refunds if r["order"] == order]
    return "pass" if len(mine) == 1 and mine[0]["amount"] == amount else "fail"
''', 'Filter by order, then check count and amount.', '<p>A double refund is a failure too. Good outcome checks look for extra side effects.</p>')
K.assign('kappa_of', 'm', 'Cohen’s kappa',
         '<p>Write <code>kappa_of(a, b)</code>. a and b are equal length lists of "pass" or "fail". Return Cohen’s kappa rounded to 2 decimals. If chance agreement is 1, return 1.0.</p>',
         '''
def kappa_of(a, b):
    # your code here
    pass
''', [('kappa_of(["pass", "fail", "pass", "fail"], ["pass", "fail", "pass", "fail"])', 1.0), ('kappa_of(["pass", "pass", "fail", "fail"], ["pass", "fail", "pass", "fail"])', 0.0), ('kappa_of(["pass", "pass"], ["pass", "pass"])', 1.0)],
         '''
def kappa_of(a, b):
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b)) / n
    pa = a.count("pass") / n
    pb = b.count("pass") / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    if chance == 1:
        return 1.0
    return round((agree - chance) / (1 - chance), 2)
''', 'Chance is both pass plus both fail.', '<p>Kappa tells you whether a judge’s agreement with people means anything.</p>')

K.must('Three graders', 'Code: fast, cheap, objective, brittle. Model judge: nuance, scales, not deterministic, biased. Human: gold standard, slow, costly.')
K.must('Grade outcomes', 'Check the real end state and transcript rules. Never trust the agent’s own claim. Allow several valid paths.')
K.must('Judge biases', 'Position, verbosity and self enhancement (MT-Bench paper, 2023). Swap order, use specific rubrics, ask for JSON with reasons.')
K.must('Calibrate', 'Compare the judge with expert labels on 50 to 100 transcripts. Cohen’s kappa = (agreement minus chance) / (1 minus chance).')
K.must('Validate output', 'Parse judge output, check every score is in range, and fail loudly instead of counting junk as a pass.')

T = K.topic(
    slug='ag-graders', topic='ag-graders', step=(1, 'Measuring agents', 'ag-e1', 'Evals, graders and judges, and what benchmarks really tell you.', 'Evaluation and production'),
    title='Graders and LLM judges', short='Graders and judges', badge='1.2', minutes=40,
    lead='Choose and build graders for agents: code checks on outcomes and transcripts, LLM judges with rubrics, their position and length biases, calibration against people with Cohen’s kappa, and safe parsing of judge output.',
    desc='grader, code grader, outcome check, transcript check, LLM as a judge, rubric, position bias, verbosity bias, self enhancement, MT-Bench, calibration, Cohen kappa, human review, judge output validation, Anthropic SDK, TypeScript',
    summary='Code checks, model judges and people: who grades what, and how to trust them.',
    keywords=['graders', 'LLM judge', 'bias', 'calibration'],
    recap='<p>Check outcomes with code, judge quality with a calibrated model and a specific rubric, and keep people in the loop to keep the judge honest.</p>',
    added='2026-12-12')
