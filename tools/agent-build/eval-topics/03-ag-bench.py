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
<h3>The batter with the brilliant average</h3>
<p>A new batter joins the cricket team. In five innings he has an average of 80. The newspapers write that a star has been born. After 50 innings he is at 34. He did not get worse. He had been lucky five times, and nobody had waited.</p>
<p>Another one really does have 60 over 100 innings. But nearly all of them were at home, on a flat pitch in dry weather. Then the team travels to England. It is damp, the ball swings, and suddenly he looks like a beginner.</p>
<p>With these two stories you know nearly everything that one should know about benchmarks. The first says: with a small number you see luck. The second says: what somebody can do there does not have to work here.</p>
<h3>What a benchmark is</h3>
<p>A benchmark is a collection of tasks that is public and that everybody uses. This makes it possible to compare models and agents with one another. When a new model appears, there is a table in the announcement with names such as SWE-bench and OSWorld and with percentages behind them.</p>
<p>They are useful. Without a common yardstick everybody would claim to be the best, and nobody could check. Many advances came about because there was a difficult, fair test at which people could try their hand.</p>
<p>But they answer a question that nobody asked you: &ldquo;How good is this agent at these 500 tasks?&rdquo; Your question is, &ldquo;How good is it at mine?&rdquo; A school&rsquo;s results in the final examinations tell you something about the school. They do not tell you how your daughter will do in it.</p>
{wwh('A shared, public set of tasks with fixed grading, used to compare models and agents.',
     'Teams need a common yardstick, and researchers need to measure progress.',
     'Use them to shortlist models. Then decide with your own evals on your own tasks.')}
{scene('the cricket average', '<p>A batter’s average over five innings can be wildly lucky or unlucky. Over a hundred innings it starts to mean something. And a batter who scores heavily on flat home pitches may struggle abroad. Benchmark scores have the same two problems: too few tasks, and conditions that may not match yours.</p>')}
{viz('agbench')}
<h3>Which of the two is better</h3>
<p>In the animation agent A gets 62 per cent and agent B 68, with 50 tasks. Six points ahead. Who would you take?</p>
<p>Play it. In the second step each bar gets a kind of shadow, the error bar. For A it is about 13.5 points up and down, for B 12.9. This means that the real ability of A could just as well be at 75 or at 49. The two shadows lie nearly completely on top of each other. In the third step it says so clearly: the difference is smaller than the noise. You cannot tell.</p>
<p>This does not mean that they are equally good. It means that you do not know. With 50 tasks, 6 points are three tasks. Three times lucky.</p>
<p>Now take the second suggestion with 500 tasks. The same percentages, the bars become short, and suddenly it is clear. Then the third: only 50 tasks again, but a gap of 20 points. That is visible even so. It is like with two people whose heights you are comparing from a distance. If one is a head taller, you see it from far away. If it is a centimetre, you have to go close.</p>
''', kw=['benchmark', 'leaderboard', 'comparison', 'public eval'])

K.lesson('map', 'The benchmarks you will hear about', f'''
<h3>A decathlon with separate disciplines</h3>
<p>At a decathlon there is no single number for &ldquo;sporty&rdquo;. There is running, jumping, throwing. Somebody who runs well may throw badly. With agents it is similar. There are tests for very different things, and one can be brilliant at one and useless at another.</p>
{table(['Benchmark', 'Tests', 'Size and source'], [
    ['SWE-bench Verified', 'Fixing real GitHub issues in Python projects', '500 human checked tasks, OpenAI, August 2024'],
    ['SWE-Bench Pro', 'Harder, longer coding tasks, some from private code', '1,865 tasks in 41 repositories, Scale, September 2025'],
    ['Terminal-Bench 2.0', 'Hard real tasks in a command line', 'Released with the Harbor harness, November 2025'],
    ['tau-bench', 'Customer service with tools and policies (retail, airline)', 'Sierra, June 2024, introduced pass^k'],
    ['GAIA', 'General assistant questions needing tools and browsing', '466 questions, November 2023'],
    ['WebArena', 'Tasks on realistic self hosted websites', '812 tasks, 2023'],
    ['OSWorld', 'Operating a real desktop computer', '369 tasks, 2024'],
    ['BrowseComp', 'Finding hard to locate facts on the web', '1,266 questions, OpenAI, April 2025']])}
<h3>The disciplines, one after another</h3>
<p>Repairing real programs: SWE-bench Verified. It has 500 error reports from real, public Python projects that people have checked by hand. The agent gets the project and the description of the error, and afterwards the project&rsquo;s own tests decide. SWE-Bench Pro is the harder sister, with longer tasks from 41 projects, some of which are not public.</p>
<p>Working on the command line: Terminal-Bench. &ldquo;Set up this server.&rdquo; &ldquo;Find out why the backup does not run.&rdquo; There is nothing to click on.</p>
<p>Talking to customers: tau-bench. Another model plays an annoyed passenger, and the agent has to follow the rules of an airline while doing so. This test introduced pass^k, which you know from the chapter before last. This is no accident. In customer service it is not enough to be right once.</p>
<p>Finding out something: GAIA with questions that need several steps, and BrowseComp with facts that are really well hidden.</p>
<p>Operating websites and computers: WebArena and OSWorld. You have already met both.</p>
<p>If you build an agent for customer service, then you do not need to read about the first two at all, even if the headlines are full of them.</p>
{run('errorbar')}
<h3>The same 65 per cent, three times</h3>
<p>The program takes the same result, 65 per cent, and works out how certain it is. With 50 tasks it is somewhere between 51.8 and 78.2. With 500 between 60.8 and 69.2. With 1,865 between 62.8 and 67.2.</p>
<p>Calculate one of them yourself. One takes the share that succeeded times the share that did not, divided by the number, and from this the square root, and this times 1.96.</p>
<p>0.65 × 0.35 = 0.2275</p>
<p>0.2275 ÷ 50 = 0.00455</p>
<p>√0.00455 = 0.0675</p>
<p>1.96 × 0.0675 = 0.132</p>
<p>So 13 points up and down. The 1.96 comes from statistics and means, &ldquo;in 95 out of 100 cases&rdquo;.</p>
<p>Look at what happens when the number becomes ten times as large, from 50 to 500. The uncertainty does not become ten times smaller but only about three times, from 13 to 4. This is because of the square root. If you want to halve it, you need four times as many tasks. Precision is expensive.</p>
<p>The last line of the output does the same for a comparison: a gap of 0.06 against a noise of 0.19. &ldquo;too close to call.&rdquo; You can use this formula with every table that somebody shows you. It takes a minute and often spoils the best headlines.</p>
<h3>What a point means to you</h3>
<p>Percentages feel abstract. Translate them into your own week. Suppose that your agent handles 400 requests a week.</p>
<p>If it solves 62 per cent, 152 people a week have to be looked after by somebody else. With 68 per cent it is 128. So six points are 24 people, and if each takes ten minutes, it is four hours of work per week.</p>
<p>Now the comparison is no longer about being better but about four hours. If the better agent costs 20 dollars more per week, it is a bargain. If it costs 900, it is not.</p>
<p>And look at the upper end. From 90 to 95 per cent does not sound like much. But the number of failures is halved, from 40 to 20 a week. From 40 to 45 per cent is also five points, and there you hardly notice it: from 240 to 220. So with good agents look at the errors and not at the successes. &ldquo;Half as many mistakes&rdquo; is the more honest description of the way from 90 to 95.</p>
''', kw=['SWE-bench Verified', 'SWE-Bench Pro', 'Terminal-Bench', 'tau-bench', 'GAIA', 'WebArena', 'OSWorld', 'BrowseComp'])

K.lesson('limits', 'Why scores can mislead', f'''
<h3>When everybody gets an A</h3>
<p>A teacher uses the same exam for ten years. In the first year the average is 60. In the tenth it is 95. Have the children become so clever? Perhaps a little. But the exam has also been lying in every older brother&rsquo;s drawer for years.</p>
<p>And now that everybody has 95, nobody can see any more who is really good.</p>
<p>These are the two great diseases of benchmarks.</p>
<h3>Saturation</h3>
<p>SWE-bench Verified went from about 40 per cent to more than 80 within one year. This is a wonderful piece of progress, and it makes the test useless for comparing the best ones. At 82 against 84 per cent, with 500 tasks, we are back at the noise. This is why Scale built the harder version Pro, on which the best at the time only managed about 23 per cent. At some point this one will be full as well. Then the next one comes. It is like with high jump: when everybody clears 1.50 metres, the bar has to be put higher.</p>
<h3>Contamination</h3>
<p>Language models learn from the internet. The tasks of the benchmarks are on the internet, often together with the solutions. So a model could have seen the exam beforehand. It does not even have to be on purpose. It just read everything.</p>
{run('contam')}
<p>The program shows a simple way of noticing something like this. It cuts a task up into pieces of five words each and looks for how many of them occur in a text. With the first 55 per cent were found: this text had seen the task. With the second 0. If somebody has the same five words in the same order 20 times over, it is hardly a coincidence.</p>
<p>In reality one cannot look into what a large model was trained with. So one looks for traces. Does it do much better on old tasks than on ones that were only written last month? Can it complete the text of the task if one only gives it the first half? For this reason the good new benchmarks have a part that remains secret.</p>
{table(['Problem', 'What happens', 'Defence'], [
    ['Saturation', 'Everyone scores near the top', 'Move to harder benchmarks, use your own evals'],
    ['Contamination', 'Answers memorised from training data', 'Held out or private tasks, newer tasks'],
    ['Scaffold differences', 'Same model, different harness, different score', 'Compare like with like, report the harness'],
    ['Small size', 'Large error bars', 'More tasks, more trials, report error bars'],
    ['Grader bugs', 'Valid answers marked wrong', 'Read transcripts']])}
<h3>The third row is the most underestimated</h3>
<p>The scaffold, also called the harness, is everything that is around the model: the loop, the tools, the number of steps that it may take. The same model can get 42 with one and 95 with another. You saw this in the chapter on evaluating.</p>
<p>So when it says in an announcement, &ldquo;Our model: 71. Theirs: 64,&rdquo; ask with which scaffold. If the first was run with a finely tuned one and the second with the standard one, then you are not comparing two models. You are comparing two evenings of work. In motor racing it would be as if one of the cars had been given new tyres.</p>
<h3>An exam that nobody can have seen</h3>
<p>How do you protect your own tasks from all of this? You have an advantage over the big benchmarks. Your tasks come from your own company, and no model has ever read them. Keep it that way.</p>
<p>Do not put them in a public project. Do not post the most interesting ones on the internet as an example. And if you use a service to which you send the tasks, find out whether what you send may be used for training.</p>
<p>Then vary them. If a task says, &ldquo;Refund order 4521, 2,400 rupees,&rdquo; make a small program that puts in a new number and a new amount each time. The task remains equally difficult, but nobody can learn it by heart. Teachers have been doing this for a long time: the same exercise, different numbers, for the left and the right row.</p>
<p>And replace a part of them every three months. Not all of them, otherwise you can no longer compare with the past. A fifth is enough. Take the new ones from what has gone wrong in the last few weeks. With this the exam grows with the agent, and never gets to the point at which everybody has an A.</p>
''', kw=['saturation', 'contamination', 'scaffold', 'held out', 'grader bugs'])

K.lesson('read', 'Reading a leaderboard fairly', f'''
<h3>Reading the label on the tin</h3>
<p>In the supermarket it says in big letters on a tin, &ldquo;30 per cent less sugar!&rdquo; You turn it round. Less than what? Per 100 grams or per portion? And how large is a portion? 30 seconds, and you know whether it means anything.</p>
<p>You can turn league tables round in the same way. There are four questions.</p>
<p>How many tasks were there? Below 100, a difference of less than 10 points hardly means anything.</p>
<p>Did everybody have the same conditions? The same scaffold, the same number of steps, the same number of attempts?</p>
<p>What did it cost? If one gets 74 for 8 dollars per task and another 71 for 1 dollar, then for most people the second is the better one.</p>
<p>And do the tasks have anything to do with yours?</p>
{tsrun('leaderboard', TS_BOARD, {2: 'Each entry should report tasks, scaffold and cost, not only the score.', 10: 'The error bar from the score and the number of tasks.', 14: 'Small benchmarks get a warning.', 15: 'Different harnesses are not a fair comparison.', 16: 'Score per dollar often matters more than score.'})}
<h3>The program writes on the back</h3>
<p>It takes a small league table and adds notes to each entry. For each score the error bar. With a small number a warning. If two used different scaffolds, a remark that this is not a fair comparison. And points per dollar.</p>
<p>Look at how the order changes when one sorts by the last column. The winner of the table is seldom the winner of your budget.</p>
{note('Benchmarks shortlist. Your own evals decide.', 'tip')}
<h3>What you should do with it in the end</h3>
<p>Use benchmarks in order to get from 30 candidates down to three. They are good enough for this. If a model is far behind in everything that has to do with tools, you do not have to try it out.</p>
<p>Then take your own 30 tasks from the chapter on evaluating and let the three compete on them. This will cost you an afternoon and a few dollars. And this result counts for you, even if it contradicts every league table in the world. It is not unusual for the one that is in third place there to win at your place, because your customers write short, rude messages and no beautiful English.</p>
{see('agents', 'ag-eval', 'Evaluating agents', 'Build the eval suite that actually decides.')}
<h3>When 30 tasks are enough after all</h3>
<p>Now you may be worried. If 50 tasks have an error of 13 points, how are your own 30 supposed to decide on anything? There is a trick, and it is simple. Do not compare the two percentages. Compare task by task.</p>
<p>Agent A and agent B both get the same 30 tasks. With 17 of them both succeed. With 2 both fail. These 19 tell you nothing about the difference. Put them aside. 11 are left in which one succeeded and the other did not. In 9 of them it was B, in 2 it was A.</p>
<p>If the two were equally good, then it would be a matter of chance who wins each of these 11, like tossing a coin. How likely is it that a coin shows the same side at least 9 times out of 11? There are 2,048 possible sequences. Nine or more heads occur in 55 + 11 + 1 = 67 of them.</p>
<p>67 ÷ 2,048 = 0.033</p>
<p>So about 3 per cent, and 6.5 if you count both sides. This is a fairly clear hint that B is better, with only 30 tasks. The mere percentages, 63 against 87, would have said much the same here. But with a smaller gap the comparison task by task sees things that the percentages can no longer see, because the difficulty of the tasks drops out. Both had the same difficult ones.</p>
<p>It is like with two runners. If one runs on Monday in the rain and the other on Tuesday in the sun, you need many races. If they run side by side, a few are enough.</p>
''', kw=['leaderboard', 'error bar', 'cost per task', 'fair comparison'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A benchmark is a shared, public test.</p>',
    '<p>Name the main agent benchmarks and their skills.</p>',
    '<p>Read leaderboards with error bars, scaffolds and costs.</p>',
    '<p>Know each benchmark’s flaws and trust private evals more.</p>')}
{grow('Know them.', 'Read them fairly.', 'Look past them.')}
<h3>A second example: choosing a hospital for a new knee</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Da Silva is 71 and needs a new knee. There are three hospitals within reach. His granddaughter Bea is a student of statistics, and she looks at the figures with him.</p>
<p>On the website of the first it says, &ldquo;98 per cent of our patients are satisfied.&rdquo; He is impressed. Bea asks, &ldquo;How many were asked?&rdquo; At the very bottom in small letters: 41. She does a quick calculation. With 41 people this can also be 90. Moreover, the ones who are annoyed probably did not fill in the sheet.</p>
<p>The second has a certificate, &ldquo;Among the best 10 in the country.&rdquo; In what? They find the list. It is for heart operations. &ldquo;A fine thing,&rdquo; says Mr Da Silva, &ldquo;but I have got it in my knee.&rdquo; A decathlon.</p>
<p>The third has 2,300 knees in its statistics. In 4.1 per cent of the cases something had to be done again. In the second hospital it was 3.2 per cent, but only of 95 operations. Bea works it out: 3 of 95. If it had been one more, it would be 4.2. So these two cannot be told apart.</p>
<p>Then she reads something in a report that makes her think. The first hospital sends difficult cases, people with diabetes or with a high weight, to the third. So the third has the more difficult patients and still has the same figures. This was not a fair comparison. The scaffold was different. If one compares only the simple cases with one another, the third is ahead.</p>
<p>Her grandfather listens patiently. Then he asks questions of his own. &ldquo;Who operates? The same person who has the 2,300, or a young doctor? How far is it for your grandmother, if she wants to visit me every day? And do they have somebody who speaks Portuguese? I do not understand any German when I have just woken up.&rdquo;</p>
<p>None of this was in any of the tables. Bea put her pencil down. They made a sheet of their own with seven points and drove to two of the three hospitals. At the second they waited for an hour, and nobody said hello. The third was the winner by a wide margin, and it was in none of the &ldquo;best of&rdquo; lists that they had found.</p>
<p>Afterwards Bea said that she had learned more on that day than in a term. &ldquo;The numbers told us where we did not have to go. The rest we had to go and look at ourselves.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;The model that is at the top of the list is the best for us.&rdquo; At the top of the list is whoever solved the most of these tasks, with this scaffold, at this price, on this day. This may be the best one for you. It may also be three times as expensive and one second slower than one that would solve all of your tasks. The list is a map of a country in which you do not live. It is useful for orientation. But before you buy a house, you go there.</p>
{lab('Read a real leaderboard', 'Open a public leaderboard for SWE-bench or Terminal-Bench. Pick three entries. For each, write down the number of tasks, the harness or scaffold, and the cost if shown. Compute the error bar for each score. Decide which differences are real.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look for the last advertisement or headline that you saw in which there was a percentage with a comparison: &ldquo;twice as good&rdquo;, &ldquo;9 out of 10 dentists&rdquo;, &ldquo;20 per cent faster&rdquo;. Ask the four questions about it. How many? Under the same conditions? At what price? And for whom? Write down which of the answers you could find. Usually it is none or one.</p>
<p>Then find out in the animation how many tasks are needed so that a gap of 6 points becomes visible, and how many for a gap of 3. Work out beforehand by which factor the number has to grow.</p>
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
