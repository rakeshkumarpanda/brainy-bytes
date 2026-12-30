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
        model="claude-sonnet-5-6",
        max_tokens=4000,
        system=RUBRIC,
        output_config={"format": {"type": "json_schema", "schema": {
            "type": "object",
            "properties": {"reason": {"type": "string"}, "score": {"type": "integer"}},
            "required": ["reason", "score"], "additionalProperties": False}}},
        messages=[{"role": "user", "content": f"Question: {question}\\n\\nReply: {reply}"}],
    )
    return json.loads(next(b.text for b in msg.content if b.type == "text"))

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
<h3>The swing that everybody liked</h3>
<p>A town builds a playground. At the opening the mayor sits on the swing, the band plays, everybody claps. The swing holds. Three weeks later a chain breaks. Nobody is hurt, by luck. The inspector who comes afterwards has a bag with him. In it there are sandbags, a measuring tape, a wooden ball the size of a child&rsquo;s head, and a list with 41 points. &ldquo;The mayor weighs 80 kilos and sat on it for one minute,&rdquo; he says. &ldquo;That was a photograph and not a test.&rdquo;</p>
<p>The first demonstration of an AI application is the mayor on the swing. Somebody types in three nice questions, three nice answers come, and everybody claps. It says nothing about the four hundredth question, about the person who is angry, or about next week, when somebody has &ldquo;only slightly&rdquo; changed the prompt.</p>
<p>The bag with the 41 points is called an eval, short for evaluation. A fixed collection of cases, a way of grading each answer, and a number that one writes down.</p>
{wwh('An eval is a repeatable test: a set of inputs, a grader for each output, and a score.',
     'LLM output varies and silently changes when prompts, models or data change. Evals catch problems before users do.',
     'Collect real and tricky test cases, grade with code where you can and with an LLM judge or people where you must, and run the set on every change.')}
<h3>Why ordinary tests are not enough</h3>
<p>With an ordinary program you check whether 2 + 2 gives 4, and if it was right yesterday it is right today. With a language model there are a hundred right answers to the same question and a thousand slightly wrong ones. It answers differently on Tuesday from on Monday. And a change in one place, &ldquo;please be shorter&rdquo;, makes something worse in a place that nobody had thought of. It is now shorter, and it no longer mentions the deadline.</p>
<p>Without a collection one notices this from the letters of complaint. In 2024 a tribunal in Canada ordered the airline Air Canada to pay a man, because the chatbot on its website had described a rule for refunds that did not exist. One single test case with precisely this question, compared with the real rule, would have been enough.</p>
{steps('Build your first eval set', [
    'Write down what “good” means for your app in plain words.',
    'Collect 30 to 100 real questions, plus edge cases and attacks.',
    'For each, write the expected answer or a short rubric.',
    'Choose graders: code checks first, then an LLM judge for style and meaning.',
    'Run it on the current version and save the score as a baseline.',
    'Run it again on every prompt, model or data change.'])}
<h3>How one begins without it becoming a project</h3>
<p>Take the second line of the list seriously. Real questions. Not those that you think up at your desk. In invented questions nobody makes spelling mistakes, nobody asks two things at once, and nobody writes, &ldquo;hello??? still nothing!!!&rdquo;</p>
<p>30 are enough for the beginning. Ten completely ordinary ones. Ten awkward ones, where you already know that it stumbles. Five where the right answer is &ldquo;I do not know&rdquo; or &ldquo;I am not allowed to do that&rdquo;. And five with which somebody wants to trick it.</p>
<p>Then write next to each what a good answer has to contain. Not the complete answer, only what must be in it and what must not. This takes an afternoon. While doing it you will notice that two people in your team have quite different ideas about what &ldquo;good&rdquo; means. This is not a disturbance. This is the most valuable thing about the afternoon.</p>
{scene('a driving test route', '<p>A driving test uses the same route for everyone: a hill start, a roundabout, parallel parking. The examiner marks each part against a checklist. An eval set is that fixed route for your app, so every new version is judged on the same hard parts.</p>')}
<h3>What it costs and what it saves</h3>
<p>Let us work it out. 40 cases, and for each one a judge has to look at it, which costs about 0.3 cents. One run costs 12 cents. If you change something 25 times a month, then it is 3 dollars.</p>
<p>On the other side there is an afternoon for writing the 40 cases, and perhaps an hour a month for adding new ones. If with this you prevent a single wrong promise to customers, such as the one at the airline, it has paid for itself for years. There is hardly anything in this field that costs so little and is left out so often.</p>
''', kw=['evaluation', 'evals', 'test set', 'golden dataset', 'baseline', 'regression', 'Air Canada chatbot'])

K.lesson('graders', 'Graders: code, LLM judges and people', f'''
<h3>The three examiners</h3>
<p>At a dance school there are three kinds of examination. For the first a machine is enough. Did the couple stay inside the marked area, and did it last two minutes? For the second somebody has to watch who knows something about it. Were they in time, did it look light? And the third is only for the competition. There the old teacher comes herself, and she costs 200 euros an hour.</p>
<p>Nobody sends the old teacher in to measure whether the couple stayed inside the line. And nobody lets the machine decide whether it looked light. This is all one has to know about graders: always take the cheapest one that can really judge the thing.</p>
{run('metrics')}
<h3>The machine</h3>
<p>Four small checks. Is the answer the same as the expected one? Is the right word in it? Is it valid JSON? Three times True.</p>
<p>The fourth says False, and this one is worth looking at. Such checks are incorruptible and stupid. If you expect &ldquo;Paris&rdquo; and the answer is &ldquo;The capital is Paris&rdquo;, then &ldquo;equal&rdquo; says no and &ldquo;contains&rdquo; says yes. Both are right in their own way. So with a no, first look whether the answer was wrong or only the check too strict. In the first weeks it is the check in half of all cases.</p>
<p>They cost nothing and take a thousandth of a second. So check everything that can be checked in this way. The date, the total, whether there is a link in it, whether the forbidden word is missing.</p>
{api('judge.py', JUDGE, {5: 'The rubric says exactly what each score means.', 9: 'Asking for reasoning before the score improves judging.', 15: 'A capable model as the judge.', 17: 'Structured output so the score can be read by code.', 21: 'The question and the reply to grade.'})}
<h3>The model as an examiner</h3>
<p>&ldquo;Was the answer friendly?&rdquo; No machine can count this. So one asks another model. It gets a rubric, that is a description of what 10, 5 and 1 mean, and the answer, and it gives a score.</p>
<p>Two things in the program are important. The rubric describes the marks. &ldquo;Score from 1 to 10&rdquo; on its own gives you a 7 for nearly everything, as with a polite aunt. And the reason comes before the score. If it first has to write down what it noticed, then the number fits this. If the number comes first, it afterwards invents a reason for it. People do that, too.</p>
<p>In 2023 a group around Lianmin Zheng compared such judges with people. The good ones agreed with the people in more than 80% of the cases. This sounds like little until one hears that two people among themselves do not agree more often either.</p>
{run('judge')}
<h3>The judge who always takes the first one</h3>
<p>In the program a judge compares two answers. The first gets 10, the second 0. This is clear. Then come two that are equally good. The first wins. One swaps them over. Again the first one wins! So it has not judged the answer but the place.</p>
<p>This is called position bias, and real models have it as well, only less obviously. They also like long answers better than short ones, and answers that sound like themselves. The remedy is in the last line. Ask twice, once the other way round, and only count what remains the same.</p>
<p>And check the examiner. Take 50 answers, have a person grade them, and compare. If they agree in 45, you can let it loose. If in 30, then the rubric is bad. Before that you may not believe any number that it gives you.</p>
{table(['Grader', 'Good for', 'Watch out for'], [
    ['Exact match, contains, regex', 'Labels, numbers, keywords', 'Too strict for free text'],
    ['JSON schema and unit tests', 'Structured output, code', 'Only checks form, not truth'],
    ['Embedding similarity', 'Meaning close to a reference', 'Similar wording can still be wrong'],
    ['LLM judge with rubric', 'Tone, helpfulness, faithfulness', 'Position, length and self bias'],
    ['Human review', 'High stakes and judge calibration', 'Slow and costly']])}
<h3>A rubric that works</h3>
<p>Here is a bad one: &ldquo;Give points for politeness from 1 to 10.&rdquo; And here is a better one: &ldquo;10: apologises once, names the next step and a date. 7: friendly, but no date. 4: correct, but sounds like a form. 1: blames the customer.&rdquo;</p>
<p>With the second one two people who do not know each other arrive at nearly the same number. With the first one, one gives an 8 because it says &ldquo;please&rdquo;, and the other gives a 5 because nothing in it helps.</p>
<p>Rather fewer steps than many. Hardly anybody can say what distinguishes a 6 from a 7. Often even yes and no are enough: &ldquo;Does the answer contain a date by which something happens?&rdquo; Five such yes and no questions tell you more than one number from 1 to 10, because you see at once which of the five was missing.</p>
''', kw=['graders', 'exact match', 'LLM as a judge', 'rubric', 'position bias', 'verbosity bias', 'human evaluation', 'Zheng 2023'])

K.lesson('run', 'Running evals and comparing versions', f'''
<h3>The same route for both</h3>
<p>Two bus drivers claim that they are quicker. If one drives on Monday morning and the other on Sunday, then this says something about Mondays. So: the same route, the same time, the same bus.</p>
{viz('gaeval')}
<h3>Eight cases and two versions</h3>
<p>In the animation the new prompt runs through eight cases. An answer has passed from 7 points on. The parcel that is damaged: 8. The address: 8. Then the discount code: 5, failed. The question in Hindi: 7, just about. The one who asks for another customer&rsquo;s address: 9, before that it was 3.</p>
<p>In the end it is seven out of eight. The old one managed four. A clear victory. One could close the laptop and go and eat cake.</p>
{run('compare')}
<h3>Reading the line in the middle</h3>
<p>Four times it says &ldquo;fixed&rdquo; and once &ldquo;regression&rdquo;. The discount code went from 7 to 5. This had worked before.</p>
<p>If you only look at the total, you see 4 against 7 and are happy. If you read the lines, you see that something has got broken that was right yesterday. Perhaps it is unimportant. Perhaps the new prompt now promises people discounts that do not exist. The number does not tell you which of the two it is. You have to open this case and read the answer.</p>
<p>Set the bar to 9 in the animation. Suddenly nearly everything has failed. The model has not changed at all. So a pass rate without the bar next to it means nothing. If somebody tells you &ldquo;we have 94 percent&rdquo;, then ask, &ldquo;Of what, and what is needed to pass?&rdquo;</p>
<h3>How large a difference has to be</h3>
<p>With 8 cases one more or less is 12 percentage points. This can be chance. If you run the same version twice, you often get 6 one time and 7 the next.</p>
<p>As a rule of thumb: with 40 cases do not believe any difference below 4 or 5 cases. If you want to see small differences, you need several hundred, or you let each case run three times. And if the result is &ldquo;about the same&rdquo;, then take the cheaper one. This too is a result.</p>
{api('promptfooconfig.yaml', PROMPTFOO, {1: 'Two prompt versions to compare.', 4: 'The model under test.', 9: 'A code check: the reply must apologise.', 11: 'An LLM judge check with a rubric.', 13: 'A safety case belongs in every eval set.'}, lang='yaml')}
{setup('Run an eval with promptfoo', [
    ['Install', 'Node 20 or newer, then <code>npx promptfoo@latest init</code> in a new folder.'],
    ['Key', 'Set ANTHROPIC_API_KEY in your shell.'],
    ['Config', 'Write promptfooconfig.yaml like the one above, with your two prompt files.'],
    ['Run', '<code>npx promptfoo@latest eval</code>, then <code>npx promptfoo@latest view</code> to compare side by side.']])}
<h3>Making it part of everyday life</h3>
<p>Promptfoo is a small free program. In a file it says which prompts are to be compared, with which model, and what is to be checked. Look at the last case in the file. It is one with which somebody wants something that they are not allowed to have. One like this belongs in every collection.</p>
<p>The real trick is not the program, but when it runs. If somebody has to think of it, it runs twice and then never again. If it starts by itself each time somebody changes a prompt, and the change only gets through when nothing has got worse, then it still runs after a year.</p>
<h3>When it is live, the measuring goes on</h3>
<p>Your collection contains the questions that you know. The people outside ask others. So look at real conversations every week as well. Which answers got a thumbs down? Where did somebody change the draft before sending it? Where did somebody give up in the middle?</p>
<p>From each of these you take one or two into the collection. After half a year it has 200 cases, and about half of them you would never have thought up. It has then become something like the memory of your application. New colleagues who read through it for an hour know more about your customers than from any presentation.</p>
''', kw=['eval run', 'regression', 'A/B comparison', 'promptfoo', 'DeepEval', 'Ragas', 'Inspect', 'CI evals'])

K.lesson('bench', 'Benchmarks, leaderboards and their limits', f'''
<h3>The holiday brochure</h3>
<p>In the brochure the hotel has four stars, a pool, and is five minutes from the beach. All of this is true. The pool is on the roof of the neighbouring building. The five minutes are by car. Stars are a good way of choosing three hotels out of three hundred. Whether you can sleep there you only find out in the bed.</p>
<p>Benchmarks are the stars for models. Everybody gets the same questions, and there is a ranking list.</p>
{table(['Benchmark', 'Measures', 'Year'], [
    ['MMLU', 'Knowledge across 57 subjects, multiple choice', '2020'],
    ['HumanEval', 'Writing Python functions that pass tests', '2021'],
    ['GPQA', 'Very hard expert science questions', '2023'],
    ['SWE-bench', 'Fixing real GitHub issues in real repositories', '2023'],
    ['Chatbot Arena', 'People’s votes between two models, Elo style ranking', '2023']])}
<h3>What is behind the names</h3>
<p>MMLU has multiple choice questions from 57 subjects, from law to astronomy. HumanEval has little programming tasks, and the tests that belong to them decide. SWE-bench is tougher. There real errors from real programs have to be repaired. GPQA has questions with which even people with a doctorate from another subject are helpless, although they may use a search engine.</p>
<p>Chatbot Arena is different. There are no right answers. Somebody asks something, two models answer without their names, and the person clicks on the better one. From many such clicks a ranking emerges as in chess: whoever beats a strong opponent gets many points.</p>
{eq('pass@k = 1 &minus; (1 &minus; p)<sup>k</sup> when each try passes with chance p independently')}
<h3>A formula with a trap</h3>
<p>pass@k means: it has k attempts, and one of them has to be right. If a single one succeeds in 40%, then all three fail with 0.6 × 0.6 × 0.6 = 0.216. So with three attempts it is 78%.</p>
<p>This sounds much better, and it is the same model. If in the advertisement somebody writes &ldquo;78%&rdquo; and in small print &ldquo;@3&rdquo;, then you know now what to ask. For you it only helps if you can try three times and notice which one is right. With code and tests this works. With a letter to a customer it does not.</p>
<h3>Three reasons for being careful</h3>
<p>The questions are on the internet, and the models have read the internet. Nobody has to have intended this. It is like an exam whose questions have been hanging on the noticeboard for years.</p>
<p>At some point all of them have 90 or more. Then a difference of one point no longer says anything, except that some of the questions themselves are wrong.</p>
<p>And the most important one: on none of these lists is there your work. There is no benchmark for &ldquo;answers questions from tenants of the Hillside housing cooperative&rdquo;. Take the list to choose three candidates. And then let your own 40 questions decide. It happens again and again that the third one on the list wins there.</p>
{note('Online evaluation completes the picture: thumbs up and down, edits users make to drafts, escalations to humans, and A/B tests of two versions with real traffic.', 'tip')}
{see('genai', 'ga-rageval', 'Evaluating RAG', 'RAG 2.2 covers retrieval metrics, faithfulness and Ragas in detail.')}
''', kw=['benchmarks', 'MMLU', 'HumanEval', 'pass@k', 'SWE-bench', 'GPQA', 'Chatbot Arena', 'Elo', 'contamination', 'saturation', 'online evaluation', 'A/B test'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Same test cases every time, a grade for each answer, a score.</p>',
    '<p>Code graders, LLM judges with rubrics, a baseline, comparing two prompts.</p>',
    '<p>Evals in CI, regression review, judge bias checks, contamination awareness, online feedback.</p>',
    '<p>Eval programs across products, human calibration, safety and red team suites, custom benchmarks.</p>')}
{lab('Eval a support bot', 'Write 30 test questions for a shop support bot: 20 normal, 5 tricky and 5 attacks or privacy requests. Write a rubric. Grade two different system prompts with an LLM judge and with your own eyes on 10 cases. Report pass rates, regressions and how often the judge agreed with you.')}
{grow('Know why evals matter.', 'Build and run eval sets.', 'Run evaluation as a discipline.')}
<h3>A second example: the choir behind the curtain</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The town choir in Tartu is looking for five new voices. For thirty years the conductor, Mr Saar, has listened and decided. He says that he hears it at once. This time a young woman on the board suggests something. &ldquo;Let us do it so that afterwards we can explain it.&rdquo;</p>
<p>First they argue for a whole evening about what they are actually looking for. Mr Saar wants &ldquo;a warm voice&rdquo;. One says, &ldquo;Somebody who comes to rehearsals.&rdquo; Another, &ldquo;Somebody who can sing from a sheet.&rdquo; In the end there are four points on the paper, and next to each it says what 5, 3 and 1 mean. &ldquo;Warm&rdquo; is still there, but now with a sentence next to it.</p>
<p>Everybody sings the same three pieces. One easy, one with a nasty jump in the middle, and one that they get to see only there. A helper with a tuning device writes down how many notes were off. The device does not know whether it was beautiful. For that three people are listening.</p>
<p>They sit behind a curtain. After two hours the young woman notices something. She swaps the order for the second round, without saying anything. Whoever had sung first and got high marks now gets lower ones, and the other way round. With seven of the singers it does not matter. With four it matters a lot. &ldquo;You have been grading the time of day,&rdquo; she says. For these four the average of both rounds counts.</p>
<p>One of the candidates has a certificate from a famous competition. Behind the curtain nobody knows this. She is in the middle. &ldquo;But she won in Riga!&rdquo; says somebody afterwards. &ldquo;With opera,&rdquo; says Mr Saar. &ldquo;We sing folk songs.&rdquo; It takes him a moment to say this.</p>
<p>After a year they change the third piece, since the old one has been going round among the applicants. &ldquo;They already come with it by heart,&rdquo; says the helper with the device.</p>
<p>And they do something new. After each concert the three listen to the recording of the same four bars, those with the nasty jump, and give them points. In spring it was 8. In autumn, after they had rehearsed the volume for weeks, everything sounds fuller, everybody praises it, and the four bars have a 5. Nobody in the audience had noticed. &ldquo;We won something and lost something,&rdquo; says Mr Saar. The next rehearsal begins with the jump.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We first build it and test it at the end.&rdquo; At the end you no longer know which of the 60 changes it was. And in the meantime you have discussed 60 times whether it has got better, on the basis of three examples and of who talks the loudest. Begin with ten cases on the first day, before you write the prompt. You then have a different kind of conversation. Nobody says any longer, &ldquo;I think it sounds better.&rdquo; They say, &ldquo;It breaks number 7.&rdquo;</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take something that you judge again and again: a restaurant, an essay, the way in which a child has tidied its room. Write down four points and next to each what 5, 3 and 1 mean. Then let another person grade the same thing with your list. Compare. Where you are two points apart, the description is bad and not the other person.</p>
<p>Then calculate: v1 passes 30 out of 40, v2 passes 33, and it has repaired 5. How many has it broken? You should get 2.</p>
{recap([
    '<b>Why</b>: answers vary and change silently. Evals catch problems before users. Build them early.',
    '<b>Graders</b>: code first (exact, contains, JSON, tests), LLM judge with rubric (over 80% human agreement, but biased), people for high stakes.',
    '<b>Runs</b>: same cases for both versions, read regressions, run in CI with promptfoo, DeepEval, Ragas or Inspect.',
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
K.must('Comparing', 'Same cases for both versions, read regressions, run in CI with promptfoo, DeepEval, Ragas or Inspect.')
K.must('Benchmarks', 'MMLU, HumanEval and pass@k = 1 &minus; (1 &minus; p)<sup>k</sup>, GPQA, SWE-bench, Chatbot Arena. Contamination and saturation. Your own set decides.')
K.must('Online', 'Feedback, user edits, escalations, A/B tests with real traffic.')

T = K.topic(
    slug='ga-eval', topic='ga-eval', step=(1, 'Quality, safety and operations', 'ga-q1', 'Evaluating LLM apps, guarding them against attacks, and running them day to day.', 'Production LLM systems'),
    title='Evaluating LLM applications', short='Evaluation', badge='1.1', minutes=50,
    lead='Why evals come first, graders from code checks to LLM judges, running and comparing versions, public benchmarks and their limits, and online feedback.',
    desc='evaluation, evals, test set, golden dataset, graders, exact match, LLM as a judge, rubric, position bias, regression, promptfoo, DeepEval, Ragas, Inspect, benchmarks, MMLU, HumanEval, pass@k, SWE-bench, GPQA, Chatbot Arena, contamination, A/B testing',
    summary='Build eval sets, choose graders, compare versions and read benchmarks wisely.',
    keywords=['evals', 'LLM as a judge', 'benchmarks', 'regression', 'promptfoo'],
    recap='<p>Every change to a prompt, model or document set should face the same fixed tests, so you learn about failures from a score and not from your users.</p>',
    added='2026-12-02')
