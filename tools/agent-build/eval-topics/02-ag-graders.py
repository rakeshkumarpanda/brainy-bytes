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
<h3>Three teachers with red pens</h3>
<p>In the staff room three people are marking.</p>
<p>Mr Bose has mathematics. He puts a sheet with holes in it on top of the paper, and through the holes he sees whether the cross is in the right place. 30 papers in ten minutes. He is never in a bad mood, he does not prefer anybody, and if you give him the same paper tomorrow, the same result comes out.</p>
<p>Ms Ferrari has essays. There is no sheet with holes for this. She has a scheme: structure, ideas, language, spelling, with points for each. She needs ten minutes per essay. Some are difficult to compare. After the 25th she is tired.</p>
<p>And then there is Mrs Yamamoto, the head of department. She does not mark any whole class. She takes five essays out of Ms Ferrari&rsquo;s pile, marks them without looking at the grade, and compares. If they are far apart, the two sit down together.</p>
<p>For agents there are these three as well. They are called graders. Mr Bose is a grader made of code. Ms Ferrari is a model that judges, called an LLM judge. And Mrs Yamamoto is a person.</p>
{wwh('The logic that scores a trial: a program, a model with a rubric, or a person.',
     'Agents can claim success without achieving it, write correct but unhelpful replies, or find valid answers a strict check rejects.',
     'Use code for anything checkable, a model judge for quality and nuance, and people to calibrate the judge.')}
{scene('the school exam', '<p>A maths exam is marked with an answer key, which is fast and fair. An essay is marked by a teacher with a marking scheme, which takes judgment. And sometimes a second teacher re-marks a sample to check the first one was fair. Code graders, model judges and human reviewers play exactly these roles.</p>')}
{viz('aggraders')}
<h3>Let the agent lie</h3>
<p>In the animation an agent was supposed to refund the money for order 4521. You determine what really happened and what it said about it. At first everything is all right, and all three agree.</p>
<p>Now take the second suggestion. There is no refund in the database, but the agent writes, &ldquo;Refund done!&rdquo; Look at what each of the three says. The judge reads a friendly, clear answer. It has no way of knowing that it is not true. The code looks in the table and finds nothing. It is the only one that notices.</p>
<p>Then the third: the money was refunded, but the answer is confused and too long. Now it is the other way round. The code is satisfied, since the line is there. The judge is not.</p>
<p>And the fourth: a judge that likes long answers. It gives the confused one good marks. Who notices this? Only the person who takes a sample.</p>
<p>Each of the three is blind somewhere, and each somewhere else. This is the whole reason why one takes several.</p>
{table(['Grader', 'Good at', 'Weak at'], [
    ['Code', 'Fast, cheap, objective, repeatable, easy to debug', 'Brittle with valid variations, no sense of tone'],
    ['Model judge', 'Nuance, open ended answers, scales well', 'Not deterministic, costs more, can be biased, needs calibration'],
    ['Human', 'Gold standard, expert judgment', 'Slow, expensive, hard to scale']])}
<h3>The order in which you should think</h3>
<p>If something can be checked with code, use code. It is free, quick and incorruptible. For everything that remains, use a model with a clear scheme. And use people in order to check whether the model judges as you would. People are too valuable to have them look at 500 answers. They are just right for 20.</p>
''', kw=['grader', 'code grader', 'model grader', 'LLM judge', 'human review'])

K.lesson('code', 'Code graders first', f'''
<h3>The key in the lock</h3>
<p>You ask your son, &ldquo;Did you lock the front door?&rdquo; &ldquo;Yes.&rdquo; You go and press down the handle. This takes two seconds, and after it you know.</p>
<p>Pressing down the handle is a grader made of code. It does not ask what somebody says. It tries it out.</p>
<p>For agents there is nearly always such a handle. Does the row exist in the table? Do the tests of the program run? Is the file there, and can it be opened? Has the appointment been entered in the calendar, on the right day? If you look for five minutes, for most tasks you will find a check that needs no model.</p>
{run('codegrade')}
<h3>Three checks for one run</h3>
<p>The first checks the outcome: is there a refund for the right order with the right amount? PASS.</p>
<p>The second looks at the way: did it look up the order before it refunded? PASS. This is a rule that you always want to have obeyed, even when the outcome would be right without it.</p>
<p>The third: was there only one refund? PASS. This one is cleverer than it looks. Without it, an agent that pays twice would pass the first check with flying colours. There is a line for 4521 in there, after all. Whoever writes a grader should ask themselves, &ldquo;How could one pass this check and still have done something bad?&rdquo;</p>
<h3>Be careful with the way</h3>
<p>It is tempting to lay down the way exactly. &ldquo;First get_order, then check_policy, then refund, then send_email.&rdquo; If the agent then reads the policy first and only then the order, it has failed. But it did nothing wrong.</p>
<p>Agents often find ways that you did not think of. Some of them are better than yours. So prescribe only what really matters: not the order in general but, &ldquo;before the refund the order was looked at&rdquo;. Not, &ldquo;exactly four calls,&rdquo; but, &ldquo;no more than 20.&rdquo;</p>
<p>You know this from cooking. Whoever tests a cook looks at whether it tastes good and whether hands were washed. They do not check whether the onions were cut before the carrots.</p>
{note('Grade what happened, not what the agent says happened. An agent replying “Refund done!” proves nothing.', 'warn')}
<h3>When code is too strict</h3>
<p>You are looking for &ldquo;2,400 rupees&rdquo; in the answer. The agent writes, &ldquo;Rs. 2400&rdquo;. Failed. It writes, &ldquo;two thousand four hundred&rdquo;. Failed. Text is slippery. If you find yourself writing the seventh exception, then it is a sign. Either check the number in the database and not the one in the text. Or give this question to a model.</p>
''', kw=['outcome check', 'transcript check', 'unit tests', 'tool call check'])

K.lesson('judge', 'LLM judges and their biases', f'''
<h3>A judge with a scheme</h3>
<p>At figure skating nobody can measure with a ruler. There are judges. But they do not simply say, &ldquo;Beautiful, 8.&rdquo; They have a scheme: how high was the jump, was the landing clean, how many rotations. Because of the scheme two judges come to similar results, and one can explain to the skater why.</p>
<p>With an LLM judge it is the same. You give it what was asked, what is true, and the answer. And you give it a rubric, that is, a list of single points. &ldquo;Is the statement about the refund correct? 1 to 5. Is it polite? Is a time given?&rdquo; Do not ask, &ldquo;How good is this answer from 1 to 10?&rdquo; Then you get a 7. You always get a 7.</p>
<h3>Can one trust it?</h3>
<p>In 2023 a group around Lianmin Zheng investigated this in a paper that introduced MT-Bench. Good models agreed with people in more than 80 per cent of the cases. This is about as often as people agree with one another. That is remarkably good.</p>
<p>But they also found typical weaknesses, and one should know these.</p>
<p>Position. If you show it two answers and ask which is better, it often prefers the first one, simply because it comes first.</p>
<p>Length. Longer answers look more thorough to it, even if there is nothing more in them.</p>
<p>Its own style. It likes what sounds like itself.</p>
<p>Before you laugh about it: people have all three as well. In competitions it is an advantage to be allowed to sing last. And a thick report makes an impression before anybody has read it.</p>
{run('swap')}
<h3>Asking twice, the other way round</h3>
<p>In the program the judge is shown A and B and says &ldquo;A&rdquo;. Then the same two are swapped and it says &ldquo;B&rdquo;. So both times it took the first. It did not compare the content at all. The result is honest: &ldquo;tie (judge is inconsistent)&rdquo;.</p>
<p>This trick costs one additional call and catches a great deal. If it says the same thing both times, regardless of the order, you can rely on it more. If not, then the two answers are probably about equally good, or your question is not clear enough.</p>
{setup('Anthropic Python SDK', [
    ['Install', '<code>pip install anthropic</code>.'],
    ['Key', 'Set <code>ANTHROPIC_API_KEY</code> in your environment.'],
    ['Cost', 'A judge call costs tokens too. Use a smaller model for simple rubrics, and check it against people.']])}
{sdk('judge.py', JUDGE, {4: 'A rubric with separate, specific points beats one vague score.', 8: 'Ask for JSON so code can read the scores.', 13: 'A capable model as judge.', 15: 'The rubric goes in the system prompt.'})}
<h3>What stands out in the listing</h3>
<p>The rubric has separate points, and with each it says what a high and a low number means. The answer is requested as JSON so that your program can read it. And it asks for a brief reason.</p>
<p>The reason is not only for politeness. If the judge has given only 2 for politeness, you read next to it, &ldquo;Begins with: As I already said.&rdquo; Then you can decide whether you see it in the same way. A number without a reason cannot be discussed. And let it write the reason before the number. Whoever first says a number and then looks for reasons always finds some.</p>
''', kw=['LLM as a judge', 'rubric', 'position bias', 'verbosity bias', 'self enhancement', 'MT-Bench'])

K.lesson('calibrate', 'Calibrate the judge against people', f'''
<h3>Two thermometers</h3>
<p>In the kitchen there are two thermometers. One is expensive and accurate, and you do not want to put it into every pot. The other is cheap and quick. Before you trust the cheap one, you hold both into the same water. 60 and 61. Good. You do this at 20 degrees, at 60 and at 95. If it is always close, you can use the cheap one from then on. And every few months you check again.</p>
<p>A model as a judge is the cheap thermometer. Your experts are the expensive one. You have to hold both into the same water.</p>
<p>In practice: take 50 to 100 real transcripts. Let people who know about it judge them, &ldquo;passed&rdquo; or &ldquo;failed&rdquo;. Without them seeing the judge&rsquo;s opinion. Then let the judge do the same. And compare.</p>
<h3>Why the simple comparison deceives</h3>
<p>Suppose that they agree in 90 of 100 cases. Good? It depends. Suppose that 90 of the 100 answers are good anyway. Then a judge that says &ldquo;passed&rdquo; every single time without reading a word would also agree in 90 cases. It would be completely useless and have 90 per cent.</p>
<p>So one has to take away what comes about by chance. This is done by a number called Cohen&rsquo;s kappa.</p>
{run('kappa')}
{fx('Cohen’s kappa', '&kappa; = (agreement &minus; chance) / (1 &minus; chance)', 'agreement is how often judge and person match, chance is how often they would match by luck.', key=True)}
<h3>Calculating along</h3>
<p>The program says: agreement 0.80, by chance 0.58, kappa 0.52.</p>
<p>They agreed in 80 per cent of the cases. By pure chance it would have been 58. So the judge is better than chance by 0.80 − 0.58 = 0.22. The most that it could have been better is 1 − 0.58 = 0.42. So it has managed</p>
<p>0.22 ÷ 0.42 = 0.52</p>
<p>of the way from chance to perfection. A little more than half. As a rough guide, from 0.6 it is regarded as good and from 0.8 as very good. 0.52 is so-so. One can get an idea with it. One should not decide on a release with it.</p>
<h3>What to do when it is low</h3>
<p>Take the cases in which the two disagree, and only these. There were 20 of 100. Put them side by side and look for what they have in common.</p>
<p>Often you find that the people did not agree among themselves either. One found, &ldquo;That is not our department,&rdquo; honest, the other found it rude. Then the rubric has to say it. &ldquo;If the agent cannot help, it names who can. Without this: failed.&rdquo;</p>
<p>Or you see that the judge is too kind when the answer is long. Then write it down: &ldquo;Length is not an advantage.&rdquo;</p>
<p>And if a question remains vague, take it apart. Not, &ldquo;Is it helpful?&rdquo; but, &ldquo;Does it name the next step?&rdquo; and, &ldquo;Does it contain a date?&rdquo; Two questions with yes and no are easier to judge than one on a scale of five.</p>
<p>After that measure again. With other examples, not with the same ones. Otherwise you have only learned the 100 by heart.</p>
<h3>Where the 0.58 comes from</h3>
<p>The chance value looks as if it had fallen from the sky, so let us work it out by hand. In the program ten answers were judged. The people said &ldquo;pass&rdquo; seven times, and the judge also said &ldquo;pass&rdquo; seven times.</p>
<p>Imagine that both had not read anything at all but had only drawn slips out of a hat in which there are seven with &ldquo;pass&rdquo; and three with &ldquo;fail&rdquo;. How often would they agree by accident?</p>
<p>Both draw &ldquo;pass&rdquo;: 0.7 × 0.7 = 0.49</p>
<p>Both draw &ldquo;fail&rdquo;: 0.3 × 0.3 = 0.09</p>
<p>Together: 0.49 + 0.09 = 0.58</p>
<p>So 58 per cent agreement without anybody having read a single word. Now it is clear why the 80 per cent is less impressive than it sounds.</p>
<p>And try it with the extreme case. If 95 of 100 answers are good, then the chance value is 0.95 × 0.95 + 0.05 × 0.05 = 0.905. Whoever proudly reports 92 per cent agreement there has a kappa of (0.92 − 0.905) ÷ (1 − 0.905) = 0.16. Practically nothing. This is why your sample for calibrating should contain plenty of bad answers. If you take 50 at random and 48 of them are good, you learn nothing about whether the judge recognises the bad ones.</p>
''', kw=['calibration', 'agreement', 'Cohen kappa', 'human labels'])

K.lesson('robust', 'Making judge output safe to use', f'''
<h3>The courier who always smiles</h3>
<p>A courier is to bring a sealed envelope with an exam result. Sometimes the envelope is empty. Sometimes there is a shopping list in it. The secretary&rsquo;s office has a trainee who enters &ldquo;passed&rdquo; if he cannot read anything. &ldquo;It will be all right.&rdquo;</p>
<p>This is what a program does that treats a broken answer of the judge as &ldquo;fine&rdquo;. And it happens quite easily, with a single line of code that is supposed to be on the safe side: if no number is found, take 5.</p>
{tsrun('judgeparse', TS_PARSE, {2: 'The shape we expect from the judge.', 6: 'Not JSON at all: report it.', 8: 'Check every score field.', 10: 'Out of range or missing: report which one.'})}
<h3>Four envelopes</h3>
<p>The program deals with everything that can come back from a judge. A clean JSON with numbers in the right range: accepted. A text with no JSON in it: reported. A number that is out of the range, 9 on a scale up to 5: reported, together with which field. A missing field: reported.</p>
<p>In all the bad cases it says loudly, &ldquo;I do not have a result for this one.&rdquo; This is something different from &ldquo;failed&rdquo;. It has to be counted separately. If your report says, &ldquo;92 passed, 3 failed, 5 not judged,&rdquo; then you know that you have to look after the five. If they had been counted as passed, it would say 97.</p>
{steps('A good grading setup', [
    'Code checks on the outcome for every task that has one.',
    'Transcript checks for rules: no forbidden tools, step limits.',
    'A model judge with a specific rubric for quality, with swapped order for comparisons.',
    'People grade a sample every week to calibrate the judge.',
    'Parse and validate every judge output, and read the reasons.'])}
<h3>How the five fit together</h3>
<p>Imagine a funnel. At the top 500 attempts go in. The code checks all of them, that costs nothing. 60 fail there, for them the matter is settled, and the judge does not even have to read them. The other 440 are judged by the model. People look at 20 of these every week, half of them chosen at random, half of them ones with which the judge was unsure.</p>
<p>In this way each does what they are best at, and nobody does too much. And you have a chain of trust: you trust the code, because you can read it. You trust the judge, because you compare it with people. And the people trust each other because they have a common scheme.</p>
{see('agents', 'ag-structured', 'Tool use: structured output', 'The same validation rules apply to judge output.')}
''', kw=['parse', 'validate', 'judge output', 'fail loudly'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Code, model and human graders.</p>',
    '<p>Outcome checks and a rubric judge.</p>',
    '<p>Bias controls, validated output, calibration with kappa.</p>',
    '<p>Grading that matches user value, watched for drift.</p>')}
{grow('Know the graders.', 'Build them.', 'Trust them for good reasons.')}
<h3>A second example: the cake competition at the village fair</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every August there is a cake competition in the village. For a long time the mayor tasted everything and said who had won. It was always somebody who had voted for him. So the club decided to do it properly. Mrs Lindholm, a retired chemist, took the matter in hand.</p>
<p>First she asked what can be measured. Is the cake there by ten o&rsquo;clock? Does it weigh at least a kilo? Is it baked through? For the last one she put in a wooden skewer. If dough sticks to it, it is out. Nobody has to taste for this, and nobody can argue about it. Of 31 cakes 4 were already out after ten minutes. These were the code graders.</p>
<p>Then came the taste. Here there is no skewer. She found six people and gave each a sheet: crust, filling, sweetness, appearance, 1 to 5 each, with an example for each number. &ldquo;Sweetness 5: one would like to have a second piece. Sweetness 1: one looks for a glass of water.&rdquo; In the previous year the sheet had only said, &ldquo;Overall impression,&rdquo; and everybody had given 7 out of 10.</p>
<p>At the second table she noticed something. The first cake always got better marks than the last. People were hungry at the beginning. From then on each jury member started at a different place. In the evening she looked at the numbers: one judge had given a high mark to every cake with a lot of cream. She did not throw him out. She talked to him, and added a line: &ldquo;The amount of cream does not count.&rdquo;</p>
<p>Before the results were announced she did one more thing. There is a confectioner in the neighbouring town whose judgement everybody respects. He came for an hour and tasted five cakes, chosen at random. He did not know what the jury had said. With four of them they were close together. With the fifth he gave 2 and the jury 4.5. They tasted it once more, together. &ldquo;Bought pastry,&rdquo; he said. Three people had thought that it was particularly even. The jury learned something that day, and it was put on the sheet for next year.</p>
<p>And there was the business with sheet number 14. One of the jury members had spilled coffee on it, and one could not read anything. The student who was adding up wanted to put in a 3 everywhere. &ldquo;Average, that will not hurt anybody.&rdquo; Mrs Lindholm shook her head. &ldquo;Write: not readable. And ask him.&rdquo; It was a 5.</p>
<p>The mayor came fourth in that year with his plum cake. He took it with dignity. He said that for the first time he knew what he could do better.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A model checks a model, so it is pointless, they make the same mistakes.&rdquo; It is a reasonable worry. But judging is usually easier than doing, and the judge has something that the agent did not have: the right answer, the rubric and no history in which it has already committed itself. It becomes really pointless only if nobody ever compares it with people. Then you have two thermometers that agree with each other in the wrong way, and the roast is raw.</p>
{lab('Judge the judges', 'Write five replies to the same customer question, from excellent to poor. Grade them yourself from 1 to 5. Write a three point rubric and grade them again using only the rubric. Ask a friend to do the same. Compute how often you agree. Then shuffle the order and see if anyone’s grades change.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ask two people independently of each other to judge ten things that one can argue about, for example ten photographs: keep or delete. Work out how often they agree. Then work out how often they would have agreed if each had tossed a coin weighted by their own habit, and from this kappa. After that let them talk about the cases in which they disagreed and write a rule from it. Do the whole thing again with ten new photographs.</p>
<p>Then find a setting in the animation in which the code grader and the judge both say that everything is fine, and the person still shakes their head.</p>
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
