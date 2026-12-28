# Building RAG systems 2.2: evaluating RAG end to end. Checked against the TruLens docs (the RAG triad: context relevance,
# groundedness, answer relevance), the Ragas docs (faithfulness, response relevancy, context precision, context recall),
# ragas 0.4.4 on PyPI (December 2026), Zheng et al. 2023 (Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena: position
# and verbosity bias), and the PostgreSQL docs for percentile_cont.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-eval')
K = Kit()

K.code('triad', r'''
# The RAG triad with word overlap standing in for an LLM judge
STOP = {"the", "a", "an", "of", "for", "are", "is", "how", "long", "does", "do", "to", "you", "it", "as"}

def words(s):
    ws = {w.strip(".,?").lower() for w in s.split()} - STOP
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in ws}   # refunds and refund match

def cover(part, whole):
    p = words(part)
    return len(p & words(whole)) / len(p) if p else 0.0

cases = [
    ("good",   "How long does an XJ-4471 refund take?", "Refunds for the XJ-4471 are paid within 7 days.", "XJ-4471 refunds are paid within 7 days."),
    ("wrong",  "How long does an XJ-4471 refund take?", "Delivery takes 2 to 5 days.",                     "Delivery takes 2 to 5 days."),
    ("made",   "How long does an XJ-4471 refund take?", "Refunds for the XJ-4471 are paid within 7 days.", "Paid within 7 days. You also get a free charger."),
]
for name, q, ctx, ans in cases:
    sents = [s.strip() for s in ans.split(".") if s.strip()]
    grounded = sum(cover(s, ctx) >= 0.6 for s in sents) / len(sents)
    print(f"{name:6} context relevance {cover(q, ctx):.2f}  groundedness {grounded:.2f}  answer relevance {cover(q, ans):.2f}")
''')

K.code('blame', r'''
# Blame the right stage: was the gold page retrieved, and was the answer right?
log = [  # one row per golden question from an evaluation run
    {"q": 1, "gold_in_top5": True,  "answer_ok": True},
    {"q": 2, "gold_in_top5": False, "answer_ok": False},
    {"q": 3, "gold_in_top5": True,  "answer_ok": False},
    {"q": 4, "gold_in_top5": True,  "answer_ok": True},
    {"q": 5, "gold_in_top5": False, "answer_ok": True},
    {"q": 6, "gold_in_top5": False, "answer_ok": False},
]
buckets = {"working": [], "fix retrieval": [], "fix generation": [], "lucky or gold set wrong": []}
for r in log:
    if r["gold_in_top5"] and r["answer_ok"]:
        buckets["working"].append(r["q"])
    elif not r["gold_in_top5"] and not r["answer_ok"]:
        buckets["fix retrieval"].append(r["q"])
    elif r["gold_in_top5"]:
        buckets["fix generation"].append(r["q"])
    else:
        buckets["lucky or gold set wrong"].append(r["q"])
for k, v in buckets.items():
    print(f"{k:24} {v}")
''')

K.code('gate', r'''
# A regression gate for CI: fail the build if any metric drops more than its tolerance
baseline  = {"hit_rate@5": 0.86, "mrr": 0.71, "faithfulness": 0.93, "p95_ms": 1450}
candidate = {"hit_rate@5": 0.88, "mrr": 0.69, "faithfulness": 0.89, "p95_ms": 1380}
tolerance = {"hit_rate@5": 0.01, "mrr": 0.03, "faithfulness": 0.02, "p95_ms": 200}
higher_is_better = {"hit_rate@5": True, "mrr": True, "faithfulness": True, "p95_ms": False}

failed = []
for m in baseline:
    change = candidate[m] - baseline[m]
    worse = -change if higher_is_better[m] else change
    status = "FAIL" if worse > tolerance[m] else "ok"
    if status == "FAIL":
        failed.append(m)
    print(f"{m:13} {baseline[m]:>7} -> {candidate[m]:<7} {status}")
print("gate:", "blocked by " + ", ".join(failed) if failed else "passed")
''')

JUDGE_TS = '''// An LLM judge for groundedness: ask for a JSON verdict per sentence, then parse it safely
type Verdict = { sentence: string; supported: boolean };

const judgePrompt = (context: string, answer: string): string =>
  "For each sentence of the ANSWER, say whether the CONTEXT supports it. " +
  'Reply only with JSON: [{"sentence": string, "supported": boolean}].\\n' +
  `CONTEXT: ${context}\\nANSWER: ${answer}`;

function groundedness(reply: string): number {
  try {
    const v = JSON.parse(reply) as Verdict[];
    return v.length ? v.filter(x => x.supported).length / v.length : 0;
  } catch {
    return NaN;                     // an unparseable reply is a judge failure, not a score of 0
  }
}

console.log(judgePrompt("Refunds take 7 days.", "Refunds take 7 days. You get a gift."));
console.log(groundedness('[{"sentence":"Refunds take 7 days.","supported":true},{"sentence":"You get a gift.","supported":false}]'));
console.log(groundedness("Sure! Here is my verdict"));'''

RUNS = '''
CREATE TABLE eval_runs (run text, qid int, hit boolean, faithful boolean, latency_ms int);
INSERT INTO eval_runs VALUES
 ('baseline',1,true,true,820),('baseline',2,true,true,790),('baseline',3,false,true,900),('baseline',4,true,false,850),
 ('chunk400',1,true,true,760),('chunk400',2,false,true,700),('chunk400',3,true,true,780),('chunk400',4,true,true,810);
'''

COMPARE = '''SELECT run,
       round(avg(hit::int), 2) AS hit_rate,
       round(avg(faithful::int), 2) AS faithfulness,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms) AS median_ms
FROM eval_runs
GROUP BY run
ORDER BY run;
SELECT b.qid, b.hit AS before, c.hit AS after
FROM eval_runs b JOIN eval_runs c ON c.qid = b.qid
WHERE b.run = 'baseline' AND c.run = 'chunk400' AND b.hit AND NOT c.hit;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Three questions about every answer', f'''
<h3>Three ways to give a bad answer</h3>
<p>A pupil gets an exercise in history: &ldquo;Read the chapter and explain why the city was abandoned.&rdquo; There are three completely different ways of failing.</p>
<p>The pupil opens the wrong chapter and writes a fine essay about another city. The pupil opens the right chapter but invents a volcano that is not mentioned anywhere. Or the pupil reads the right chapter, invents nothing, and writes about how the city was founded, although the question was why it was abandoned.</p>
<p>All three get a bad mark. But each needs different help. The first has to learn how to search. The second has to learn to stay with the text. The third has to read the question more carefully. If the teacher only says &ldquo;bad&rdquo;, nobody is helped.</p>
<p>With a RAG system it is the same. &ldquo;The answer was wrong&rdquo; is not a diagnosis. In the chapter on metrics you measured the search on its own. Now we measure the whole system, and in a way that shows where the fault lies.</p>
<h3>Three questions, three marks</h3>
<p>For every answer we ask three questions.</p>
<p>Do the texts that were found fit the question? This is called context relevance. If the mark is poor here, the wrong chapter was opened, and the search is to blame.</p>
<p>Is every sentence of the answer supported by these texts? This is called groundedness, and many also say faithfulness. If the mark is poor, the model has invented something.</p>
<p>Does the answer address the question? This is called answer relevance. If the mark is poor, the model talked past the point.</p>
<p>The company TruEra gave these three the name RAG triad and built the tool TruLens around it. What is clever about it is that you do not need a sample solution for any of the three. You only compare the question, the texts and the answer with each other. So you can also examine answers from everyday operation, for which nobody has written down the right solution.</p>
{wwh('End to end RAG evaluation scores context relevance, groundedness and answer relevance, plus correctness against a reference answer, latency and cost.',
     'Good retrieval does not guarantee a good answer, and a fluent answer can still be invented. You need to know which stage failed.',
     'Run a golden set through the full pipeline, score each answer with checks and a careful LLM judge, bucket failures by stage, and gate every change in CI.')}
{viz('rgeval')}
<p>In the animation all three marks are good for the first example. Two of them are 0.60 and not 1. This is because only common words are counted here. A person would give a full mark. Now change the answer and add a sentence of your own, such as &ldquo;You also get a free bag&rdquo;. Watch how only one of the three marks falls. That tells you at once what kind of error it is.</p>
<h3>Three patients, three findings</h3>
{run('triad')}
<p>The program examines three cases. &ldquo;good&rdquo; has high marks everywhere. In the second, &ldquo;wrong&rdquo;, the search has brought the page on delivery times. Look at the line: groundedness is 1.00. The answer is perfectly faithful to its source, only the source is the wrong one. If you had measured nothing but faithfulness, you would have been satisfied.</p>
<p>In the third case, &ldquo;made&rdquo;, the right page was found. The answer says &ldquo;Paid within 7 days&rdquo; and adds a free charger. One of two sentences is supported, so 0.50. The answer relevance is 0.00, because the answer repeats neither &ldquo;refund&rdquo; nor &ldquo;XJ-4471&rdquo;. This is unfair to the answer and shows the limits of counting words. That is why we need better judges.</p>
''', kw=['RAG evaluation', 'RAG triad', 'context relevance', 'groundedness', 'faithfulness', 'answer relevance'])

K.lesson('judge', 'Judges, references and tools', f'''
<h3>Who corrects the papers</h3>
<p>You can have a thousand answers read by people. It is the best solution, and it takes two weeks. You can have a language model read them. It takes ten minutes and costs very little. This is called LLM as a judge.</p>
<p>It works surprisingly well if you observe a few rules. The first and most important one: ask small questions. &ldquo;How good is this answer on a scale from 1 to 10?&rdquo; brings a 7 today and an 8 tomorrow, and nobody can say why. &ldquo;Does this text support this sentence, yes or no?&rdquo; is a question on which two people would agree as well.</p>
{ts('judge.ts', JUDGE_TS, {4: 'One narrow question per sentence is easier to judge than one big score.', 6: 'Asking for JSON makes the verdict machine readable.', 14: 'A reply that is not JSON is not a score. Count it separately.'})}
<p>The instruction in the program asks for each sentence separately and demands the answer as JSON, so that a program can read it. From the two judgements one is supported and one is not, and that makes 0.5.</p>
<p>The third line of the output is instructive. The model did not deliver JSON but began to chat: &ldquo;Sure! Here is my verdict&rdquo;. The function returns NaN, that is &ldquo;no result&rdquo;, and not 0. The difference is important. If you counted it as 0, then every misunderstanding with the judge would look like an invented answer. So count separately how often the judge itself failed.</p>
<h3>The weaknesses of the judge</h3>
<p>Lianmin Zheng and others examined language models as judges in 2023. They often agree with people, but they have peculiarities. If you show them two answers, they tend to prefer the one that is shown first. They like longer answers, even if these say nothing more. And they tend to rate texts from their own family more highly.</p>
<p>Against this there are simple measures. Show pairs in both orders and only count the judgement if it is the same both times. Do not tell the judge which system wrote the answer. Take a different model for judging than for answering.</p>
<p>And above all: check the judge. Take a hundred of its judgements at random, judge them yourself without looking at its result, and compare. If you agree in 90 of 100 cases, you can work with it. If it is 65, then the instruction is unclear or the task is too hard for this model.</p>
{note('Use a different, ideally stronger, model as the judge than the one that wrote the answer, and never let the judge see which system produced which answer.', 'warn')}
<h3>Ready-made tools</h3>
{stack([
    ['Ragas', 'Faithfulness, response relevancy, context precision and recall', 'Python pipelines, quick start'],
    ['TruLens', 'The RAG triad with tracing', 'Seeing scores next to each call'],
    ['DeepEval', 'Pytest style test cases for LLM apps', 'Teams that already use pytest'],
    ['Your own judge', 'A narrow prompt and JSON verdicts', 'Full control and checked against people']])}
<p>These libraries contain tested instructions for all three marks and for several more. They save a lot of time at the beginning. Still, look at what they send to the model. The instructions were written in English for general texts. For contracts in Hindi or for medical answers you may have to adapt them.</p>
<p>If you have written sample answers, there is a fourth mark: correctness. Does the answer say the same as the sample, even in different words? This is the most meaningful of all and also the most expensive, because somebody has to write the samples.</p>
{see('genai', 'ga-rageval', 'Generative AI: evaluating RAG', 'The basics of generation metrics and LLM as a judge.')}
''', kw=['LLM as a judge', 'judge bias', 'reference answers', 'Ragas', 'TruLens', 'DeepEval', 'JSON verdict'])

K.lesson('blame', 'Finding which stage failed', f'''
<h3>Where does it hurt</h3>
<p>A good doctor does not ask only &ldquo;does it hurt&rdquo;. They press here and there and ask &ldquo;here?&rdquo; and &ldquo;and here?&rdquo;. After three questions they know which part to examine more closely.</p>
<p>For your system two questions are enough. Was the right page among those found? And was the answer right? Each can be answered with yes or no, so there are four cases.</p>
<p>Page found and answer right: everything is fine. Page not found and answer wrong: the search is to blame, and the language model could not do anything about it. Page found and answer still wrong: the model had what it needed and made nothing of it. Then look at the instruction, the order of the texts and the model.</p>
<p>The fourth case is the strangest. The page was not found, and still the answer is right. Either the model knew it from its training. This sounds pleasant and is dangerous, because next time its knowledge will be out of date. Or your golden set is incomplete, and there is a second page with the answer that nobody has marked.</p>
{run('blame')}
<p>Six questions were examined. Two are fine. Two fail in the search, one in the model, and one is the strange case. So where do you begin? With the search, because that is where the largest pile is. This sounds obvious. In reality very many teams begin by trying out another language model, because it is the most exciting part. In our example that would help with one question of six at most.</p>
{table(['Gold page found?', 'Answer right?', 'Meaning', 'Work on'], [
    ['Yes', 'Yes', 'Working', 'Nothing'],
    ['No', 'No', 'Retrieval failure', 'Chunking, hybrid search, rewrites, k'],
    ['Yes', 'No', 'Generation failure', 'Prompt, ordering, budget, model'],
    ['No', 'Yes', 'Model memory or a gap in the golden set', 'Check the judgments']])}
<h3>Reading ten errors</h3>
<p>When you know which pile is the largest, take ten cases from it and read them completely: the question, the texts found, the answer. Write one line for each about what went wrong. After ten lines you will nearly always see a pattern. &ldquo;In six of ten cases the answer was in a table.&rdquo; &ldquo;In four cases the customer wrote an old product name.&rdquo; Such a sentence is worth more than any average, for it tells you what to do on Monday.</p>
''', kw=['error analysis', 'failure buckets', 'retrieval failure', 'generation failure', 'debugging RAG'])

K.lesson('gate', 'Evaluation on every change', f'''
<h3>The bouncer at the door</h3>
<p>A bouncer lets nobody in who does not fulfil the rules, not even on a day when everybody is in a hurry. A gate in the development does the same. Before a change is taken over, the evaluation runs automatically. If a mark has fallen by more than what was agreed, the change stays outside.</p>
{run('gate')}
<p>The change in the example has brought two improvements: the hit rate rose from 0.86 to 0.88, and the system became faster. The MRR fell slightly, but within what is allowed. The faithfulness fell from 0.93 to 0.89. That is 4 points, and only 2 are allowed. The gate stays closed. Without it somebody would have announced happily that the search is better and faster now, and nobody would have mentioned that the system invents more.</p>
<p>Why is there a tolerance at all? Language models do not always answer in the same way. If you run the same test twice, the marks vary a little by themselves. Find out how much by running it five times without any change. The tolerance must be larger than this natural variation, or the gate will close at random and everyone will begin to ignore it.</p>
<h3>The average hides the victims</h3>
{pg('Compare two evaluation runs', COMPARE, {1: 'One row per run.', 2: 'avg of a boolean cast to int is the share of trues.', 4: 'Median latency with percentile_cont.', 9: 'Questions that hit before and miss now: regressions hidden by the average.'}, setup_sql=RUNS)}
<p>Compare the two runs. The hit rate is 0.75 both times. One could say that nothing has changed. The second query looks more closely and finds question 2: it was answered before and is not any more. At the same time question 3 has got better. In the average these two cancel each other out.</p>
<p>For the person who asks question 2, nothing has been cancelled out. Perhaps it is the most frequent question of all. So always look at both lists, what got better and what got worse, and decide with your eyes open.</p>
{pglab('Find the improvements', 'Return the <b>qid</b> of every question that <b>missed</b> in run <code>baseline</code> and <b>hit</b> in run <code>chunk400</code>, ordered by qid.',
       "SELECT qid\nFROM eval_runs\nWHERE run = 'chunk400' AND hit\nORDER BY qid;",
       "SELECT c.qid\nFROM eval_runs b\nJOIN eval_runs c ON c.qid = b.qid\nWHERE b.run = 'baseline' AND c.run = 'chunk400' AND NOT b.hit AND c.hit\nORDER BY c.qid;",
       setup_sql=RUNS, hint='Join the table to itself on qid, one side for each run.')}
<h3>After the release</h3>
<p>The golden set contains the questions that you know. In everyday life others come. So watch the signals of real users too. How often do they press thumbs down? How often do they click on a source? How often does the system say &ldquo;I do not know&rdquo;? How often does somebody ask the same thing again in other words within a minute? This last sign is particularly honest, because hardly anyone presses a button, but everyone who is not satisfied asks again.</p>
<p>Take five of these cases each week, find out the right page and add them to the golden set. This way it grows with reality, and the same mistake will not get past the gate a second time.</p>
<h3>Making test questions when there are none</h3>
<p>You want to begin with the evaluation, but there are no users yet and therefore no real questions. You can have a language model write some. You give it a piece of text and ask: &ldquo;Write a question that a customer would ask and that is answered by this text.&rdquo; With 200 pieces you have 200 questions after a few minutes, and you know for each one which piece is the right one.</p>
<p>This is a help for the start, but it has three weaknesses that you should know.</p>
<p>The first: the questions are too easy. The model takes over the words of the text, and then even the simplest search finds the piece. So ask for it differently: &ldquo;Do not use any noun that appears in the text&rdquo;, or &ldquo;Write like somebody who is annoyed and typing on the phone&rdquo;. Then throw out all questions that a plain word search answers in first place. The rest are the interesting ones.</p>
<p>The second: some questions make no sense without the text. &ldquo;What does the second point say?&rdquo; Nobody asks this who does not have the page in front of them. Go through the questions once and delete such ones. With 200 questions this takes half an hour.</p>
<p>The third: every question belongs to exactly one piece. Real people also ask things that need two pages, and things for which there is no page at all. You have to add both by hand, at least ten of each.</p>
<p>Treat these questions like the training wheels on a bicycle. As soon as real questions come in, replace them bit by bit. After three months the golden set should consist mostly of what real people have asked. A good evaluation with invented questions only proves that your system is good at answering invented questions.</p>
''', kw=['regression testing', 'CI', 'evaluation gate', 'baseline', 'online metrics', 'percentile_cont'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From taste to judgement</h3>
<p>At first you read ten answers and have a feeling. That is not worthless. Feelings notice things that no metric measures, such as an unfriendly tone. But they cannot tell you whether today is better than yesterday.</p>
<p>In the second stage come the three marks and the golden set. In the third they run by themselves, and nobody has to remember them. Experts also test on real users. Half of them get the old version and half the new one, and after a week they compare which half had to ask again less often. This is called an A/B test, and it has the last word, because in the end it is not the metric that has to be satisfied but the person.</p>
{ladder(
    '<p>Read answers and spot obvious mistakes.</p>',
    '<p>Context relevance, groundedness and answer relevance on a golden set.</p>',
    '<p>Failure buckets, LLM judges checked by people, CI gates per question.</p>',
    '<p>Online signals, A/B tests, and a golden set fed by production failures.</p>')}
<p>A wrong belief: once the evaluation has been set up, you can rely on the number. A number is only as good as the questions behind it. A golden set that is two years old measures how well you answer the questions of two years ago.</p>
{grow('Explain the RAG triad.', 'Score your pipeline on 50 questions and bucket the failures.', 'Run evaluation gates in CI for a product.')}
<h3>A gate for your own system</h3>
<p>In the lab you save the current state as a baseline, change the size of the pieces and let the comparison run. Print the list of questions that have become worse, not only the averages.</p>
{lab('Gate your pipeline', 'Save the golden set results of your full pipeline chapter as a baseline. Change the chunk size, run again, and write a script that prints regressions per question and exits with an error if hit rate or groundedness drops by more than 2 points.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>An answer can fail in three ways: the texts found do not fit, something was invented, or the question was missed. The RAG triad has a mark for each. A language model can judge if the questions are small, if it is checked by people and if its failures are counted separately. Two yes or no questions show whether the search or the model is to blame. Every change passes through a gate, and you look at the single questions and not only at the average.</p>
{recap([
    'The <b>RAG triad</b>: context relevance, groundedness and answer relevance.',
    '<b>LLM judges</b> help but have biases. Keep prompts narrow, ask for JSON, check against people.',
    'Bucket failures: <b>retrieval</b>, <b>generation</b>, or a gap in the golden set.',
    'Gate every change in CI, and look at <b>regressions per question</b>, not only averages.',
    'After release, watch thumbs down, citation clicks and I do not know rates.'],
    'Building RAG systems 2.3: graph based retrieval.')}
{files('Two tasks: groundedness by sentence, and a regression gate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Groundedness asks', ['Is the answer short?', 'Is every sentence of the answer supported by the retrieved context?', 'Is the search fast?', 'Is the context long?'], 1, 'Faithfulness.', 'Nothing invented.')
K.quiz('e', 'Low context relevance points at', ['The model', 'The retriever', 'The UI', 'The judge'], 1, 'Wrong pages.', 'Fix retrieval.')
K.quiz('e', 'Answer relevance asks', ['Is the answer cited?', 'Does the answer address the question?', 'Is it grounded?', 'Is it fast?'], 1, 'On topic.', 'Third leg of the triad.')
K.quiz('e', 'Gold page found, answer wrong. Which stage failed?', ['Retrieval', 'Generation', 'Ingestion', 'None'], 1, 'Right page, wrong use.', 'Prompt, ordering or model.')
K.quiz('m', 'A known bias of LLM judges is', ['Preferring short answers always', 'Preferring the first option shown or longer answers', 'Refusing to judge', 'None'], 1, 'Position and length.', 'Zheng et al. 2023.')
K.quiz('m', 'A judge reply that is not valid JSON should count as', ['A score of 0', 'A judge failure, tracked separately', 'A score of 1', 'Ignored silently'], 1, 'Not a score.', 'Count failures.')
K.quiz('m', 'Why look at per question regressions?', ['Speed', 'An unchanged average can hide questions that broke', 'Storage', 'It is required'], 1, 'Averages hide.', 'Join run to run.')
K.quiz('m', 'avg(hit::int) on a boolean column gives', ['The count', 'The share of true values', 'An error', 'The median'], 1, 'True is 1.', 'A rate.')
K.quiz('h', 'Gold page not retrieved but the answer is right. Two likely reasons?', ['Bug in SQL', 'The model knew it from training, or the golden set misses another page that answers it', 'Lucky judge only', 'None'], 1, 'Memory or a gap.', 'Check the judgments.')
K.quiz('h', 'Which is an online signal after release?', ['nDCG@10', 'Thumbs down rate and citation clicks', 'Chunk size', 'Index type'], 1, 'Real users.', 'Watch them.')
K.quiz('x', 'Interview: how do you stop a prompt change from quietly hurting your RAG app?', ['Test by hand', 'Run the golden set in CI, compare per question with the baseline, block on metric drops beyond tolerance, and watch online signals after release', 'Never change prompts', 'Ask users'], 1, 'Gate.', 'Per question and online.')

K.calc('e', '3 answer sentences, 2 supported. Groundedness?', '0.67', 'Supported / total.', ['2 / 3.', 'Two decimals.', eq('0.67')], check=round(2 / 3, 2), tol=0.01)
K.calc('e', '50 questions, 38 with the gold page in top 5. Hit rate in percent?', '76', 'Share.', ['38 / 50.', 'Times 100.', eq('76%')], check=76)
K.calc('m', '20 failures: 12 retrieval, 6 generation, 2 golden set gaps. Percent retrieval?', '60', 'Share of failures.', ['12 / 20.', 'Times 100.', eq('60%')], check=60)
K.calc('m', 'Faithfulness 0.93 to 0.89, tolerance 0.02. Drop beyond tolerance, 2 decimals?', '0.02', 'Drop minus tolerance.', ['Drop 0.04.', 'Minus 0.02.', eq('0.02')], check=0.02, tol=0.001)
K.calc('h', 'Judging 200 answers with 3 sentences each, 0.0004 dollars per sentence judgment. Dollars per run?', '0.24', 'Count judgments.', ['600 judgments.', '&times; 0.0004.', eq('0.24 dollars')], check=0.24)
K.calc('h', 'Judge agrees with people on 172 of 200 labels. Agreement percent?', '86', 'Share.', ['172 / 200.', 'Times 100.', eq('86%')], check=86)

K.assign('ground', 'e', 'Groundedness by sentence',
         '<p>Write <code>groundedness(answer, context)</code>. Split the answer into sentences on <code>.</code>, dropping empty pieces. A sentence is supported when every one of its lower case words, with punctuation stripped, appears in the lower case context words. Return the share of supported sentences rounded to 2 decimals, or 0.0 for no sentences.</p>',
         '''
def groundedness(answer, context):
    # your code here
    pass
''', [('groundedness("Refunds take 7 days. You get a gift.", "Refunds take 7 days.")', 0.5), ('groundedness("Refunds take 7 days.", "refunds take 7 days to arrive")', 1.0), ('groundedness("", "x")', 0.0)],
         '''
def groundedness(answer, context):
    ctx = {w.strip(".,?!").lower() for w in context.split()}
    sents = [s.strip() for s in answer.split(".") if s.strip()]
    if not sents:
        return 0.0
    ok = sum(all(w.strip(".,?!").lower() in ctx for w in s.split()) for s in sents)
    return round(ok / len(sents), 2)
''', 'Build a set of context words once, then test each sentence.', '<p>An LLM judge replaces the word test, but the shape is the same.</p>')
K.assign('gate', 'm', 'A regression gate',
         '<p>Write <code>gate(base, cand, tol)</code>. All three are dicts keyed by metric name, where higher is better. Return a sorted list of metrics where <code>base - cand</code> is greater than <code>tol</code> for that metric (compare after rounding the drop to 6 decimals).</p>',
         '''
def gate(base, cand, tol):
    # your code here
    pass
''', [('gate({"hit": 0.86, "mrr": 0.71}, {"hit": 0.88, "mrr": 0.66}, {"hit": 0.01, "mrr": 0.03})', ['mrr']), ('gate({"a": 0.5}, {"a": 0.49}, {"a": 0.01})', []), ('gate({"a": 0.9, "b": 0.9}, {"a": 0.1, "b": 0.1}, {"a": 0.0, "b": 0.0})', ['a', 'b'])],
         '''
def gate(base, cand, tol):
    return sorted(m for m in base if round(base[m] - cand[m], 6) > tol[m])
''', 'One comprehension. Round the drop to avoid floating point surprises.', '<p>Run it in CI and fail the build when the list is not empty.</p>')

K.must('Triad', 'Context relevance, groundedness (faithfulness) and answer relevance, as named by TruLens.')
K.must('Judges', 'LLM judges have position and length biases (2023). Narrow prompts, JSON, checked against people.')
K.must('Blame', 'Gold page found or not, answer right or not: four buckets that point at the stage to fix.')
K.must('Gates', 'Golden set in CI, per question regressions, tolerances per metric.')
K.must('Online', 'Thumbs down, citation clicks and I do not know rates after release.')

T = K.topic(
    slug='rg-eval', topic='rg-eval', step=(2, 'Answers you can trust', 'rg-b2', 'Wire the full pipeline with citations, evaluate it end to end, and add graph based retrieval.', 'Building RAG systems'),
    title='Evaluating RAG end to end', short='RAG evaluation', badge='2.2', minutes=45,
    lead='How to grade a whole RAG system: the RAG triad of context relevance, groundedness and answer relevance, careful LLM judges, sorting failures by stage, and regression gates that compare runs question by question.',
    desc='RAG evaluation, RAG triad, context relevance, groundedness, faithfulness, answer relevance, LLM as a judge, Ragas, TruLens, DeepEval, error analysis, regression testing, CI gate, online metrics',
    summary='The triad, careful judges, failure buckets and CI gates.',
    keywords=['RAG evaluation', 'faithfulness', 'RAG triad', 'LLM judge', 'regression gate'],
    recap='<p>Score every answer three ways, blame the right stage, and gate every change.</p>',
    added='2026-12-07')
