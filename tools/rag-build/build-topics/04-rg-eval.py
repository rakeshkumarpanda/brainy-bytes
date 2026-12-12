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
{talk('The retrieval metrics chapter measured search on its own. Now we grade the whole system, from question to answer. Three questions cover most problems. Did we fetch pages that match the question? That is context relevance. Does every sentence of the answer come from those pages? That is groundedness, also called faithfulness. Does the answer actually address what was asked? That is answer relevance. TruLens calls these the RAG triad. A low score on the first points at the retriever, on the second at the model inventing things, and on the third at the prompt or the model missing the point.')}
{wwh('End to end RAG evaluation scores context relevance, groundedness and answer relevance, plus correctness against a reference answer, latency and cost.',
     'Good retrieval does not guarantee a good answer, and a fluent answer can still be invented. You need to know which stage failed.',
     'Run a golden set through the full pipeline, score each answer with checks and a careful LLM judge, bucket failures by stage, and gate every change in CI.')}
{viz('rgeval')}
{run('triad')}
''', kw=['RAG evaluation', 'RAG triad', 'context relevance', 'groundedness', 'faithfulness', 'answer relevance'])

K.lesson('judge', 'Judges, references and tools', f'''
{talk('Word overlap is a rough stand in. Real systems ask a language model to judge, sentence by sentence, whether the context supports the answer. LLM judges are useful but not neutral. Zheng and others showed in 2023 that they can prefer the first option they see and longer answers. So keep judge prompts narrow, ask for JSON, treat a broken reply as a judge failure rather than a zero, and compare a sample of judge labels with labels from people. When you have reference answers, you can also check correctness directly. Libraries such as Ragas and TruLens package these metrics so you do not write every prompt yourself.')}
{ts('judge.ts', JUDGE_TS, {4: 'One narrow question per sentence is easier to judge than one big score.', 6: 'Asking for JSON makes the verdict machine readable.', 14: 'A reply that is not JSON is not a score. Count it separately.'})}
{stack([
    ['Ragas', 'Faithfulness, response relevancy, context precision and recall', 'Python pipelines, quick start'],
    ['TruLens', 'The RAG triad with tracing', 'Seeing scores next to each call'],
    ['DeepEval', 'Pytest style test cases for LLM apps', 'Teams that already use pytest'],
    ['Your own judge', 'A narrow prompt and JSON verdicts', 'Full control and checked against people']])}
{note('Use a different, ideally stronger, model as the judge than the one that wrote the answer, and never let the judge see which system produced which answer.', 'warn')}
{see('genai', 'ga-rageval', 'Generative AI: evaluating RAG', 'The basics of generation metrics and LLM as a judge.')}
''', kw=['LLM as a judge', 'judge bias', 'reference answers', 'Ragas', 'TruLens', 'DeepEval', 'JSON verdict'])

K.lesson('blame', 'Finding which stage failed', f'''
{talk('Two simple facts per question tell you where to look. Was the gold page in the top results, and was the answer right? Right page and right answer means the system works. Wrong page and wrong answer means retrieval failed, so work on chunks, hybrid search or rewrites. Right page and wrong answer means the model failed, so work on the prompt, ordering or the model. Wrong page but right answer means the model knew it anyway, or your golden set is missing a page. Sort every failure into these four boxes and fix the biggest box first.')}
{run('blame')}
{table(['Gold page found?', 'Answer right?', 'Meaning', 'Work on'], [
    ['Yes', 'Yes', 'Working', 'Nothing'],
    ['No', 'No', 'Retrieval failure', 'Chunking, hybrid search, rewrites, k'],
    ['Yes', 'No', 'Generation failure', 'Prompt, ordering, budget, model'],
    ['No', 'Yes', 'Model memory or a gap in the golden set', 'Check the judgments']])}
''', kw=['error analysis', 'failure buckets', 'retrieval failure', 'generation failure', 'debugging RAG'])

K.lesson('gate', 'Evaluation on every change', f'''
{talk('An evaluation that runs once is a report. One that runs on every change is a safety net. Store each run with its scores per question. Compare a candidate with the baseline and block the change if any metric drops more than an agreed amount. Look at questions too, not only averages. In the example below the new chunk size keeps the same hit rate, but one question that worked before now fails. Averages hide that. After release, watch real signals such as thumbs down, clicks on citations and questions that end in I do not know.')}
{run('gate')}
{pg('Compare two evaluation runs', COMPARE, {1: 'One row per run.', 2: 'avg of a boolean cast to int is the share of trues.', 4: 'Median latency with percentile_cont.', 9: 'Questions that hit before and miss now: regressions hidden by the average.'}, setup_sql=RUNS)}
{pglab('Find the improvements', 'Return the <b>qid</b> of every question that <b>missed</b> in run <code>baseline</code> and <b>hit</b> in run <code>chunk400</code>, ordered by qid.',
       "SELECT qid\nFROM eval_runs\nWHERE run = 'chunk400' AND hit\nORDER BY qid;",
       "SELECT c.qid\nFROM eval_runs b\nJOIN eval_runs c ON c.qid = b.qid\nWHERE b.run = 'baseline' AND c.run = 'chunk400' AND NOT b.hit AND c.hit\nORDER BY c.qid;",
       setup_sql=RUNS, hint='Join the table to itself on qid, one side for each run.')}
''', kw=['regression testing', 'CI', 'evaluation gate', 'baseline', 'online metrics', 'percentile_cont'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners read a few answers and judge by feel. Intermediate learners score the triad on a golden set. Professionals bucket failures by stage, use checked LLM judges and gate every change in CI. Experts combine offline gates with online signals and A/B tests, and keep the golden set growing from real failures.')}
{ladder(
    '<p>Read answers and spot obvious mistakes.</p>',
    '<p>Context relevance, groundedness and answer relevance on a golden set.</p>',
    '<p>Failure buckets, LLM judges checked by people, CI gates per question.</p>',
    '<p>Online signals, A/B tests, and a golden set fed by production failures.</p>')}
{grow('Explain the RAG triad.', 'Score your pipeline on 50 questions and bucket the failures.', 'Run evaluation gates in CI for a product.')}
{lab('Gate your pipeline', 'Save the golden set results of your full pipeline chapter as a baseline. Change the chunk size, run again, and write a script that prints regressions per question and exits with an error if hit rate or groundedness drops by more than 2 points.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
