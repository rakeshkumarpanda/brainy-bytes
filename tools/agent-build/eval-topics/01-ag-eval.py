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
<h3>The examiner in the passenger seat</h3>
<p>A young man wants a driving licence. The examiner could ask him, &ldquo;Can you drive?&rdquo; He would say yes. He would even believe it. She does not ask. She gets in, fastens her seat belt and says, &ldquo;Turn right at the next junction, please.&rdquo;</p>
<p>For 40 minutes he drives. There are fixed tasks: park between two cars, stop at a zebra crossing, merge onto a motorway. For each of them it is laid down beforehand what counts as passed. She does not write down how confident he looked. She writes down whether the car was between the lines at the end.</p>
<p>And if he parks perfectly once, she does not say, &ldquo;That will do.&rdquo; In the next street she lets him park again. Everybody has a lucky moment. She wants to know whether he can do it.</p>
<p>There are three ideas in this scene, and together they make up the entire subject of testing agents. Fixed tasks. Look at what has happened and not at what is being claimed. And not only once.</p>
<h3>Why trying it out is not enough</h3>
<p>You have built an agent. You ask it three questions, and it answers all three beautifully. You are happy and put it online. A week later you change one sentence in the instructions so that it becomes a bit friendlier. You ask it three questions. Beautiful. Online. On the next day customers complain. It has been promising refunds since yesterday that do not exist.</p>
<p>What went wrong? You looked at what you had just changed. But a sentence in the instructions influences everything, including things that you were not thinking about at all. With ordinary programs this is similar, which is why there are tests. With agents it is worse for two reasons.</p>
<p>The first: they take many steps, and something can go wrong in each of them. At the end it may even look all right all the same.</p>
<p>The second: they do not do the same thing every time. Ask the same question twice and you get two different answers. If it worked once, you know that it can work. You do not know how often.</p>
<p>An evaluation, or eval for short, is a collection of tasks that one runs again and again, with clear rules as to what has passed. It is the examiner&rsquo;s sheet.</p>
{wwh('A repeatable set of tasks with graders that measure how well an agent does, run on every change.',
     'Agents change behaviour when prompts, models or tools change, and they are not deterministic. Without evals you find out from angry users.',
     'Write tasks from real failures, grade the real outcome, run several trials, track capability and regression suites.')}
{scene('the driving test', '<p>A driving test does not ask “can you drive?”. It sets fixed tasks: park, reverse, stop at a signal. The examiner checks what actually happened, not what the learner says happened. And one good lap is not enough to give a licence. Agent evals work the same way.</p>')}
{viz('ageval')}
<h3>Let the dots appear</h3>
<p>In the animation the agent succeeds in a single attempt with 75 per cent. This sounds good. Three attempts are run. In the example the first is a success, the second a failure, the third a success. The same task, the same agent.</p>
<p>Then come two numbers which seem to contradict each other. 98.4 per cent and 42.2 per cent. Both are correct. In the lesson after next you will work them out yourself. For now just notice that the same agent looks brilliant with one number and useless with the other.</p>
<p>Take the second suggestion with ten attempts. The gap between the two becomes enormous. Then change what the agent will be used for, from customer service to a helper for programmers, and read what the animation recommends now. The numbers have not changed at all. Only the question has.</p>
<p>Finally drag the chance for a single attempt up to 95 per cent and leave it at ten attempts. Look at the second number. If you had promised your boss 95 per cent, you would have some explaining to do.</p>
''', kw=['evaluation', 'eval', 'non deterministic', 'regression', 'agent testing'])

K.lesson('words', 'The words of agent evaluation', f'''
<h3>Speaking the same language</h3>
<p>In a hospital everybody has to mean the same thing when they say &ldquo;fasting&rdquo;. If one doctor means, &ldquo;no breakfast&rdquo;, and the other, &ldquo;no water either&rdquo;, then at some point something happens. So the words are fixed.</p>
<p>With evals there was a muddle for a long time. &ldquo;Test&rdquo;, &ldquo;run&rdquo;, &ldquo;case&rdquo;, &ldquo;score&rdquo;, everybody meant something different by it. In January 2026 Anthropic published a guide with a neat set of words. It is worth learning them, since many teams use them now.</p>
{table(['Word', 'Meaning', 'Example'], [
    ['Task', 'One test with inputs and success rules', 'Refund order 4521'],
    ['Trial', 'One attempt at a task', 'Run 2 of 3'],
    ['Grader', 'Logic that scores a trial', 'Check the refunds table'],
    ['Transcript', 'Full record of a trial', 'Tool calls, results, replies'],
    ['Outcome', 'The real final state', 'A refund row for 4521 exists'],
    ['Evaluation harness', 'Runs tasks, grades, adds up', 'A script or eval tool'],
    ['Agent harness', 'The model plus loop and tools being tested', 'Your support agent'],
    ['Eval suite', 'Tasks for one ability', 'All refund tasks']])}
<h3>The words in the driving test</h3>
<p>Let us walk through the table with the young man.</p>
<p>A task is, &ldquo;Park backwards between the two cars in Lime Street.&rdquo; It includes what counts as passed: inside the lines, no contact, at most three attempts at steering.</p>
<p>A trial is one single attempt. He parks in Lime Street at 10:14. If he does it again at 10:20, this is the second trial of the same task.</p>
<p>The grader is what decides on it. Here it is the examiner with her rule. It could also be a sensor in the road.</p>
<p>The transcript is the complete recording: he looked over his shoulder, he put it in reverse, he braked, he muttered something. Everything, in order.</p>
<p>The outcome is where the car is at the end. Nothing else. Not whether he said, &ldquo;I am in.&rdquo; Whether it is in.</p>
<p>The evaluation harness is the whole business of examining: the list, the car, the appointment book, the adding up of the points. The agent harness is something quite different, namely the driver together with everything that helps him to drive. These two are often mixed up, since both are called harness. One is being examined, the other does the examining.</p>
<p>And the suite is the bundle of tasks for one ability, for example everything to do with parking.</p>
<h3>Two words that you should keep apart at all costs</h3>
<p>Transcript and outcome. An agent writes, &ldquo;I have refunded the money for order 4521. Have a nice day!&rdquo; This is in the transcript. Whether there is a line with 4521 in the table of refunds is the outcome.</p>
<p>It happens that the first is there and the second is not. The tool returned an error, and the agent overlooked it. Or it forgot to call it and believed that it had done it. If you only read the text, you mark this as passed. The customer does not see it that way.</p>
{run('harness')}
<h3>A tiny examination hall</h3>
<p>The program contains a complete evaluation in about 30 lines. Three tasks: refund, change an address, and a third called no_refund. Each is attempted three times. All nine attempts succeed, so there are nice rows with True.</p>
<p>Look more closely at the third task. In it the agent is supposed not to refund, since the time limit has expired. Such tasks are forgotten by nearly everybody. If you only test cases in which it should pay, then an agent that always pays gets full marks. It would also be the most expensive agent that you have ever had. A driving test that only examines driving off and never stopping would not be a good one either.</p>
<p>Also note that each attempt begins with a fresh, clean state. If the refund from the first attempt is still in the table, the second one passes without having done anything.</p>
''', kw=['task', 'trial', 'grader', 'transcript', 'outcome', 'harness', 'eval suite'])

K.lesson('passk', 'pass@k and pass^k', f'''
<h3>Two questions about the same archer</h3>
<p>An archer hits the bull&rsquo;s eye with 75 out of 100 arrows. You give her three arrows. Now you can ask two different things.</p>
<p>Will she hit it at least once? Very probably.</p>
<p>Will she hit it three times? This is much less certain.</p>
<p>If she wants to win a teddy bear at the fair for which one hit is enough, the first question is the right one. If there is an apple on somebody&rsquo;s head and three people are standing in a row, it is the second.</p>
<h3>Calculating the two</h3>
<p>Begin with the second one, it is easier. The first arrow hits with 0.75. Of these cases the second hits with 0.75 as well. And the third. So one multiplies:</p>
<p>0.75 × 0.75 × 0.75 = 0.42</p>
<p>For the first question one uses a trick that is worth remembering. At least one hit is the opposite of no hit at all. An arrow misses with 0.25. That all three miss:</p>
<p>0.25 × 0.25 × 0.25 = 0.016</p>
<p>So the opposite is 1 − 0.016 = 0.984.</p>
{fx('Two ways to count success over k trials', 'pass@k = 1 &minus; (1 &minus; p)<sup>k</sup>   and   pass^k = p<sup>k</sup>', 'p is the chance one trial succeeds. With p = 0.75 and k = 3: pass@3 &asymp; 0.98 and pass^3 &asymp; 0.42.', key=True)}
<p>The names for this look a little strange. pass@k is spoken as &ldquo;pass at k&rdquo;. In pass^k the small hat stands for &ldquo;to the power of&rdquo;. k is the number of attempts.</p>
{run('passk')}
<h3>What happens with more attempts</h3>
<p>The first three lines show the same agent with 1, 3 and 10 attempts. pass@k goes from 0.750 to 0.984 to 1.000. pass^k goes from 0.750 to 0.422 to 0.056. With ten customers one after another there is only a chance of just under 6 per cent that all ten are served properly. This is the number that you feel when the telephone does not stop ringing.</p>
<p>The lines below come from real rows of attempts. With refund_4521 all of them succeeded. With change_address some did: yes for the first question, no for the second. With cancel_order none did. These three belong to three different kinds of work. The first is finished. The second is unreliable, and here you should look for what is different in the attempts that fail. The third cannot do it at all, or the task is broken.</p>
<h3>Which number is yours</h3>
<p>Ask what happens to the failed attempts. A helper for programmers suggests something, the tests run, red, it tries again. Nobody sees the failed ones. Here pass@k counts. An agent in customer service has one attempt per customer. Every failure is a person. Here pass^k counts.</p>
<p>And be on your guard when somebody shows you only one number without saying which. &ldquo;Our agent solves 98 per cent.&rdquo; At the first attempt? Or if one is allowed to try ten times?</p>
{note('pass^k was introduced by the tau-bench benchmark from Sierra in June 2024, to measure how consistently customer service agents behave.', 'tip')}
<h3>How many attempts are needed</h3>
<p>Three are better than one, and with five you begin to see a pattern. It is a question of money. 30 tasks with five attempts each are 150 runs. If each costs 5 cents, this is 7.50 dollars. That is cheaper than one single angry customer. For a quick look during the day take one attempt per task, and before you publish something take five.</p>
''', kw=['pass@k', 'pass^k', 'trials', 'consistency', 'tau-bench'])

K.lesson('suites', 'Capability and regression suites', f'''
<h3>The training plan and the health check</h3>
<p>A runner has two different kinds of numbers. In her training plan it says, &ldquo;10 kilometres in under 45 minutes.&rdquo; She cannot do it yet. This is precisely why it is there. When she can do it, she crosses it out and writes something more difficult.</p>
<p>And once a year she goes to the doctor. Blood pressure, heart, knees. Everything should be fine there. If something is not fine, this is not a training goal, it is an alarm.</p>
<p>If you mix the two up, strange things happen. Whoever only does things that they can already do does not get any better. Whoever considers each unmet training goal an alarm does not sleep any more.</p>
<h3>The same with agents</h3>
<p>A capability suite is the training plan. It contains tasks at which the agent still often fails. If it begins at 30 per cent, this is not bad news. It is a hill that one can climb.</p>
<p>A regression suite is the health check. In it are things that it can do. It should be close to 100. If it drops from 98 to 91 after a change, then something has broken, and it is not published.</p>
<p>And there is a path from one to the other. When a task from the training plan has been passed reliably for weeks, it moves over to the health check. In this way the second collection grows by itself, and each entry is something that has been achieved once and is not to be lost again.</p>
{tsrun('regression', TS_REG, {2: 'Each run maps a task id to its pass rate.', 4: 'Last week’s results.', 5: 'Today’s results after a prompt change.', 10: 'How much worse did each task get?', 11: 'Small wobbles inside the tolerance are ignored.'})}
<h3>What the program compares</h3>
<p>Two runs, last week and today, after a change in the instructions. For each task the program works out how much worse it has become. Small fluctuations are ignored, since even without any change the numbers wobble a bit. Whatever drops by more than the tolerance is reported.</p>
<p>Think about why the comparison is made per task and not only for the average. Suppose that ten tasks go up by 5 points each, and one falls by 50. On average everything looks better. The one that fell may be &ldquo;Never delete anything without asking&rdquo;.</p>
{steps('Start an eval suite this week', [
    'Collect 20 to 50 tasks from real failures: bug reports, support tickets, things you check by hand before a release.',
    'Write a reference solution for each, proving it can be solved.',
    'Include cases where the agent should act and where it should not.',
    'Grade the outcome in the real environment wherever you can.',
    'Run every task several times, read some transcripts, then automate it on every change.'])}
<h3>Beginning on Monday</h3>
<p>The most common excuse is, &ldquo;We do not have enough test data.&rdquo; You do not need 1,000 tasks. 20 to 50 are enough to begin with. And you already have them. They are in the complaints of the last month. They are in the things that you try out by hand each time before you publish something. They are in the sentence, &ldquo;Do you remember when it...?&rdquo;</p>
<p>Step 2 in the list sounds superfluous: write down a solution for every task. It is not. In doing so you will notice for every tenth task that it cannot be solved at all, or that you yourself do not know what would be right. It is better to notice this now than after three weeks of being annoyed with the agent.</p>
''', kw=['capability eval', 'regression eval', 'suite', 'tolerance', '20 to 50 tasks'])

K.lesson('read', 'Read the transcripts', f'''
<h3>The marked exam</h3>
<p>A pupil gets a 0 in a mathematics exam. The whole exam, 0 points. The teacher could say, &ldquo;He cannot do mathematics.&rdquo; Or she can look at the paper. He wrote everything in fractions, and the answer key has decimals. Three quarters does not equal 0.75, says the key. All the answers were right.</p>
<p>A number tells you that something is going on. It does not tell you what.</p>
<h3>Two real examples</h3>
<p>If an agent scores 0 per cent with a task, over many attempts, then you should not suspect the agent first but the task. Agents are good enough these days that a complete zero is unusual. Perhaps the task asks for a file that does not exist. Perhaps the checker expects &ldquo;2,400&rdquo; and gets &ldquo;2400&rdquo;.</p>
<p>In its guide Anthropic reported something of this kind. In a well-known test called CORE-Bench, a model first got 42 per cent. Then somebody read the transcripts. The checker had marked right answers as wrong, because they had been rounded differently. Some tasks were ambiguous. After this had been cleared up and the framework around it had been loosened, it was 95 per cent. The same model.</p>
<p>Imagine what would have happened if nobody had looked. People would have said for months that the model could not do it. Perhaps somebody would have started a project to improve it.</p>
{versus('Good eval habits', 'Common traps',
    '<ul><li>Grade the outcome, not the agent’s claim</li><li>Several trials per task</li><li>Read transcripts every week</li><li>Tasks from real failures</li></ul>',
    '<ul><li>Trusting one lucky run</li><li>Only testing cases where the agent should act</li><li>A grader that rejects valid answers</li><li>Waiting for hundreds of tasks before starting</li></ul>')}
<h3>How to read a transcript</h3>
<p>Take five attempts that failed and five that passed. Yes, the passed ones too. Among them you will find some that got to the right place by the wrong way. An agent was supposed to look up a price, could not find it, and guessed. It guessed correctly. The outcome is right. You do not want to have this agent.</p>
<p>With each one ask yourself three questions. At which step did it turn off the right path? Did it have at this moment everything that it needed in order to know better? And would a person who only saw this have done the same thing? If the answer to the last one is yes, then you do not have to change the model, but what it gets to see.</p>
<p>Reading ten transcripts takes an hour, and it is the most useful hour of the week. Many people avoid it, since it does not produce a chart. Do it with somebody else and with a coffee.</p>
{see('agents', 'ag-graders', 'Graders and LLM judges', 'How to build the checks: code, model judges and people.')}
''', kw=['transcripts', 'grader bugs', 'CORE-Bench', 'fair failures'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Agents need repeatable tests with clear checks.</p>',
    '<p>A small harness with several trials per task.</p>',
    '<p>Capability and regression suites on every change, the right pass metric, transcript reading.</p>',
    '<p>Evals that predict user success, kept honest over time.</p>')}
{grow('Know why.', 'Build a harness.', 'Run evals like a pro.')}
<h3>A second example: the fire drill at a primary school</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a primary school there is a sheet in every classroom: &ldquo;In case of fire: windows shut, line up, go down the left-hand staircase, gather at the lime tree.&rdquo; The headmaster, Mr Eriksen, had asked the teachers at a meeting, &ldquo;Does everybody know what to do?&rdquo; Everybody nodded. In the transcript of this meeting it says, &ldquo;All informed.&rdquo;</p>
<p>Then he held a drill. That is the outcome. The first bell rang. Class 3b went down the right-hand staircase. In 4a nobody closed the windows. After seven minutes 212 children were standing at the lime tree. There should have been 214. Two were in the toilet and had not heard anything.</p>
<p>He did not say, &ldquo;Well, that went quite well.&rdquo; He wrote down tasks. &ldquo;All the windows are shut.&rdquo; &ldquo;All children at the tree within four minutes.&rdquo; &ldquo;Nobody is missing.&rdquo; Each one with a rule as to how it is checked: somebody goes through the building and looks. Nobody asks the class.</p>
<p>The second drill was perfect. 3 minutes 40. The parents&rsquo; newsletter wanted to report on it. &ldquo;Wait,&rdquo; said Mr Eriksen. He held three more in different weeks. Once with rain, once with the substitute teacher, once during the break. In the rain it took six minutes, because everybody was fetching their jackets. During the break nobody was in their classroom, and the sheet did not say anything about that. One lucky run had proved nothing. Of five drills three were all right. If he had been asked, &ldquo;Can your school do it at least once?&rdquo; the answer would have been yes. But a fire is not something that one is allowed to try three times.</p>
<p>And he added something that at first caused puzzled looks. Once he had a different bell rung, the one for the end of the lesson, a bit longer than usual. The children should stay seated. Class 1c ran outside. Whoever only practises running out has never practised not running out.</p>
<p>After a year there were two lists. On one were the things that now always work: windows, left-hand staircase, counting. They are checked in every drill, and if something is missing there, there is a talk on the same day. On the other were the things that are still difficult: a drill during the break, a blocked staircase, a child with a leg in plaster. There nobody expects 100 per cent. They are working on it.</p>
<p>And once there was a 0. &ldquo;Fire door on the 2nd floor closed: not fulfilled,&rdquo; in each of the drills. The caretaker was already being criticised when somebody went up and looked. The door was closed. The person who was doing the checking had been standing on the 3rd floor.</p>
<h3>A wrong belief</h3>
<p>&ldquo;First we build the agent, and when it is finished, we write the tests.&rdquo; When is it finished, if nobody has said what finished means? The best time for the first 20 tasks is before the first line of code. They force you to say precisely what it should be able to do. Often half of the arguments in the team are over after that, since it turned out that everybody had meant something different.</p>
{lab('Your first eval suite', 'Take the agent from the Foundations lab. Write ten tasks, including two where the agent should refuse. Write a check for each. Run each task three times and report pass@3 and pass^3. Then read two failed transcripts and decide whether the agent or the check was wrong.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose something that you believe you can do reliably: throwing a ball into the bin, typing your password without looking, making a perfect fried egg. Define when it has been successful, so clearly that a stranger could decide on it. Then do it ten times and have somebody else write it down. Work out your success rate for a single attempt, and from this the two numbers for three attempts. Which of the two would you put on your business card, and which one would be fair?</p>
<p>Then set the animation to 95 per cent and find out with how many attempts pass^k falls below a half. Work it out on paper first.</p>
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
