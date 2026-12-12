# Hybrid search and ranking 2.3: measuring retrieval. Checked against Jarvelin and Kekalainen 2002 (Cumulated gain based
# evaluation of IR techniques, ACM TOIS 20(4), the source of DCG and nDCG), Manning, Raghavan and Schutze, Introduction to
# Information Retrieval chapter 8 (precision, recall, MRR, pooling), Thakur et al. 2021 (BEIR, nDCG@10 as the main metric),
# the MTEB leaderboard (retrieval tasks report nDCG@10), the ranx README (Qrels, Run, evaluate) and the Ragas docs
# (context precision and context recall).
import math
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-metrics')
K = Kit()

K.code('metrics', r'''
# Precision, recall, reciprocal rank and nDCG for one ranked list
import math

rels = [0, 2, 1, 0, 2]      # relevance of results 1..5 (0 no, 1 partly, 2 fully)
total_relevant = 3          # relevant pages that exist for this question
k = 5

top = rels[:k]
hits = sum(1 for r in top if r > 0)
precision = hits / k
recall = hits / total_relevant
first = next((i for i, r in enumerate(rels) if r > 0), None)
rr = 0 if first is None else 1 / (first + 1)

def dcg(values):
    return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(values))

ndcg = dcg(top) / dcg(sorted(rels, reverse=True)[:k])
print(f"precision@{k} = {precision:.3f}")
print(f"recall@{k}    = {recall:.3f}")
print(f"RR           = {rr:.3f}")
print(f"nDCG@{k}      = {ndcg:.3f}")
''')

K.code('compare', r'''
# Compare two retrievers on a small golden set with hit rate@3 and MRR
golden = {                      # question -> the page that answers it
    "refund time xj-4471": "p1",
    "money back card": "p2",
    "battery life": "p3",
    "return without box": "p4",
}
keyword_only = {
    "refund time xj-4471": ["p1", "p5", "p2"],
    "money back card": ["p6", "p5", "p7"],
    "battery life": ["p3", "p1", "p6"],
    "return without box": ["p5", "p4", "p1"],
}
hybrid = {
    "refund time xj-4471": ["p1", "p2", "p5"],
    "money back card": ["p2", "p1", "p6"],
    "battery life": ["p3", "p6", "p1"],
    "return without box": ["p4", "p5", "p1"],
}

def evaluate(results):
    hit, rr = 0, 0.0
    for q, answer in golden.items():
        ranked = results[q][:3]
        if answer in ranked:
            hit += 1
            rr += 1 / (ranked.index(answer) + 1)
    n = len(golden)
    return hit / n, rr / n

for name, res in [("keyword only", keyword_only), ("hybrid", hybrid)]:
    h, m = evaluate(res)
    print(f"{name:13} hit@3 = {h:.2f}   MRR = {m:.3f}")
''', long=True)

NDCG_TS = '''// nDCG@k with graded relevance: gain 2^rel - 1, discount log2(rank + 1)
const dcg = (rels: number[]): number =>
  rels.reduce((sum, r, i) => sum + (2 ** r - 1) / Math.log2(i + 2), 0);

function ndcgAtK(rels: number[], k: number): number {
  const top = rels.slice(0, k);
  const ideal = [...rels].sort((a, b) => b - a).slice(0, k);
  const best = dcg(ideal);
  return best === 0 ? 0 : dcg(top) / best;
}

console.log(ndcgAtK([0, 2, 1, 0, 2], 5).toFixed(3));
console.log(ndcgAtK([2, 2, 1, 0, 0], 5).toFixed(3));
console.log(ndcgAtK([0, 0, 0, 1, 2], 5).toFixed(3));'''

EVAL_TABLES = '''
CREATE TABLE judgments (qid int, doc text, rel int);
CREATE TABLE results (qid int, rank int, doc text);
INSERT INTO judgments VALUES (1,'d2',2),(1,'d5',1),(2,'d7',2),(3,'d1',2),(3,'d9',1);
INSERT INTO results VALUES (1,1,'d4'),(1,2,'d2'),(1,3,'d5'),(2,1,'d7'),(2,2,'d3'),(2,3,'d8'),(3,1,'d6'),(3,2,'d8'),(3,3,'d3');
'''

METRICS_SQL = '''WITH hits AS (
  SELECT r.qid, r.rank, j.rel
  FROM results r
  LEFT JOIN judgments j ON j.qid = r.qid AND j.doc = r.doc
  WHERE r.rank <= 3
)
SELECT qid,
       count(rel) AS relevant_in_top3,
       round(count(rel) / 3.0, 3) AS precision_at_3,
       round(count(rel)::numeric / (SELECT count(*) FROM judgments j WHERE j.qid = hits.qid), 3) AS recall_at_3,
       round(coalesce(1.0 / min(rank) FILTER (WHERE rel > 0), 0), 3) AS rr
FROM hits
GROUP BY qid
ORDER BY qid;'''

RANX_PY = '''# uv add ranx
from ranx import Qrels, Run, evaluate

qrels = Qrels({"q1": {"d2": 2, "d5": 1}, "q2": {"d7": 2}, "q3": {"d1": 2, "d9": 1}})
run = Run({"q1": {"d4": 0.9, "d2": 0.8, "d5": 0.7},
           "q2": {"d7": 0.9, "d3": 0.5, "d8": 0.4},
           "q3": {"d6": 0.9, "d8": 0.6, "d3": 0.2}})

print(evaluate(qrels, run, ["precision@3", "recall@3", "mrr", "ndcg@3"]))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'If you cannot measure it, you are guessing', f'''
{talk('Every chapter so far offered a choice: chunk size, embedding model, HNSW settings, hybrid or not, a re-ranker, a query rewrite. The only honest way to choose is to measure. You need a set of test questions, a note of which pages answer each one, and a few numbers that say how well a search did. A school exam works the same way. The teacher has an answer key and marks each paper against it. The animation lets you type how good each result was and watch the four common scores appear.')}
{wwh('Retrieval metrics compare a ranked result list with relevance judgments: precision@k, recall@k, hit rate, reciprocal rank and nDCG@k.',
     'Without numbers, a change that feels better can quietly make search worse. The answer step of RAG can never fix a page that was not retrieved.',
     'Build a golden set of questions with judged pages, run each retriever, compute the metrics, and keep the change only if the numbers improve.')}
{viz('rgmetrics')}
''', kw=['retrieval evaluation', 'retrieval metrics', 'golden set', 'relevance judgments'])

K.lesson('scores', 'Precision, recall, MRR and nDCG', f'''
{talk('Precision at k asks how much of the top k was useful. Recall at k asks how much of all the useful pages made it into the top k. For RAG, recall usually matters more, because a missing page cannot be used at all, while one extra page only costs a little prompt space. Reciprocal rank looks only at the first useful result: 1 if it is first, one half if second, one third if third. Averaged over many questions it is called MRR. nDCG, from Järvelin and Kekäläinen in 2002, allows grades such as partly and fully relevant, rewards good pages near the top, and divides by the best possible order so the score sits between 0 and 1.')}
{run('metrics')}
{table(['Metric', 'Question it answers', 'Grades?', 'Good for'], [
    ['Precision@k', 'How much of the top k is relevant?', 'No', 'Prompt space, noise'],
    ['Recall@k', 'How many relevant pages did we find?', 'No', 'RAG, where a miss is fatal'],
    ['Hit rate@k', 'Was at least one relevant page in the top k?', 'No', 'Questions with one answer page'],
    ['MRR', 'How high is the first relevant page?', 'No', 'Single answer lookups'],
    ['nDCG@k', 'Are the best pages near the top?', 'Yes', 'Graded judgments, benchmarks']])}
{note('BEIR and the MTEB retrieval leaderboard both report nDCG@10. When you read a model card that quotes one retrieval number, it is usually that one.', 'exam')}
{ts('ndcg.ts', NDCG_TS, {2: 'Gain 2^rel - 1 makes fully relevant pages count much more than partly relevant ones.', 7: 'The ideal order sorts all judged results, best first.', 8: 'If nothing is relevant the score is 0, not a division by zero.'})}
''', kw=['precision@k', 'recall@k', 'hit rate', 'MRR', 'mean reciprocal rank', 'nDCG', 'DCG', 'graded relevance'])

K.lesson('golden', 'Building a golden set', f'''
{talk('A golden set is a list of real questions with the pages that answer them. Start with 50 to 100 questions taken from search logs or support tickets, not ones you invented while looking at the documents, because invented questions copy the document wording and make keyword search look too good. Mark each returned page 0, 1 or 2. Nobody can judge every page in a large library, so judge the top results from several systems together. Information retrieval calls this pooling. A language model can help label at scale, and tools such as Ragas offer context precision and context recall, but check a sample of its labels by hand before trusting them.')}
{steps('Make a golden set', [
    '<b>Collect.</b> Take 50 to 100 real questions from logs or tickets, including follow ups and typos.',
    '<b>Pool.</b> Run every retriever you want to compare and merge their top 10 results per question.',
    '<b>Judge.</b> Mark each pooled page 0, 1 or 2. Two people on a sample show how much judges agree.',
    '<b>Freeze.</b> Save it with a version number. Never tune on the same questions you report.',
    '<b>Grow.</b> Add every question that a user reported as a bad answer.'])}
{run('compare')}
{note('Split the golden set. Tune chunk size, k and weights on one half, then report the numbers on the other half. Otherwise you fit the test.', 'warn')}
''', kw=['golden set', 'test set', 'pooling', 'relevance labels', 'LLM judge', 'Ragas', 'context recall', 'context precision'])

K.lesson('sql', 'Metrics in SQL and in a library', f'''
{talk('If your results and judgments already live in PostgreSQL, a short query gives the per question scores. A LEFT JOIN keeps results that have no judgment, which count as not relevant. For larger evaluations, a library saves mistakes. ranx and pytrec_eval read the standard qrels and run format used by TREC and compute dozens of metrics the same way every time.')}
{pg('Precision, recall and reciprocal rank per question', METRICS_SQL, {3: 'Each result row, with its judged relevance if there is one.', 4: 'LEFT JOIN: an unjudged result gets rel NULL, which count() skips.', 9: 'Divide by the number of relevant pages that exist for that question.', 10: 'FILTER keeps only relevant rows, so min(rank) is the first hit.'}, setup_sql=EVAL_TABLES)}
{pglab('Hit rate per question', 'Using <code>results</code> and <code>judgments</code>, return <b>qid</b> and <b>hit</b>, which is 1 if at least one result ranked 3 or better has a judgment, else 0. Order by qid.',
       "SELECT qid, 0 AS hit\nFROM results\nGROUP BY qid\nORDER BY qid;",
       "SELECT r.qid, CASE WHEN count(j.rel) > 0 THEN 1 ELSE 0 END AS hit\nFROM results r\nLEFT JOIN judgments j ON j.qid = r.qid AND j.doc = r.doc\nWHERE r.rank <= 3\nGROUP BY r.qid\nORDER BY r.qid;",
       setup_sql=EVAL_TABLES, hint='LEFT JOIN judgments on qid and doc, keep rank 3 or better, and count the joined rel values.')}
{show('evaluate_with_ranx.py', RANX_PY, {4: 'Qrels: the judged pages and grades for each question.', 5: 'Run: what your retriever returned, with scores.', 9: 'Metric names follow the usual name@k form.'}, 'python')}
''', kw=['SQL evaluation', 'LEFT JOIN', 'FILTER', 'ranx', 'pytrec_eval', 'qrels', 'TREC run format'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know that a test with an answer key beats a feeling. Intermediate learners compute recall, MRR and nDCG on a golden set. Professionals freeze the set, split it, run it on every change and watch the numbers in a dashboard. Experts design graded judgments, check judge agreement, and test whether a gain is bigger than chance before shipping.')}
{ladder(
    '<p>An answer key and a score for each search.</p>',
    '<p>Precision, recall, hit rate, MRR and nDCG at k.</p>',
    '<p>Pooled golden sets, held out halves, metrics on every change.</p>',
    '<p>Judge agreement, LLM labelling checked by people, significance tests across questions.</p>')}
{grow('Explain the four scores in plain words.', 'Build a 50 question golden set and compare two retrievers.', 'Run retrieval evaluation in CI for a product.')}
{lab('Measure your own search', 'Take 30 questions from the lab in the RAG lab chapter. Judge the top 5 results of keyword search and of hybrid search. Report hit rate@5, MRR and nDCG@5 for both.')}
{see('genai', 'ga-rageval', 'Generative AI: evaluating RAG', 'Answer quality metrics such as faithfulness, which sit on top of retrieval metrics.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Precision@k</b> is the share of the top k that is relevant. <b>Recall@k</b> is the share of relevant pages found.',
    '<b>Hit rate</b> and <b>MRR</b> care about the first relevant page.',
    '<b>nDCG@k</b> (2002) uses grades and position, and is what BEIR and MTEB report at k = 10.',
    'A <b>golden set</b> of real, pooled, judged questions makes every choice measurable.',
    'Tune on one half, report on the other.'],
    'Building RAG systems 1.1: ingesting documents.')}
{files('Two tasks: precision and recall at k, and nDCG at k.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Recall@5 measures', ['Speed', 'The share of all relevant pages that appear in the top 5', 'The share of the top 5 that is relevant', 'Cost'], 1, 'Found out of existing.', 'Recall looks at what exists.')
K.quiz('e', 'Precision@5 measures', ['The share of the top 5 that is relevant', 'Pages found overall', 'Latency', 'Index size'], 0, 'Useful out of shown.', 'Divide by k.')
K.quiz('e', 'The first relevant result is at rank 4. Reciprocal rank?', ['4', '0.25', '0.4', '1'], 1, '1 / rank.', '1 / 4.')
K.quiz('e', 'A golden set is', ['A paid index', 'Test questions with judged answer pages', 'A cache', 'A model'], 1, 'Answer key.', 'Questions plus judgments.')
K.quiz('m', 'Why does recall often matter more than precision in RAG?', ['It is easier', 'A page that was not retrieved can never be used, while an extra page only costs prompt space', 'It is faster', 'It is required by law'], 1, 'Misses are fatal.', 'The model cannot cite what it never saw.')
K.quiz('m', 'nDCG differs from MRR because it', ['Ignores order', 'Uses graded relevance and every position in the top k', 'Needs SQL', 'Is always 1'], 1, 'Grades and positions.', 'Järvelin and Kekäläinen 2002.')
K.quiz('m', 'Pooling means', ['Merging the top results of several systems and judging only those', 'Sharing GPUs', 'Averaging embeddings', 'Connection pooling'], 0, 'Judge the pool.', 'From TREC practice.')
K.quiz('m', 'Questions invented while reading the documents tend to', ['Be harder', 'Copy the document wording and flatter keyword search', 'Have no answers', 'Be ideal'], 1, 'Wording bias.', 'Use real logs.')
K.quiz('h', 'BEIR and MTEB retrieval report mainly', ['Accuracy', 'nDCG@10', 'BLEU', 'F1'], 1, 'Benchmarks.', 'nDCG at 10.')
K.quiz('h', 'Why split the golden set into tune and report halves?', ['Speed', 'Tuning on the reported questions overstates the gain', 'Storage', 'It is required by ranx'], 1, 'Overfitting.', 'Report on unseen questions.')
K.quiz('x', 'Interview: a new embedding model "feels better". How do you decide?', ['Ship it', 'Run both on a frozen, held out golden set, compare recall@k and nDCG@10, check the gain is larger than chance, then decide', 'Ask one user', 'Compare model sizes'], 1, 'Measure.', 'Numbers on held out questions.')

K.calc('e', '2 relevant results in the top 5. Precision@5?', '0.4', 'Divide by k.', ['2 relevant.', 'k is 5.', eq('2 / 5 = 0.4')], check=0.4)
K.calc('e', '2 of the 4 relevant pages are in the top 5. Recall@5?', '0.5', 'Found / existing.', ['2 found.', '4 exist.', eq('2 / 4 = 0.5')], check=0.5)
K.calc('m', 'Reciprocal ranks 1, 0.5 and 0 for three questions. MRR?', '0.5', 'Average.', ['Sum 1.5.', 'Three questions.', eq('1.5 / 3 = 0.5')], check=0.5)
K.calc('m', 'Relevance 2, 0, 1 in ranks 1 to 3. DCG with gain 2<sup>rel</sup> - 1?', '3.5', 'Gain over log2(rank + 1).', ['Rank 1: 3 / 1 = 3.', 'Rank 3: 1 / log2(4) = 0.5.', eq('3 + 0 + 0.5 = 3.5')], check=3.5)
K.calc('h', 'Same list. Ideal order is 2, 1, 0. nDCG@3 to 3 decimals?', '0.964', 'DCG / ideal DCG.', ['Ideal: 3 + 1 / log2(3) = 3.631.', 'DCG = 3.5.', eq('3.5 / 3.631 = 0.964')], check=round(3.5 / (3 + 1 / math.log2(3)), 3), tol=0.001)
K.calc('h', 'Hit rate@5 is 17 of 20 questions. Percent?', '85', 'Share of questions.', ['17 / 20.', 'Times 100.', eq('85%')], check=85)

K.assign('pr', 'e', 'Precision and recall at k',
         '<p>Write <code>precision_recall(rels, total, k)</code>. <code>rels</code> lists the relevance of each result in rank order (0 means not relevant). Return a tuple of precision@k and recall@k, each rounded to 3 decimals.</p>',
         '''
def precision_recall(rels, total, k):
    # your code here
    pass
''', [('precision_recall([0, 2, 1, 0, 2], 3, 5)', (0.6, 1.0)), ('precision_recall([0, 0, 1], 4, 3)', (0.333, 0.25)), ('precision_recall([0, 0], 2, 2)', (0.0, 0.0))],
         '''
def precision_recall(rels, total, k):
    hits = sum(1 for r in rels[:k] if r > 0)
    return round(hits / k, 3), round(hits / total, 3)
''', 'Count results above 0 in the first k.', '<p>Precision divides by k. Recall divides by the relevant pages that exist.</p>')
K.assign('ndcg', 'm', 'nDCG at k',
         '<p>Write <code>ndcg(rels, k)</code> with gain <code>2**rel - 1</code> and discount <code>log2(rank + 1)</code>, ranks from 1. Divide by the DCG of the same values sorted best first. Return 0.0 if the ideal DCG is 0, otherwise round to 3 decimals.</p>',
         '''
import math

def ndcg(rels, k):
    # your code here
    pass
''', [('ndcg([0, 2, 1, 0, 2], 5)', 0.659), ('ndcg([2, 2, 1, 0, 0], 5)', 1.0), ('ndcg([0, 0], 2)', 0.0)],
         '''
import math

def ndcg(rels, k):
    def dcg(values):
        return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(values))
    best = dcg(sorted(rels, reverse=True)[:k])
    return 0.0 if best == 0 else round(dcg(rels[:k]) / best, 3)
''', 'Write a small dcg helper and call it twice.', '<p>The same formula BEIR and MTEB use, with k = 10.</p>')

K.must('Recall first', 'In RAG a missing page cannot be used. Watch recall@k and hit rate before precision.')
K.must('Rank metrics', 'MRR rewards the first relevant page near the top. nDCG@k (2002) uses grades and every position.')
K.must('Benchmarks', 'BEIR and the MTEB retrieval leaderboard report nDCG@10.')
K.must('Golden set', 'Real questions from logs, pooled results, graded judgments, frozen with a version.')
K.must('Fair tests', 'Tune on one half, report on the other, and check an LLM judge against human labels.')

T = K.topic(
    slug='rg-metrics', topic='rg-metrics', step=(2, 'Better ranking', 'rg-h2', 'Re-rank results, improve the question and measure retrieval quality.', 'Hybrid search and ranking'),
    title='Measuring retrieval quality', short='Retrieval metrics', badge='2.3', minutes=40,
    lead='How to tell whether a search change really helps: precision, recall, hit rate, MRR and nDCG at k, golden sets with pooled judgments, and the same scores in Python, TypeScript, SQL and ranx.',
    desc='retrieval evaluation, precision at k, recall at k, hit rate, mean reciprocal rank, MRR, nDCG, DCG, graded relevance, golden set, pooling, BEIR, MTEB, ranx, Ragas context recall',
    summary='Precision, recall, hit rate, MRR and nDCG on a frozen golden set.',
    keywords=['retrieval metrics', 'nDCG', 'MRR', 'recall@k', 'golden set'],
    recap='<p>Measure every retrieval change on a frozen, held out golden set before you keep it.</p>',
    added='2026-12-07')
