# Evaluation and production 1.1: evaluating agents. Checked against Anthropic's "Demystifying evals for AI agents"
# (9 January 2026): task, trial, grader, transcript, outcome, evaluation harness, agent harness and eval suite;
# capability evals start low and regression evals sit near 100 percent; start with 20 to 50 tasks drawn from real
# failures, each with a reference solution; a 0 percent pass rate usually means a broken task or grader; pass@k (at
# least one of k trials succeeds) and pass^k (all k succeed, 0.75 cubed is about 42 percent); read transcripts;
# Opus 4.5 went from 42 to 95 percent on CORE-Bench after grading bugs were fixed. pass^k comes from tau-bench
# (Sierra, June 2024).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-eval')
K = Kit()

K.code('passk', r'''
# pass@k and pass^k from the chance p that one trial succeeds.
def pass_at_k(p, k):
    return 1 - (1 - p) ** k          # at least one of k trials succeeds

def pass_hat_k(p, k):
    return p ** k                    # every one of k trials succeeds

for k in [1, 3, 10]:
    print(f"p=0.75 k={k:>2}  pass@k={pass_at_k(0.75, k):.3f}  pass^k={pass_hat_k(0.75, k):.3f}")

# From real trial results: each task was run 3 times
results = {"refund_4521": [True, True, True], "change_address": [True, False, True], "cancel_order": [False, False, False]}
for task, trials in results.items():
    print(task.ljust(15), "any pass:", any(trials), "| all pass:", all(trials))
''')

K.code('harness', r'''
# A tiny evaluation harness: run each task 3 times, grade the outcome, and report.
import random
random.seed(4)

TASKS = [
    {"id": "refund", "ask": "refund order 4521", "check": lambda db: db.get("refund") == 4521},
    {"id": "address", "ask": "change address to Pune", "check": lambda db: db.get("city") == "Pune"},
    {"id": "no_refund", "ask": "refund an order older than 30 days", "check": lambda db: "refund" not in db},
]

def agent(ask):                         # a stand in agent that is right most of the time
    db = {}
    if "older" in ask:
        if random.random() < 0.3: db["refund"] = 1111      # sometimes refunds when it should not
    elif "refund" in ask:
        db["refund"] = 4521 if random.random() < 0.9 else 4512
    elif "address" in ask:
        db["city"] = "Pune" if random.random() < 0.8 else "Pun"
    return db

for t in TASKS:
    trials = [t["check"](agent(t["ask"])) for _ in range(3)]
    print(t["id"].ljust(10), trials, "pass^3" if all(trials) else "")
''')

TS_REG = r'''
// Regression check: compare last week's eval run with today's and list tasks that got worse.
type Run = Record<string, number>;      // task id -> pass rate from 0 to 1

const lastWeek: Run = { refund: 1.0, address: 0.9, no_refund: 0.8, cancel: 0.7 };
const today: Run = { refund: 1.0, address: 0.6, no_refund: 0.9, cancel: 0.7 };

function regressions(before: Run, after: Run, tolerance: number): string[] {
  const out: string[] = [];
  for (const id of Object.keys(before)) {
    const drop = before[id] - (after[id] ?? 0);
    if (drop > tolerance) out.push(`${id}: ${before[id]} -> ${after[id]}`);
  }
  return out;
}

const bad = regressions(lastWeek, today, 0.1);
console.log(bad.length ? "REGRESSED\n" + bad.join("\n") : "no regressions");
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why agents need evaluations', f'''
{talk('An agent that worked yesterday can break today, after a new prompt, a new model or a new tool. You cannot see that by trying three questions by hand. An evaluation, eval for short, is a set of tasks you run again and again, with clear checks that say pass or fail. Agents make this harder than normal tests in two ways. They take many steps, so things can go wrong in the middle. And they do not give the same answer every time, so one run proves little. Play the animation and change the number of trials.')}
{wwh('A repeatable set of tasks with graders that measure how well an agent does, run on every change.',
     'Agents change behaviour when prompts, models or tools change, and they are not deterministic. Without evals you find out from angry users.',
     'Write tasks from real failures, grade the real outcome, run several trials, track capability and regression suites.')}
{scene('the driving test', '<p>A driving test does not ask “can you drive?”. It sets fixed tasks: park, reverse, stop at a signal. The examiner checks what actually happened, not what the learner says happened. And one good lap is not enough to give a licence. Agent evals work the same way.</p>')}
{viz('ageval')}
''', kw=['evaluation', 'eval', 'non deterministic', 'regression', 'agent testing'])

K.lesson('words', 'The words of agent evaluation', f'''
{talk('Anthropic’s January 2026 guide to agent evals gave a clear set of words. A task is one test, with inputs and success rules. A trial is one attempt at a task. A grader is the logic that scores it. The transcript, also called the trace, is the full record of a trial: every tool call and reply. The outcome is the real final state, such as whether the refund really exists in the database. The evaluation harness runs everything and adds up the scores. The agent harness is the agent itself, the model plus its loop and tools. An eval suite is a group of tasks for one ability.')}
{table(['Word', 'Meaning', 'Example'], [
    ['Task', 'One test with inputs and success rules', 'Refund order 4521'],
    ['Trial', 'One attempt at a task', 'Run 2 of 3'],
    ['Grader', 'Logic that scores a trial', 'Check the refunds table'],
    ['Transcript', 'Full record of a trial', 'Tool calls, results, replies'],
    ['Outcome', 'The real final state', 'A refund row for 4521 exists'],
    ['Evaluation harness', 'Runs tasks, grades, adds up', 'A script or eval tool'],
    ['Agent harness', 'The model plus loop and tools being tested', 'Your support agent'],
    ['Eval suite', 'Tasks for one ability', 'All refund tasks']])}
{run('harness')}
''', kw=['task', 'trial', 'grader', 'transcript', 'outcome', 'harness', 'eval suite'])

K.lesson('passk', 'pass@k and pass^k', f'''
{talk('Because each trial can differ, you run several. Then there are two honest ways to report. pass at k is the chance that at least one of k trials succeeds. It grows as k grows. It fits tools where you can retry and keep the best answer, such as a coding helper. pass hat k is the chance that all k trials succeed. It shrinks as k grows. It fits agents that must work every time, such as customer support. Anthropic’s example: a 75 percent success rate per trial gives only about 42 percent for pass hat 3.')}
{fx('Two ways to count success over k trials', 'pass@k = 1 &minus; (1 &minus; p)<sup>k</sup>   and   pass^k = p<sup>k</sup>', 'p is the chance one trial succeeds. With p = 0.75 and k = 3: pass@3 &asymp; 0.98 and pass^3 &asymp; 0.42.', key=True)}
{run('passk')}
{note('pass^k was introduced by the tau-bench benchmark from Sierra in June 2024, to measure how consistently customer service agents behave.', 'tip')}
''', kw=['pass@k', 'pass^k', 'trials', 'consistency', 'tau-bench'])

K.lesson('suites', 'Capability and regression suites', f'''
{talk('Keep two kinds of suites. A capability suite asks what the agent can do well. It should start with a low pass rate, a hill to climb. A regression suite asks whether the agent still does what it used to. It should sit near 100 percent, and any drop is an alarm. When a capability task passes reliably, move it into the regression suite. The TypeScript program compares two runs and flags tasks that got worse.')}
{tsrun('regression', TS_REG, {2: 'Each run maps a task id to its pass rate.', 4: 'Last week’s results.', 5: 'Today’s results after a prompt change.', 10: 'How much worse did each task get?', 11: 'Small wobbles inside the tolerance are ignored.'})}
{steps('Start an eval suite this week', [
    'Collect 20 to 50 tasks from real failures: bug reports, support tickets, things you check by hand before a release.',
    'Write a reference solution for each, proving it can be solved.',
    'Include cases where the agent should act and where it should not.',
    'Grade the outcome in the real environment wherever you can.',
    'Run every task several times, read some transcripts, then automate it on every change.'])}
''', kw=['capability eval', 'regression eval', 'suite', 'tolerance', '20 to 50 tasks'])

K.lesson('read', 'Read the transcripts', f'''
{talk('Numbers alone can lie. A zero percent pass rate across many trials usually means the task or the grader is broken, not the agent. Anthropic reported that one model scored 42 percent on the CORE-Bench benchmark at first, and 95 percent after grading bugs were fixed and the scaffold was loosened. So always read a sample of transcripts. Ask: did the agent really fail, or did the grader reject a valid answer? Is the failure fair, with a clear reason?')}
{versus('Good eval habits', 'Common traps',
    '<ul><li>Grade the outcome, not the agent’s claim</li><li>Several trials per task</li><li>Read transcripts every week</li><li>Tasks from real failures</li></ul>',
    '<ul><li>Trusting one lucky run</li><li>Only testing cases where the agent should act</li><li>A grader that rejects valid answers</li><li>Waiting for hundreds of tasks before starting</li></ul>')}
{see('agents', 'ag-graders', 'Graders and LLM judges', 'How to build the checks: code, model judges and people.')}
''', kw=['transcripts', 'grader bugs', 'CORE-Bench', 'fair failures'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows agents need repeatable tests. A student builds a small harness with several trials. A professional runs capability and regression suites on every change, reports the right pass number, and reads transcripts. An expert designs evals that predict real user success, and keeps them honest as the agent improves.')}
{ladder(
    '<p>Agents need repeatable tests with clear checks.</p>',
    '<p>A small harness with several trials per task.</p>',
    '<p>Capability and regression suites on every change, the right pass metric, transcript reading.</p>',
    '<p>Evals that predict user success, kept honest over time.</p>')}
{grow('Know why.', 'Build a harness.', 'Run evals like a pro.')}
{lab('Your first eval suite', 'Take the agent from the Foundations lab. Write ten tasks, including two where the agent should refuse. Write a check for each. Run each task three times and report pass@3 and pass^3. Then read two failed transcripts and decide whether the agent or the check was wrong.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Evals</b>: repeatable tasks with graders, run on every change.',
    '<b>Words</b>: task, trial, grader, transcript, outcome, evaluation harness, agent harness, suite.',
    '<b>Metrics</b>: pass@k = 1 &minus; (1 &minus; p)^k for one good try, pass^k = p^k for every time.',
    '<b>Suites</b>: capability starts low, regression stays near 100%. Start with 20 to 50 real tasks.',
    '<b>Habit</b>: read transcripts. 0% usually means a broken task or grader.'],
    'Evaluation 1.2: graders and LLM judges.')}
{files('Two tasks: compute pass@k and pass^k, and find regressions.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An eval for an agent is', ['A single demo', 'A repeatable set of tasks with checks', 'A marketing page', 'A model'], 1, 'Repeatable.', 'Run on every change.')
K.quiz('e', 'A trial is', ['A free plan', 'One attempt at a task', 'A grader', 'A bug'], 1, 'Attempt.', 'Run several.')
K.quiz('e', 'The outcome is', ['What the agent says it did', 'The real final state, such as a row in the database', 'The prompt', 'The model name'], 1, 'Real state.', 'Grade this.')
K.quiz('e', 'Why run a task several times?', ['To waste money', 'Agents do not give the same result every time', 'It is required', 'To warm the GPU'], 1, 'Variation.', 'One run proves little.')
K.quiz('m', 'pass@k is', ['All k trials succeed', 'At least one of k trials succeeds', 'The average score', 'The fastest trial'], 1, 'Any one.', 'Grows with k.')
K.quiz('m', 'With 75% per trial, pass^3 is about', ['75%', '98%', '42%', '25%'], 2, '0.75 cubed.', 'Consistency is hard.')
K.quiz('m', 'A regression suite should sit near', ['0%', '50%', '100%', 'Any value'], 2, 'Near 100%.', 'A drop is an alarm.')
K.quiz('m', 'A good place to find first eval tasks is', ['Random trivia', 'Real failures: bug reports and support tickets', 'Benchmarks only', 'The model’s training data'], 1, 'Real failures.', '20 to 50 is enough to start.')
K.quiz('h', 'Every trial of a task fails. Most likely?', ['The agent is useless', 'The task or grader is broken', 'The network is down', 'It is fine'], 1, 'Check the task.', 'Every task needs a reference solution.')
K.quiz('h', 'For a customer support agent, which metric matters most?', ['pass@10', 'pass^k', 'Lines of code', 'Model size'], 1, 'Every time.', 'Users do not retry for you.')
K.quiz('x', 'Interview: how would you set up evals for a new booking agent?', ['Try a few chats by hand', 'Collect 20 to 50 tasks from real failures with reference solutions, include should and should not cases, grade outcomes in a sandbox database, run several trials, report pass^k, keep capability and regression suites, run on every change, and read transcripts weekly', 'Use one public benchmark', 'Ask users to report bugs'], 1, 'Real tasks, outcomes, trials.', 'And read transcripts.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A suite has 40 tasks, each run 3 times. How many trials?', '120', 'Multiply.', ['40 &times; 3.', 'Trials.', eq('120')], check=120)
K.calc('e', '34 of 40 tasks pass on the first try. pass@1 in percent?', '85', 'Divide.', ['34 / 40 = 0.85.', '&times; 100.', eq('85%')], check=85, tol=0.1)
K.calc('m', 'p = 0.9. pass^3? 3 decimals.', '0.729', 'Cube it.', ['0.9 &times; 0.9 &times; 0.9.', 'All succeed.', eq('0.729')], check=0.729, tol=0.0006)
K.calc('m', 'p = 0.5. pass@3? 3 decimals.', '0.875', 'One minus all fail.', ['All fail: 0.125.', '1 &minus; 0.125.', eq('0.875')], check=0.875, tol=0.0006)
K.calc('h', 'A trial costs 0.04 dollars. 50 tasks, 5 trials, run on 20 changes a month. Monthly dollars?', '200', 'Multiply.', ['250 trials per run.', '&times; 0.04 &times; 20.', eq('200')], check=200)
K.calc('h', 'p = 0.8. What is pass@5 minus pass^5? 3 decimals.', '0.672', 'Compute both.', ['pass@5 = 1 &minus; 0.2^5 = 0.99968.', 'pass^5 = 0.8^5 = 0.32768.', eq('0.672')], check=0.672, tol=0.0006)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pass_metrics', 'e', 'pass@k and pass^k from trials',
         '<p>Write <code>pass_metrics(results)</code>. results is a dict from task id to a list of True or False trial results. Return a tuple (any_rate, all_rate): the fraction of tasks with at least one True, and the fraction with all True. Return (0, 0) for an empty dict.</p>',
         '''
def pass_metrics(results):
    # your code here
    pass
''', [('pass_metrics({"a": [True, True], "b": [True, False], "c": [False, False], "d": [True, True]})', (0.75, 0.5)), ('pass_metrics({})', (0, 0)), ('pass_metrics({"a": [True]})', (1.0, 1.0))],
         '''
def pass_metrics(results):
    if not results:
        return (0, 0)
    n = len(results)
    any_rate = sum(1 for t in results.values() if any(t)) / n
    all_rate = sum(1 for t in results.values() if all(t)) / n
    return (any_rate, all_rate)
''', 'any() and all() do the work.', '<p>Report both numbers, then pick the one that fits how the agent is used.</p>')
K.assign('regressed', 'm', 'Find regressions',
         '<p>Write <code>regressed(before, after, tol)</code>. Both are dicts from task id to pass rate. Return a sorted list of task ids in before whose rate dropped by more than tol (a task missing from after counts as 0).</p>',
         '''
def regressed(before, after, tol):
    # your code here
    pass
''', [('regressed({"a": 1.0, "b": 0.9}, {"a": 1.0, "b": 0.6}, 0.1)', ['b']), ('regressed({"a": 1.0, "b": 0.9}, {"a": 0.95}, 0.1)', ['b']), ('regressed({"a": 0.5}, {"a": 0.45}, 0.1)', [])],
         '''
def regressed(before, after, tol):
    return sorted(t for t, r in before.items() if r - after.get(t, 0) > tol)
''', 'Use after.get(t, 0) for missing tasks.', '<p>A regression check on every change catches breakage before users do.</p>')

K.must('Eval', 'A repeatable set of tasks with graders, run on every change to prompts, models or tools.')
K.must('Words', 'Task, trial, grader, transcript (trace), outcome, evaluation harness, agent harness, eval suite (Anthropic, 9 Jan 2026).')
K.must('pass@k and pass^k', 'pass@k = 1 minus (1 minus p) to the k, at least one success. pass^k = p to the k, all succeed. 0.75 cubed is about 42%.')
K.must('Suites', 'Capability suites start low. Regression suites sit near 100%. Start with 20 to 50 tasks from real failures, each with a reference solution.')
K.must('Read transcripts', 'Grade the outcome, not the claim. 0% usually means a broken task or grader. CORE-Bench went from 42% to 95% after grader fixes.')

T = K.topic(
    slug='ag-eval', topic='ag-eval', step=(1, 'Measuring agents', 'ag-e1', 'Evals, graders and judges, and what benchmarks really tell you.', 'Evaluation and production'),
    title='Evaluating agents', short='Evaluating agents', badge='1.1', minutes=40,
    lead='Build evaluations for agents: the words (task, trial, grader, transcript, outcome, harness), pass@k against pass^k, capability and regression suites, starting with 20 to 50 real tasks, and why reading transcripts matters.',
    desc='agent evaluation, eval, task, trial, grader, transcript, outcome, evaluation harness, agent harness, eval suite, pass@k, pass^k, tau-bench, capability eval, regression eval, CORE-Bench, transcripts, TypeScript',
    summary='How to measure an agent you cannot test by hand.',
    keywords=['evals', 'pass@k', 'pass^k', 'regression'],
    recap='<p>Write tasks from real failures, grade the real outcome, run several trials, report the right pass number, and read the transcripts.</p>',
    added='2026-12-12')
