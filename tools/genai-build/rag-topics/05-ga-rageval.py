# RAG 2.2: evaluating RAG. Checked against Manning, Raghavan and Schuetze, Introduction to Information Retrieval
# (precision, recall, mean reciprocal rank), Jarvelin and Kekalainen 2002 (cumulated gain, nDCG with log2 discount),
# Es et al. 2023 (RAGAS: faithfulness, answer relevancy, context precision and context recall), the TruLens
# documentation (the RAG triad: context relevance, groundedness, answer relevance), Zheng et al. 2023 (Judging
# LLM-as-a-judge with MT-Bench and Chatbot Arena: position, verbosity and self enhancement biases) and the Claude API
# structured output documentation for the judge example.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-rageval')
K = Kit()

K.code('ret', r'''
# Retrieval metrics over a small test set: precision@k, recall@k, hit rate and MRR
tests = [   # (retrieved ids best first, truly relevant ids)
    (["c7", "c2", "c9"], {"c2", "c4"}),
    (["c1", "c5", "c3"], {"c1"}),
    (["c8", "c6", "c0"], {"c4"}),
]
k = 3
P, R, H, RR = [], [], [], []
for got, rel in tests:
    top = got[:k]
    hits = [d for d in top if d in rel]
    P.append(len(hits) / k)
    R.append(len(hits) / len(rel))
    H.append(1 if hits else 0)
    first = next((i for i, d in enumerate(top, 1) if d in rel), None)
    RR.append(1 / first if first else 0)
avg = lambda xs: round(sum(xs) / len(xs), 3)
print("precision@3", avg(P), " recall@3", avg(R), " hit rate", avg(H), " MRR", avg(RR))
''')

K.code('ndcg', r'''
# nDCG: graded relevance (2 = perfect, 1 = partly useful, 0 = useless), discounted by position
import math
def dcg(gains):
    return sum(g / math.log2(i + 1) for i, g in enumerate(gains, start=1))

ranked = [1, 2, 0, 1]                    # relevance of results in the order we returned them
ideal = sorted(ranked, reverse=True)     # best possible order: [2, 1, 1, 0]
print("DCG ", round(dcg(ranked), 3))
print("IDCG", round(dcg(ideal), 3))
print("nDCG", round(dcg(ranked) / dcg(ideal), 3))
''')

K.code('ground', r'''
# A rough groundedness check: is each answer sentence backed by words in the sources?
# (Real systems use an LLM judge or an entailment model. This only shows the idea.)
import re
sources = "Students can borrow up to 3 books for 14 days. A late book costs 2 rupees per day."
answer = "You can borrow 3 books for 14 days. Late books cost 2 rupees a day. Fines are waived in May."
src = set(re.findall(r"[a-z0-9]+", sources.lower()))
for sent in re.split(r"(?<=\.)\s+", answer):
    words = [w for w in re.findall(r"[a-z0-9]+", sent.lower()) if len(w) > 2]
    share = sum(w in src for w in words) / len(words)
    print(f"{share:4.0%} supported  {sent}")
''')

JUDGE = '''import anthropic
from pydantic import BaseModel

class Verdict(BaseModel):
    supported_claims: list[str]
    unsupported_claims: list[str]
    faithful: bool

client = anthropic.Anthropic()

def judge(sources, answer):
    reply = client.messages.parse(
        model="claude-sonnet-5-5",
        max_tokens=1000,
        system="You check whether an answer is fully supported by the sources. "
               "Split the answer into claims. A claim is supported only if the sources state it.",
        messages=[{"role": "user", "content":
                   f"<sources>{sources}</sources>\\n<answer>{answer}</answer>"}],
        output_format=Verdict,
    )
    return reply.parsed_output

v = judge("Students can borrow 3 books for 14 days.", "You can borrow 3 books. Fines are waived in May.")
print(v.faithful, v.unsupported_claims)'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why RAG needs measuring', f'''
{talk('A RAG demo that answers five questions well proves very little. Change the chunk size, the embedding model or the prompt, and some answers get better while others quietly break. Without numbers you are guessing. RAG has two halves to measure. Retrieval: did we find the right chunks? Generation: did the answer use them faithfully and actually answer the question? Measuring them separately tells you which half to fix. All of it starts with a test set: real questions, each with the chunks that should be found and a good reference answer.')}
{wwh('RAG evaluation measures retrieval (were the right chunks found) and generation (is the answer faithful, relevant and correct) on a fixed test set.',
     'Every change to chunking, embeddings, search or prompts can help some questions and hurt others. Numbers catch regressions and show which part to fix.',
     'Build a test set of real questions with relevant chunk ids and reference answers, compute retrieval metrics, judge answers for faithfulness and relevance, and track the scores for every change.')}
{scene('a teacher marking an open book test', '<p>A teacher checks two things: did the student open the right page, and did the student copy the facts correctly without inventing extra ones? A wrong page and a wrong copy need different help. RAG evaluation checks both.</p>')}
''', kw=['RAG evaluation', 'test set', 'retrieval metrics', 'generation metrics', 'regression'])

K.lesson('retrieval', 'Retrieval metrics: precision, recall, MRR and nDCG', f'''
{talk('For each test question you know which chunks are truly relevant. Precision at k is the share of the top k results that are relevant: how clean the results are. Recall at k is the share of all relevant chunks that appear in the top k: how complete they are. For RAG, recall usually matters most, because the model cannot use a chunk that was never retrieved. Hit rate asks whether at least one relevant chunk appears. Mean reciprocal rank rewards finding the first relevant chunk early. nDCG handles graded relevance, where some chunks are perfect and others only partly useful, and gives less credit lower down the list. Try the animation with your own lists.')}
{viz('garagmet')}
{fxs(fx('Precision and recall at k', 'P@k = relevant in top k / k &nbsp;&nbsp; R@k = relevant in top k / all relevant', 'Precision measures cleanliness, recall measures completeness.', key=True),
     fx('Mean reciprocal rank', 'MRR = average over questions of 1 / rank of the first relevant result', 'Counts 0 when nothing relevant was found.', key=True),
     fx('nDCG at k', 'DCG = sum of gain<sub>i</sub> / log<sub>2</sub>(i + 1), nDCG = DCG / ideal DCG', 'Between 0 and 1. 1 means the best possible order.'))}
{run('ret')}
{run('ndcg')}
''', kw=['precision at k', 'recall at k', 'hit rate', 'MRR', 'mean reciprocal rank', 'nDCG', 'graded relevance'])

K.lesson('generation', 'Generation metrics: faithfulness and relevance', f'''
{talk('A perfect set of chunks can still produce a bad answer. Three questions cover most problems. Is the answer faithful, also called grounded: is every claim supported by the retrieved chunks? Is the answer relevant: does it actually address the question rather than wander off? And is it correct compared with a reference answer? The RAGAS framework from Es and colleagues in 2023 popularised metrics such as faithfulness, answer relevancy, context precision and context recall. TruLens calls the three checks of context relevance, groundedness and answer relevance the RAG triad. The program shows a crude word overlap check, which catches the made up claim about May but would be fooled by clever paraphrase. That is why real systems use a model as the judge.')}
{run('ground')}
{table(['Metric', 'Question it answers', 'Needs'], [
    ['Context precision', 'Are the retrieved chunks relevant?', 'Question, chunks'],
    ['Context recall', 'Did we retrieve everything the reference answer needs?', 'Chunks, reference answer'],
    ['Faithfulness (groundedness)', 'Is every claim supported by the chunks?', 'Answer, chunks'],
    ['Answer relevance', 'Does the answer address the question?', 'Question, answer'],
    ['Correctness', 'Does it match the reference answer?', 'Answer, reference answer']])}
''', kw=['faithfulness', 'groundedness', 'answer relevance', 'context precision', 'context recall', 'RAGAS', 'TruLens', 'RAG triad', 'correctness'])

K.lesson('judge', 'LLM as a judge, carefully', f'''
{talk('Checking hundreds of answers by hand is slow, so teams ask a strong model to grade them. This is called LLM as a judge. It works well when the judge gets a clear rubric, the sources and the answer, and returns a structured verdict. But judges have known biases, studied by Zheng and colleagues in 2023: they may prefer the first of two answers shown, longer answers, and answers written in their own style. Reduce these by asking about one specific property at a time, swapping the order when comparing two answers, asking for the unsupported claims rather than a vague score, and checking a sample of the judge’s verdicts against human labels before you trust it.')}
{api('judge.py', JUDGE, {4: 'A structured verdict: lists of claims plus a yes or no.', 14: 'A narrow, clear rubric: support by the sources only.', 18: 'Sources and answer in separate tags.', 19: 'parse returns a validated Verdict object.'})}
{steps('Trusting a judge', [
    'Write a rubric for one property, such as faithfulness.',
    'Label 50 to 100 answers by hand.',
    'Run the judge on the same answers and measure agreement.',
    'Fix the rubric where the judge disagrees with people.',
    'Recheck agreement now and then, and whenever the judge model changes.'])}
{see('genai', 'ga-eval', 'Evaluation in the Production section', 'Evaluation for all LLM apps: test sets, judges, A and B tests and monitoring.')}
''', kw=['LLM as a judge', 'rubric', 'position bias', 'verbosity bias', 'self enhancement bias', 'agreement', 'human labels'])

K.lesson('testset', 'Building the test set', f'''
{talk('The test set is the most valuable part of RAG evaluation. Start with real questions: from search logs, support tickets or people who will use the system. Mix easy and hard ones, questions with no answer in the documents, and follow up questions. For each, record the chunk ids that answer it and a short reference answer. When real questions are scarce, a model can write candidate questions from your chunks, but read and fix them, because generated questions tend to copy the chunk’s wording and are easier than real ones. Keep the set fixed while comparing changes, and add new failures you see in production.')}
{steps('A first RAG test set in a day', [
    'Collect 50 to 200 real or realistic questions.',
    'For each, find the chunk ids that answer it, or mark it as unanswerable.',
    'Write a short reference answer.',
    'Run retrieval and generation, and save every result with the settings used.',
    'Compare scores across versions and read the worst failures by hand.'])}
{lab('Score your handbook bot', 'Use the handbook bot from RAG 1.2. Write 20 questions, including 4 that the handbook cannot answer. Label the relevant chunk ids. Compute recall@3 and MRR with the ret program. Then judge faithfulness of each answer by hand. Change one setting, such as chunk size, and run everything again to see which numbers move.')}
''', kw=['test set', 'golden set', 'reference answer', 'unanswerable questions', 'synthetic questions', 'labelling'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner checks a few answers by eye. A student builds a labelled test set and computes recall, MRR and faithfulness. A professional runs evaluations automatically on every change, uses calibrated judges and tracks scores over time. An expert designs evaluation for agentic and multi step RAG, links offline scores to user outcomes, and measures cost and latency together with quality.')}
{ladder(
    '<p>Check whether the right page was found and whether the answer copied it correctly.</p>',
    '<p>Precision@k, recall@k, MRR, nDCG, faithfulness and relevance on a labelled test set.</p>',
    '<p>Automatic evaluation runs on every change, judges checked against human labels, dashboards of scores per version.</p>',
    '<p>Evaluation of multi step and agentic retrieval, online signals such as thumbs and escalations, and quality against cost and latency.</p>')}
{grow('Check answers and sources.', 'Measure retrieval and generation separately.', 'Run continuous, calibrated RAG evaluation.')}
''', kw=['beginner', 'expert', 'continuous evaluation', 'online metrics'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two halves</b>: retrieval (right chunks?) and generation (faithful, relevant, correct?). Measure both.',
    '<b>Retrieval</b>: precision@k, recall@k (matters most), hit rate, MRR, nDCG.',
    '<b>Generation</b>: faithfulness or groundedness, answer relevance, correctness. RAGAS and the TruLens RAG triad.',
    '<b>LLM judge</b>: narrow rubric, structured verdict, watch position, length and self bias, check against people.',
    '<b>Test set</b>: real questions, relevant ids, reference answers, unanswerable cases. Keep it fixed and growing.'],
    'RAG 2.3: advanced RAG patterns: corrective, agentic and graph RAG.')}
{files('Two tasks: compute MRR over a test set and nDCG for one ranking.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does recall@k measure?', ['How fast search is', 'The share of all relevant chunks found in the top k', 'Answer length', 'Cost'], 1, 'Completeness.', 'Relevant found over all relevant.')
K.quiz('e', 'Faithfulness checks that', ['The answer is long', 'Every claim is supported by the retrieved sources', 'The question is polite', 'Search is fast'], 1, 'Grounded.', 'No invented claims.')
K.quiz('e', 'What is a test set in RAG evaluation?', ['Random text', 'Questions with relevant chunk ids and reference answers', 'The vector index', 'The model weights'], 1, 'Labelled questions.', 'It makes changes comparable.')
K.quiz('m', 'First relevant result at rank 4. Reciprocal rank?', ['4', '0.25', '0.5', '1'], 1, '1 / rank.', '1/4 = 0.25.')
K.quiz('m', 'For RAG, which retrieval metric usually matters most?', ['Precision', 'Recall', 'Speed only', 'Index size'], 1, 'Cannot use what is missing.', 'The model needs the relevant chunk in the prompt.')
K.quiz('m', 'nDCG is useful when', ['Relevance is graded, not just yes or no', 'There are no labels', 'Only one result exists', 'Text is short'], 0, 'Graded gains.', 'It discounts gains lower in the list.')
K.quiz('m', 'The TruLens RAG triad is', ['Speed, cost, memory', 'Context relevance, groundedness, answer relevance', 'Recall, F1, BLEU', 'Train, test, validate'], 1, 'Three checks.', 'One for retrieval, two for the answer.')
K.quiz('h', 'A known bias of LLM judges is', ['Preferring shorter answers always', 'Preferring the first answer shown or longer answers', 'Refusing to judge', 'Always scoring 0'], 1, 'Position and verbosity.', 'Zheng et al. 2023.')
K.quiz('h', 'How do you check that a judge can be trusted?', ['Ask the judge', 'Compare its verdicts with human labels on a sample', 'Use a bigger judge only', 'Never check'], 1, 'Agreement.', 'Measure agreement with people.')
K.quiz('h', 'Why include unanswerable questions in the test set?', ['To fill space', 'To check the system says it does not know instead of inventing', 'To lower scores', 'They are easier'], 1, 'Honesty test.', 'Refusing correctly is a feature.')
K.quiz('x', 'Interview: faithfulness is high but users complain answers are useless. Likely cause?', ['The judge is broken for sure', 'Retrieval returns relevant looking but unhelpful chunks, or answers do not address the question: check recall and answer relevance', 'Temperature', 'Too many GPUs'], 1, 'Faithful is not enough.', 'An answer can be grounded in the wrong chunks or miss the point.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Top 5 results contain 2 relevant chunks. Precision@5?', '0.4', 'Relevant over k.', ['2 relevant.', 'k = 5.', eq('2 / 5 = 0.4')], check=0.4)
K.calc('e', 'There are 3 relevant chunks and 2 are in the top 5. Recall@5? Give 3 decimals.', '0.667', 'Found over all relevant.', ['Found 2.', 'Relevant 3.', eq('2 / 3 = 0.667')], check=0.667)
K.calc('m', 'Three questions: first relevant at rank 1, at rank 3, and not found. MRR? Give 3 decimals.', '0.444', 'Average the reciprocal ranks.', ['1, 1/3 and 0.', 'Sum 1.333.', eq('1.333 / 3 = 0.444')], check=0.444)
K.calc('m', 'A judge finds 7 of 8 claims supported. Faithfulness in percent?', '87.5', 'Supported over total.', ['7 / 8.', '= 0.875.', eq('87.5%')], check=87.5)
K.calc('h', 'Gains in returned order [2, 0, 1]. DCG = 2/log2(2) + 0/log2(3) + 1/log2(4). Give 2 decimals.', '2.5', 'log2(2) = 1, log2(4) = 2.', ['2 / 1 = 2.', '0 + 1 / 2 = 0.5.', eq('DCG = 2.5')], check=2.5)
K.calc('h', 'Same gains, ideal order [2, 1, 0] has DCG = 2 + 1/log2(3) = 2.631. nDCG? Give 3 decimals.', '0.95', 'DCG over ideal.', ['DCG 2.5.', 'Ideal 2.631.', eq('2.5 / 2.631 = 0.950')], check=0.95)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('mrr', 'e', 'Mean reciprocal rank',
         '<p>Write <code>mrr(results)</code>. results is a list of pairs [retrieved, relevant], where retrieved is a list of ids best first and relevant a list of ids. For each pair take 1 / rank of the first retrieved id that is relevant (0 if none). Return the average rounded to 3 decimals, or 0.0 for an empty list.</p>',
         '''
def mrr(results):
    # your code here
    pass
''', [('mrr([[["a", "b"], ["b"]], [["c"], ["c"]]])', 0.75), ('mrr([[["x", "y", "z"], ["q"]]])', 0.0), ('mrr([])', 0.0), ('mrr([[["a", "b", "c"], ["c", "b"]]])', 0.5)],
         '''
def mrr(results):
    if not results:
        return 0.0
    total = 0.0
    for retrieved, relevant in results:
        rel = set(relevant)
        for rank, d in enumerate(retrieved, start=1):
            if d in rel:
                total += 1 / rank
                break
    return round(total / len(results), 3)
''', 'Loop with enumerate from 1 and break at the first hit.', '<p>MRR is a standard retrieval metric in search and RAG.</p>')
K.assign('ndcg', 'm', 'nDCG for one ranking',
         '<p>Write <code>ndcg(gains)</code>. gains lists the relevance of each returned result in order (numbers 0 or more). DCG = sum of gain / log2(position + 1) with positions from 1. Return DCG divided by the DCG of the gains sorted high to low, rounded to 3 decimals. Return 0.0 if the ideal DCG is 0.</p>',
         '''
import math

def ndcg(gains):
    # your code here
    pass
''', [('ndcg([2, 0, 1])', 0.95), ('ndcg([3, 2, 1])', 1.0), ('ndcg([0, 0])', 0.0), ('ndcg([0, 1])', 0.631)],
         '''
import math

def ndcg(gains):
    dcg = lambda g: sum(x / math.log2(i + 1) for i, x in enumerate(g, start=1))
    ideal = dcg(sorted(gains, reverse=True))
    return round(dcg(gains) / ideal, 3) if ideal else 0.0
''', 'Write a small dcg helper and call it twice.', '<p>nDCG is the usual metric when relevance has grades.</p>')

K.must('Two halves', 'Retrieval: right chunks found? Generation: faithful, relevant, correct? Measure separately to know what to fix.')
K.must('Retrieval metrics', 'P@k = hits/k, R@k = hits/relevant (most important for RAG), hit rate, MRR = mean 1/first rank, nDCG for graded relevance.')
K.must('Generation metrics', 'Faithfulness or groundedness, answer relevance, correctness, context precision and recall (RAGAS, Es 2023). TruLens RAG triad.')
K.must('LLM judge', 'One property per rubric, structured verdict, list unsupported claims. Biases: position, length, self (Zheng 2023). Check against human labels.')
K.must('Test set', '50 to 200 real questions, relevant ids, reference answers, unanswerable ones. Fixed for comparisons, grown from production failures.')

T = K.topic(
    slug='ga-rageval', topic='ga-rageval', step=(2, 'Better retrieval and answers', 'ga-r2', 'Hybrid search and reranking, measuring RAG, and advanced patterns such as corrective, agentic and graph RAG.', 'Retrieval augmented generation'),
    title='Evaluating RAG: retrieval and answer quality', short='Evaluating RAG', badge='2.2', minutes=50,
    lead='Why a demo is not proof, precision, recall, MRR and nDCG with an animation you can feed, faithfulness and relevance of answers, LLM as a judge and its biases, and building the test set that makes it all work.',
    desc='RAG evaluation, precision at k, recall at k, hit rate, MRR, nDCG, faithfulness, groundedness, answer relevance, context precision, context recall, RAGAS, TruLens, RAG triad, LLM as a judge, judge bias, test set, golden set, reference answers',
    summary='Retrieval metrics, faithfulness and relevance of answers, LLM judges and RAG test sets.',
    keywords=['RAG evaluation', 'MRR', 'nDCG', 'faithfulness', 'LLM as a judge'],
    recap='<p>Measure whether the right chunks were found and whether the answer used them faithfully, on a fixed set of real questions, for every change.</p>',
    added='2026-12-02')
