# Evaluation and production 1.3: agent benchmarks. Facts checked: SWE-bench Verified (500 human checked tasks,
# OpenAI, August 2024), Anthropic's evals guide (9 January 2026) on scores rising from about 40 to over 80 percent in
# a year and CORE-Bench moving from 42 to 95 percent after grader and scaffold fixes, SWE-Bench Pro (Scale, 19
# September 2025: 1,865 tasks, 731 public, 858 held out, 276 commercial, 41 repositories, top public scores about 23
# percent at launch, made because Verified was saturating and contamination was a worry), Terminal-Bench 2.0 with the
# Harbor harness (November 2025), tau-bench (Sierra, June 2024, retail and airline, pass^k), GAIA (466 questions,
# November 2023), WebArena (812 tasks, 2023), OSWorld (369 tasks, 2024) and BrowseComp (1,266 questions, OpenAI,
# April 2025).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-bench')
K = Kit()

K.code('errorbar', r'''
# How sure is a benchmark score? A 95% error bar from the number of tasks.
import math

def error_bar(score, n):
    return 1.96 * math.sqrt(score * (1 - score) / n)

for n in [50, 500, 1865]:
    e = error_bar(0.65, n)
    print(f"65% on {n:>4} tasks: between {0.65 - e:.3f} and {0.65 + e:.3f}")

a, b, n = 0.62, 0.68, 50
gap_noise = 1.96 * math.sqrt(a * (1 - a) / n + b * (1 - b) / n)
print(f"gap {b - a:.2f} vs noise {gap_noise:.2f} ->", "real" if b - a > gap_noise else "too close to call")
''')

K.code('contam', r'''
# A rough contamination check: how many 5 word chunks of a test task also appear in some training text?
def chunks(text, n=5):
    w = text.lower().split()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}

task = "fix the bug where the date parser fails on leap years in the calendar module"
seen = "commit: fix the bug where the date parser fails on leap years, add tests"
fresh = "add a dark mode toggle to the settings page of the mobile app"

for name, text in [("seen", seen), ("fresh", fresh)]:
    t, s = chunks(task), chunks(text)
    overlap = len(t & s) / len(t)
    print(f"{name}: {overlap:.0%} of the task's 5 word chunks found")
''')

TS_BOARD = r'''
// Reading a leaderboard fairly: same scaffold? how many tasks? what did it cost?
type Entry = { agent: string; score: number; tasks: number; scaffold: string; dollarsPerTask: number };

const board: Entry[] = [
  { agent: "Agent X", score: 0.71, tasks: 500, scaffold: "custom, 200 steps", dollarsPerTask: 2.4 },
  { agent: "Agent Y", score: 0.68, tasks: 500, scaffold: "standard, 50 steps", dollarsPerTask: 0.3 },
  { agent: "Agent Z", score: 0.74, tasks: 40, scaffold: "standard, 50 steps", dollarsPerTask: 0.5 },
];

const bar = (e: Entry) => 1.96 * Math.sqrt((e.score * (1 - e.score)) / e.tasks);

for (const e of board) {
  const notes: string[] = [];
  if (e.tasks < 100) notes.push(`only ${e.tasks} tasks, +/-${(bar(e) * 100).toFixed(0)} pts`);
  if (!e.scaffold.startsWith("standard")) notes.push("different scaffold");
  notes.push(`${(e.score / e.dollarsPerTask).toFixed(2)} solved per dollar`);
  console.log(`${e.agent} ${(e.score * 100).toFixed(0)}%: ${notes.join(", ")}`);
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What a benchmark is, and is not', f'''
{talk('A benchmark is a public eval suite that many teams run, so their results can be compared. News about a new model usually quotes benchmark scores. They are useful for a quick comparison, but they do not tell you how an agent will do on your tasks, with your tools and your users. Treat them like a school’s board exam results: a useful signal, not a promise about your child. Play the animation and see why a small benchmark can not tell two agents apart.')}
{wwh('A shared, public set of tasks with fixed grading, used to compare models and agents.',
     'Teams need a common yardstick, and researchers need to measure progress.',
     'Use them to shortlist models. Then decide with your own evals on your own tasks.')}
{scene('the cricket average', '<p>A batter’s average over five innings can be wildly lucky or unlucky. Over a hundred innings it starts to mean something. And a batter who scores heavily on flat home pitches may struggle abroad. Benchmark scores have the same two problems: too few tasks, and conditions that may not match yours.</p>')}
{viz('agbench')}
''', kw=['benchmark', 'leaderboard', 'comparison', 'public eval'])

K.lesson('map', 'The benchmarks you will hear about', f'''
{talk('Agent benchmarks test different skills. Some fix real code, some use a terminal, some browse websites, some operate a whole computer, and some talk to simulated customers. Here are the ones that appear most often, with their sizes as published.')}
{table(['Benchmark', 'Tests', 'Size and source'], [
    ['SWE-bench Verified', 'Fixing real GitHub issues in Python projects', '500 human checked tasks, OpenAI, August 2024'],
    ['SWE-Bench Pro', 'Harder, longer coding tasks, some from private code', '1,865 tasks in 41 repositories, Scale, September 2025'],
    ['Terminal-Bench 2.0', 'Hard real tasks in a command line', 'Released with the Harbor harness, November 2025'],
    ['tau-bench', 'Customer service with tools and policies (retail, airline)', 'Sierra, June 2024, introduced pass^k'],
    ['GAIA', 'General assistant questions needing tools and browsing', '466 questions, November 2023'],
    ['WebArena', 'Tasks on realistic self hosted websites', '812 tasks, 2023'],
    ['OSWorld', 'Operating a real desktop computer', '369 tasks, 2024'],
    ['BrowseComp', 'Finding hard to locate facts on the web', '1,266 questions, OpenAI, April 2025']])}
{run('errorbar')}
''', kw=['SWE-bench Verified', 'SWE-Bench Pro', 'Terminal-Bench', 'tau-bench', 'GAIA', 'WebArena', 'OSWorld', 'BrowseComp'])

K.lesson('limits', 'Why scores can mislead', f'''
{talk('Benchmarks have known problems. Saturation: once top agents score very high, the benchmark stops separating them. Anthropic noted SWE-bench Verified scores rose from about 40 percent to over 80 percent in a year, and Scale built SWE-Bench Pro partly because of that, where top agents scored only about 23 percent at launch. Contamination: if test tasks leaked into training data, the model may remember answers instead of solving them. Scaffold: the same model can score very differently with a different agent harness. Anthropic reported CORE-Bench going from 42 percent to 95 percent after fixing grading bugs and loosening the scaffold. The program shows a rough contamination check.')}
{run('contam')}
{table(['Problem', 'What happens', 'Defence'], [
    ['Saturation', 'Everyone scores near the top', 'Move to harder benchmarks, use your own evals'],
    ['Contamination', 'Answers memorised from training data', 'Held out or private tasks, newer tasks'],
    ['Scaffold differences', 'Same model, different harness, different score', 'Compare like with like, report the harness'],
    ['Small size', 'Large error bars', 'More tasks, more trials, report error bars'],
    ['Grader bugs', 'Valid answers marked wrong', 'Read transcripts']])}
''', kw=['saturation', 'contamination', 'scaffold', 'held out', 'grader bugs'])

K.lesson('read', 'Reading a leaderboard fairly', f'''
{talk('When you see a leaderboard, ask four questions. How many tasks, and how big is the error bar? Was every agent run with the same scaffold and step limit? What did each run cost, because a 3 point gain at eight times the price may not be worth it? And are the tasks anything like yours? The TypeScript program adds those notes to each entry.')}
{tsrun('leaderboard', TS_BOARD, {2: 'Each entry should report tasks, scaffold and cost, not only the score.', 10: 'The error bar from the score and the number of tasks.', 14: 'Small benchmarks get a warning.', 15: 'Different harnesses are not a fair comparison.', 16: 'Score per dollar often matters more than score.'})}
{note('Benchmarks shortlist. Your own evals decide.', 'tip')}
{see('agents', 'ag-eval', 'Evaluating agents', 'Build the eval suite that actually decides.')}
''', kw=['leaderboard', 'error bar', 'cost per task', 'fair comparison'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a benchmark is a shared test. A student can name the main agent benchmarks and what they test. A professional reads leaderboards with error bars, scaffolds and costs in mind. An expert knows each benchmark’s weaknesses, runs them with a standard harness, and builds private evals that matter more.')}
{ladder(
    '<p>A benchmark is a shared, public test.</p>',
    '<p>Name the main agent benchmarks and their skills.</p>',
    '<p>Read leaderboards with error bars, scaffolds and costs.</p>',
    '<p>Know each benchmark’s flaws and trust private evals more.</p>')}
{grow('Know them.', 'Read them fairly.', 'Look past them.')}
{lab('Read a real leaderboard', 'Open a public leaderboard for SWE-bench or Terminal-Bench. Pick three entries. For each, write down the number of tasks, the harness or scaffold, and the cost if shown. Compute the error bar for each score. Decide which differences are real.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Benchmarks</b>: shared public evals for comparing models and agents.',
    '<b>Main ones</b>: SWE-bench Verified (500), SWE-Bench Pro (1,865), Terminal-Bench 2.0, tau-bench, GAIA (466), WebArena (812), OSWorld (369), BrowseComp (1,266).',
    '<b>Limits</b>: saturation, contamination, scaffold differences, small size, grader bugs.',
    '<b>Read fairly</b>: error bars, same scaffold, cost per task, task similarity.',
    '<b>Rule</b>: benchmarks shortlist, your evals decide.'],
    'Evaluation 2.1: observability and tracing.')}
{files('Two tasks: compute an error bar, and decide if a gap is real.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A benchmark is', ['A private test', 'A shared public set of tasks for comparing models and agents', 'A GPU', 'A prompt'], 1, 'Shared.', 'Common yardstick.')
K.quiz('e', 'SWE-bench Verified tests', ['Image drawing', 'Fixing real GitHub issues', 'Translation', 'Chess'], 1, 'Coding.', '500 human checked tasks.')
K.quiz('e', 'OSWorld tests agents on', ['Spreadsheets only', 'Operating a real desktop computer', 'Music', 'Phone calls'], 1, 'Computer use.', '369 tasks.')
K.quiz('e', 'Benchmarks are best used to', ['Make the final decision', 'Shortlist, before your own evals decide', 'Replace testing', 'Train the model'], 1, 'Shortlist.', 'Your tasks differ.')
K.quiz('m', 'Saturation means', ['The benchmark is too hard', 'Top agents score so high it stops separating them', 'Too many tasks', 'Slow grading'], 1, 'Ceiling.', 'Move to harder tests.')
K.quiz('m', 'Contamination means', ['Dirty data centres', 'Test tasks leaked into training data', 'Wrong labels', 'Slow GPUs'], 1, 'Memorised.', 'Use held out tasks.')
K.quiz('m', 'Why did Scale build SWE-Bench Pro?', ['For fun', 'Verified was saturating and contamination was a worry', 'To sell GPUs', 'Verified had no tasks'], 1, 'Harder and cleaner.', 'About 23% top scores at launch.')
K.quiz('m', 'Which benchmark introduced pass^k?', ['GAIA', 'tau-bench', 'OSWorld', 'WebArena'], 1, 'tau-bench.', 'Consistency for service agents.')
K.quiz('h', 'Agent A scores 74% on 40 tasks, B 68% on 500. A is', ['Clearly better', 'Not clearly better: 40 tasks give a wide error bar', 'Worse', 'Equal'], 1, 'Error bars.', 'About plus or minus 14 points on 40 tasks.')
K.quiz('h', 'The same model scores very differently on two leaderboards. Likely cause?', ['Random', 'Different scaffolds, step limits or graders', 'Different GPUs', 'Weather'], 1, 'Harness.', 'Compare like with like.')
K.quiz('x', 'Interview: a vendor shows a top benchmark score. How do you evaluate the claim?', ['Accept it', 'Ask about task count and error bars, scaffold and step limits, cost per task, contamination and held out results, then run our own eval suite on our tasks before deciding', 'Reject all benchmarks', 'Ask for a discount'], 1, 'Question, then test.', 'Your evals decide.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent solves 340 of 500 tasks. Score in percent?', '68', 'Divide.', ['340 / 500 = 0.68.', '&times; 100.', eq('68%')], check=68, tol=0.1)
K.calc('e', 'Score rose from 40% to 80% in a year. By how many points?', '40', 'Subtract.', ['80 &minus; 40.', 'Points.', eq('40')], check=40)
K.calc('m', 'Score 0.5 on 100 tasks. Error bar 1.96 &times; sqrt(0.25/100)? 3 decimals.', '0.098', 'Compute.', ['sqrt(0.0025) = 0.05.', '&times; 1.96.', eq('0.098')], check=0.098, tol=0.0006)
K.calc('m', 'How many tasks for an error bar of 0.05 at score 0.5? Use n = (1.96 &times; 0.5 / 0.05)^2, round up.', '385', 'Compute.', ['1.96 &times; 0.5 / 0.05 = 19.6.', '19.6^2 = 384.16.', eq('385')], check=385)
K.calc('h', 'Agent X: 71% at 2.40 dollars a task. Agent Y: 68% at 0.30. Solved per dollar for Y? 2 decimals.', '2.27', 'Divide.', ['0.68 / 0.30.', 'Per dollar.', eq('2.27')], check=2.267, tol=0.006)
K.calc('h', 'SWE-Bench Pro has 1,865 tasks, 731 public. What percent are not public? One decimal.', '60.8', 'The rest.', ['1,134 not public.', '/ 1,865.', eq('60.8%')], check=60.8, tol=0.06)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('error_bar', 'e', 'Error bar of a score',
         '<p>Write <code>error_bar(score, n)</code>. Return 1.96 times the square root of score times (1 minus score) divided by n, rounded to 3 decimals.</p>',
         '''
def error_bar(score, n):
    # your code here
    pass
''', [('error_bar(0.5, 100)', 0.098), ('error_bar(0.65, 500)', 0.042), ('error_bar(1.0, 50)', 0.0)],
         '''
import math

def error_bar(score, n):
    return round(1.96 * math.sqrt(score * (1 - score) / n), 3)
''', 'Import math and use math.sqrt.', '<p>Always report a benchmark score with its error bar.</p>')
K.assign('real_gap', 'm', 'Is the gap real?',
         '<p>Write <code>real_gap(a, b, n)</code>. Two agents scored a and b on the same n tasks. The noise is 1.96 times the square root of (a(1 minus a) + b(1 minus b)) / n. Return True if the absolute difference is greater than the noise.</p>',
         '''
def real_gap(a, b, n):
    # your code here
    pass
''', [('real_gap(0.62, 0.68, 50)', False), ('real_gap(0.62, 0.68, 1000)', True), ('real_gap(0.5, 0.7, 50)', True)],
         '''
import math

def real_gap(a, b, n):
    noise = 1.96 * math.sqrt((a * (1 - a) + b * (1 - b)) / n)
    return abs(a - b) > noise
''', 'Combine both variances before the square root.', '<p>Small gaps on small benchmarks are usually noise.</p>')

K.must('Benchmarks', 'Shared public eval suites for comparing models and agents. Useful to shortlist, not to decide.')
K.must('The main ones', 'SWE-bench Verified 500, SWE-Bench Pro 1,865, Terminal-Bench 2.0, tau-bench (pass^k), GAIA 466, WebArena 812, OSWorld 369, BrowseComp 1,266.')
K.must('Limits', 'Saturation, contamination, scaffold differences, small size and grader bugs. CORE-Bench: 42% to 95% after fixes.')
K.must('Error bars', '1.96 times the square root of p(1 minus p)/n. Small benchmarks cannot separate close agents.')
K.must('Read fairly', 'Same scaffold and step limit, cost per task, task similarity. Benchmarks shortlist, your evals decide.')

T = K.topic(
    slug='ag-bench', topic='ag-bench', step=(1, 'Measuring agents', 'ag-e1', 'Evals, graders and judges, and what benchmarks really tell you.', 'Evaluation and production'),
    title='Benchmarks and what they mean', short='Benchmarks', badge='1.3', minutes=35,
    lead='Learn the main agent benchmarks (SWE-bench Verified and Pro, Terminal-Bench, tau-bench, GAIA, WebArena, OSWorld, BrowseComp), why scores mislead (saturation, contamination, scaffolds, small size), and how to read a leaderboard with error bars and costs.',
    desc='benchmark, leaderboard, SWE-bench Verified, SWE-Bench Pro, Terminal-Bench 2.0, Harbor, tau-bench, GAIA, WebArena, OSWorld, BrowseComp, saturation, contamination, scaffold, error bar, cost per task, CORE-Bench, TypeScript',
    summary='What agent benchmark scores tell you, and what they hide.',
    keywords=['benchmarks', 'SWE-bench', 'error bars', 'contamination'],
    recap='<p>Use benchmarks to shortlist, read them with error bars, scaffolds and costs in mind, and decide with your own evals.</p>',
    added='2026-12-12')
