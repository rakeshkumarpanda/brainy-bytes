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
<h3>The cook who never tastes</h3>
<p>A cook changes the recipe for a soup. A little more salt, less garlic, a different kind of tomato. Then the soup is served, and nobody tastes it. The next day the cook changes something again. After a month the soup is a completely different one, and no one can say whether it has become better or worse.</p>
<p>Many search systems are built like this. Somebody hears that pieces of 500 characters are better than those of 1,000. They change it, try three questions, and the results look good. Whether they were just as good before, nobody knows. And whether ten other questions have become worse, nobody notices until a customer complains.</p>
<p>You have met many possibilities in the last chapters: other index settings, hybrid search, re-ranking, rewritten questions. Each of them can help, and each can do harm. There is only one way of finding out. You have to taste, with the same spoon every time.</p>
<h3>An examination with an answer key</h3>
<p>In school the teacher has a sheet with the right answers. They compare each paper with this sheet and count the points. It does not matter whether they like the pupil, or whether the handwriting is beautiful. Two teachers with the same sheet reach the same mark.</p>
<p>For a search you need three things for this. First, a list of real questions. Second, for each question a note of which pages answer it. That is the answer key. Third, a rule for how a result becomes a number. Such a rule is called a metric.</p>
{wwh('Retrieval metrics compare a ranked result list with relevance judgments: precision@k, recall@k, hit rate, reciprocal rank and nDCG@k.',
     'Without numbers, a change that feels better can quietly make search worse. The answer step of RAG can never fix a page that was not retrieved.',
     'Build a golden set of questions with judged pages, run each retriever, compute the metrics, and keep the change only if the numbers improve.')}
<h3>Give marks yourself</h3>
<p>In the animation you are the teacher. There are five results, and you decide for each whether it is useless with 0, partly helpful with 1 or fully helpful with 2. In the given example the marks are 0, 2, 1, 0, 2.</p>
{viz('rgmetrics')}
<p>Four numbers come out of the same list, and they do not agree. Three of five results are useful, so precision is 0.6. All three useful pages that exist were found, so recall is 1.0. The first useful one is in second place, so the reciprocal rank is 0.5. And nDCG says 0.659, because the good pages are not quite at the front.</p>
<p>So is this search good or bad? That depends on what you need. For a language model that reads all five pages, it is good, since nothing is missing. For a person who only looks at the first result, it is poor. That is why there are several metrics, and why you choose one before you measure.</p>
<p>Now swap the first two marks, so that the list begins with 2. Precision and recall remain as they are. Only the other two get better. This tells you which of them look at the order and which do not.</p>
''', kw=['retrieval evaluation', 'retrieval metrics', 'golden set', 'relevance judgments'])

K.lesson('scores', 'Precision, recall, MRR and nDCG', f'''
<h3>Mushrooms in the basket</h3>
<p>You come home from the forest with a basket of ten mushrooms. Six are edible. Your precision is 6 out of 10: how much of what I brought is good. But in the forest there were twenty edible ones. Your recall is 6 out of 20: how much of the good did I find.</p>
<p>The two pull in different directions. If you pick everything you see, you have all the edible ones and many poisonous ones too: high recall, low precision. If you only take the one mushroom of which you are absolutely sure, precision is 100 percent and the basket is nearly empty.</p>
<p>For RAG, recall is usually more important. If a page is missing, the language model cannot use it, and the answer is wrong or incomplete. If there is one page too many, the model usually ignores it. But &ldquo;usually&rdquo; is not &ldquo;always&rdquo;. With many wrong pages the model gets confused, and so precision should not be forgotten completely.</p>
<h3>The place counts</h3>
<p>Precision and recall treat place 1 and place 5 equally. The reciprocal rank only looks at the first useful result. In first place it gives 1, in second 1/2, in third 1/3, and if there is none it gives 0. The average over all questions is called MRR. It fits when one good page is enough, for example with &ldquo;What is the telephone number of the branch in Pune?&rdquo;.</p>
<h3>nDCG, step by step</h3>
<p>nDCG has the most complicated name and is the one that you will find most often in tables. Kalervo J&auml;rvelin and Jaana Kek&auml;l&auml;inen introduced it in 2002. It can do two things that the others cannot: it knows degrees, and it takes every place into account. Let us calculate it for the marks 0, 2, 1, 0, 2.</p>
<p>First each mark becomes a gain: 2<sup>rel</sup> − 1. A 0 gives 0, a 1 gives 1, and a 2 gives 3. So a page that helps fully counts three times as much as one that helps partly.</p>
<p>Then the gain is reduced according to its place. We divide by log<sub>2</sub>(place + 1). In place 1 this is 1, in place 2 it is 1.585, in place 3 it is 2, and in place 5 it is 2.585. The farther down, the less it counts, since fewer people get that far.</p>
<p>Place 2: 3 ÷ 1.585 = 1.893. Place 3: 1 ÷ 2 = 0.5. Place 5: 3 ÷ 2.585 = 1.161. Together this is 3.553, the DCG.</p>
<p>Is 3.553 much? That can only be said if you know what would have been possible. The best order of the same marks is 2, 2, 1, 0, 0. It gives 3 + 1.893 + 0.5 = 5.393. We divide: 3.553 ÷ 5.393 = 0.659. This is the nDCG. The n stands for normalised, so the value always lies between 0 and 1.</p>
{run('metrics')}
<p>The program confirms all four numbers from the animation. If you change the list <code>rels</code>, you can check your own calculations.</p>
{ts('ndcg.ts', NDCG_TS, {2: 'Gain 2^rel - 1 makes fully relevant pages count much more than partly relevant ones.', 7: 'The ideal order sorts all judged results, best first.', 8: 'If nothing is relevant the score is 0, not a division by zero.'})}
<p>The TypeScript program shows three lists. The first is ours, with 0.659. The second has the best order and gets exactly 1. In the third the useful pages are at the bottom, and it gets 0.438. It contains only two useful results, but they were still found, and nDCG never becomes 0 for that.</p>
{table(['Metric', 'Question it answers', 'Grades?', 'Good for'], [
    ['Precision@k', 'How much of the top k is relevant?', 'No', 'Prompt space, noise'],
    ['Recall@k', 'How many relevant pages did we find?', 'No', 'RAG, where a miss is fatal'],
    ['Hit rate@k', 'Was at least one relevant page in the top k?', 'No', 'Questions with one answer page'],
    ['MRR', 'How high is the first relevant page?', 'No', 'Single answer lookups'],
    ['nDCG@k', 'Are the best pages near the top?', 'Yes', 'Graded judgments, benchmarks']])}
{note('BEIR and the MTEB retrieval leaderboard both report nDCG@10. When you read a model card that quotes one retrieval number, it is usually that one.', 'exam')}
<p>One detail that often causes confusion: what is the number after the @ sign. It says how far down you look. nDCG@10 looks at the first ten. If you put five pieces into your prompt, then measure @5. A recall@100 is beautiful but does not help you if only five get through.</p>
''', kw=['precision@k', 'recall@k', 'hit rate', 'MRR', 'mean reciprocal rank', 'nDCG', 'DCG', 'graded relevance'])

K.lesson('golden', 'Building a golden set', f'''
<h3>Where good questions come from</h3>
<p>The list of questions with their answers is called a golden set. It is the most valuable file in your whole project, more valuable than the program. The program can be written again in a week.</p>
<p>The worst source for questions is you yourself, sitting in front of the documents. You read &ldquo;Refunds are credited within 7 working days&rdquo; and write the question &ldquo;Within how many working days are refunds credited?&rdquo;. This question has nearly every word in common with the text. Any word search finds it. Real people write &ldquo;wheres my money&rdquo;.</p>
<p>So take questions from logs, from e-mails to the support team, from what people type into the search field. Leave the typing errors in. Take questions with only one word and questions with three sentences. Also add some that have no answer in your documents at all. Then you can check whether your system admits it.</p>
<p>Between 50 and 100 questions are enough to begin with. With 50, one single question makes a difference of 2 percent. If two methods are 1 percent apart, you cannot say anything. With 500 you see finer differences.</p>
<h3>Who decides what is right</h3>
<p>For each question you mark the pages with 0, 1 or 2. But you cannot look through 10,000 pages for every question. The trick is called pooling. You let all methods that you want to compare answer the question, throw their first ten results into one pot and judge only these. What none of them has found is taken as not relevant. That is not quite fair, but it is the same for all of them.</p>
<p>If you later test a new method, it may find pages that nobody has judged yet. They count as wrong, although they may be good. So look at the unjudged ones among its results and judge them too, before you say that the new method is worse.</p>
<p>It is also worth letting two people judge 20 questions independently of each other. If they agree in only 60 percent of the cases, the task was not clear enough. Then write down with examples what a 1 is and what a 2 is.</p>
{steps('Make a golden set', [
    '<b>Collect.</b> Take 50 to 100 real questions from logs or tickets, including follow ups and typos.',
    '<b>Pool.</b> Run every retriever you want to compare and merge their top 10 results per question.',
    '<b>Judge.</b> Mark each pooled page 0, 1 or 2. Two people on a sample show how much judges agree.',
    '<b>Freeze.</b> Save it with a version number. Never tune on the same questions you report.',
    '<b>Grow.</b> Add every question that a user reported as a bad answer.'])}
<h3>Compare two methods</h3>
{run('compare')}
<p>There are four questions with one right page each. The word search has the right page among the first three in 3 of 4 cases, so the hit rate is 0.75. In one case it was only in second place, so the MRR is (1 + 0 + 1 + 0.5) ÷ 4 = 0.625. The hybrid search has every one in first place and gets 1.0 twice.</p>
<p>More interesting than the two averages is the one question where the word search failed: &ldquo;money back card&rdquo;. The page says refund. With this look at the single cases you learn why one method is better. The average only tells you that it is.</p>
{note('Split the golden set. Tune chunk size, k and weights on one half, then report the numbers on the other half. Otherwise you fit the test.', 'warn')}
<p>This warning is easily underestimated. If you try out twenty settings and take the best for exactly these questions, then part of its lead is pure luck. The setting fits these questions, not all questions. So divide the list in half. You turn the dials on one half, and with the other you measure once at the end.</p>
<h3>May a language model judge</h3>
<p>A language model can judge a thousand pages overnight, for which people would need two weeks. For this you give it the question, the page and the description of what 0, 1 and 2 mean. That works better than you would think, but not without control. Take a hundred of its judgements at random and check them by hand. If it agrees with people about as often as people agree with each other, then you can use it. Do not use the same model that wrote the answers. It tends to like itself.</p>
<h3>How sure can you be of a number</h3>
<p>You toss a coin ten times and get heads seven times. Is the coin bent? Probably not. With ten tosses this happens quite often. If you had 700 heads in 1,000 tosses, the matter would be clear.</p>
<p>Your golden set is such a series of tosses. If your search finds the right page for 40 of 50 questions, the hit rate is 80 percent. But these fifty questions are only a sample of everything that people could ask. With fifty other questions you might have got 76 or 86.</p>
<p>There is a simple formula for how much such a share varies. For a share p and n questions, the uncertainty is about 1.96 × &radic;(p × (1 − p) ÷ n). Let us put in our values: 0.8 × 0.2 = 0.16, divided by 50 that is 0.0032, the square root of it is 0.057, and times 1.96 we get 0.11. So the true value probably lies somewhere between 69 and 91 percent. That is a wide range. With 200 questions it is ±5.5 percentage points, and with 500 it is ±3.5.</p>
<p>This looks discouraging, but there is good news. When you compare two methods, you use the same questions for both. Most questions are answered equally by both, and these tell you nothing about the difference. You only look at those in which they differ. Suppose the new method solves 8 questions that the old one did not, and loses 1. If both were equally good, each of these nine questions would be like a coin toss. Getting 8 or more out of 9 on one side has a probability of about 4 percent, counting both directions. So the improvement is probably real.</p>
<p>If, on the other hand, it is 6 to 4, the probability is 75 percent that something like this arises purely by chance. Then you know nothing, although the average has risen by 4 points with 50 questions. This method is called the sign test, and you can do it with a pencil.</p>
<p>The practical rule is therefore: do not only write down &ldquo;from 80 to 84 percent&rdquo;. Write down &ldquo;6 questions better, 4 worse&rdquo;. The second sentence shows at once that there is nothing to celebrate yet.</p>
''', kw=['golden set', 'test set', 'pooling', 'relevance labels', 'LLM judge', 'Ragas', 'context recall', 'context precision'])

K.lesson('sql', 'Metrics in SQL and in a library', f'''
<h3>The marks are already in the database</h3>
<p>If you keep results and judgements in two tables, then one query is enough.</p>
{pg('Precision, recall and reciprocal rank per question', METRICS_SQL, {3: 'Each result row, with its judged relevance if there is one.', 4: 'LEFT JOIN: an unjudged result gets rel NULL, which count() skips.', 9: 'Divide by the number of relevant pages that exist for that question.', 10: 'FILTER keeps only relevant rows, so min(rank) is the first hit.'}, setup_sql=EVAL_TABLES)}
<p>The most important word is LEFT JOIN. It keeps every result, even if there is no judgement for it. In such rows <code>rel</code> is empty, and <code>count(rel)</code> does not count empty values. With an ordinary JOIN the wrong results would disappear, and precision would look much better than it is.</p>
<p>Read the output. For question 1, two of the first three results are relevant, and both that exist were found. The first one is in place 2, so 0.5. For question 2 there is only one relevant page, and it is in first place. Precision is only 0.333 there, and it could not be any better, because there is no second one. This shows why precision is unfair for questions with only one right page. For question 3 everything is 0. The two relevant pages exist, d1 and d9, but they were not found.</p>
<p>This third line is the one with which you should begin to work.</p>
{pglab('Hit rate per question', 'Using <code>results</code> and <code>judgments</code>, return <b>qid</b> and <b>hit</b>, which is 1 if at least one result ranked 3 or better has a judgment, else 0. Order by qid.',
       "SELECT qid, 0 AS hit\nFROM results\nGROUP BY qid\nORDER BY qid;",
       "SELECT r.qid, CASE WHEN count(j.rel) > 0 THEN 1 ELSE 0 END AS hit\nFROM results r\nLEFT JOIN judgments j ON j.qid = r.qid AND j.doc = r.doc\nWHERE r.rank <= 3\nGROUP BY r.qid\nORDER BY r.qid;",
       setup_sql=EVAL_TABLES, hint='LEFT JOIN judgments on qid and doc, keep rank 3 or better, and count the joined rel values.')}
<p>For the exercise you only need the hit rate: 1 if there is at least one hit among the first three, otherwise 0.</p>
<h3>Leave the calculating to a library</h3>
<p>The formulas are short, but there are many small traps. How do you count two pages with the same number of points? What happens to questions without any relevant page? Which logarithm is used? If two teams answer these questions differently, their numbers cannot be compared.</p>
{show('evaluate_with_ranx.py', RANX_PY, {4: 'Qrels: the judged pages and grades for each question.', 5: 'Run: what your retriever returned, with scores.', 9: 'Metric names follow the usual name@k form.'}, 'python')}
<p>The library ranx takes this off your hands. It receives the judgements, called qrels, and the results, called run. These names come from TREC, a series of competitions for search engines that has been running since 1992. Many tools use the same format, so you can exchange your data easily.</p>
''', kw=['SQL evaluation', 'LEFT JOIN', 'FILTER', 'ranx', 'pytrec_eval', 'qrels', 'TREC run format'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From a feeling to a habit</h3>
<p>The first step is the largest: having a list at all. With 30 questions and a hit rate you are already ahead of most projects.</p>
<p>After that it becomes a habit. The measurement runs automatically with every change, just like the tests of a program. Nobody has to think of it. If the recall falls by more than 2 percent, the change is not taken over before somebody has looked at it.</p>
<p>Experts ask one more question: could the difference be chance? If method A is better for 26 of 50 questions and B for 24, this says nothing. There are statistical tests for this, which compare the results question by question. You do not have to know the formulas. ranx calculates them for you. But you must know that you should ask.</p>
{ladder(
    '<p>An answer key and a score for each search.</p>',
    '<p>Precision, recall, hit rate, MRR and nDCG at k.</p>',
    '<p>Pooled golden sets, held out halves, metrics on every change.</p>',
    '<p>Judge agreement, LLM labelling checked by people, significance tests across questions.</p>')}
<p>A wrong belief to finish with: if the retrieval metrics are good, the answers are good. They are only the condition for it. The right page can be in first place, and the language model may still misread it. This is why there is a second kind of measurement, which examines the answer itself. You will find it in the chapter on evaluation.</p>
{grow('Explain the four scores in plain words.', 'Build a 50 question golden set and compare two retrievers.', 'Run retrieval evaluation in CI for a product.')}
<h3>Judge for once yourself</h3>
<p>The lab is a bit of a chore, and it is worth it. After judging 150 results by hand you will know your own search better than any chart could show you. Pay attention to the cases where you hesitate. They show what your users mean differently from you.</p>
{lab('Measure your own search', 'Take 30 questions from the lab in the RAG lab chapter. Judge the top 5 results of keyword search and of hybrid search. Report hit rate@5, MRR and nDCG@5 for both.')}
{see('genai', 'ga-rageval', 'Generative AI: evaluating RAG', 'Answer quality metrics such as faithfulness, which sit on top of retrieval metrics.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Anyone who changes a search without measuring is guessing. A golden set consists of real questions and judged pages. Precision asks how much of what was found is good, and recall asks how much of the good was found. MRR looks at the first hit, and nDCG at degrees and places. For RAG, recall at the number of pieces in the prompt is the most important. Tune on one half of the questions, and report on the other.</p>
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
