# Hybrid search and ranking 2.1: re-ranking. Checked against Nogueira and Cho 2019 (Passage Re-ranking with BERT, MS
# MARCO), Reimers and Gurevych 2019 (Sentence-BERT, bi-encoders), Khattab and Zaharia 2020 (ColBERT late interaction,
# SIGIR), Sun et al. 2023 (RankGPT, LLMs as re-rankers), the sentence-transformers 6.3 source (CrossEncoder.predict and
# CrossEncoder.rank returning corpus_id and score, the example model cross-encoder/ms-marco-MiniLM-L6-v2), the BAAI
# bge-reranker-v2-m3 model card, and the Cohere and Pinecone docs on hosted rerank models.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-rerank')
K = Kit()

K.code('twostage', r'''
# Two stage retrieval: cheap scores for everything, an expensive scorer for the top N only
import time

pages = {i: f"page {i}" for i in range(10_000)}
fast_score = {i: ((i * 7919) % 1000) / 1000 for i in pages}        # stands in for stored vector similarity
careful = lambda i: ((i * 104729) % 997) / 997                       # stands in for a cross-encoder

COST_FAST, COST_CAREFUL = 0.000002, 0.004                            # seconds per page, rough illustration
for n in [10, 50, 200]:
    shortlist = sorted(pages, key=fast_score.get, reverse=True)[:n]
    top = sorted(shortlist, key=careful, reverse=True)[:3]
    cost = len(pages) * COST_FAST + n * COST_CAREFUL
    print(f"N={n:3d}: re-ranked top 3 {top}, estimated time {cost * 1000:6.1f} ms")
print(f"re-ranking all 10,000 would take about {len(pages) * COST_CAREFUL:.0f} s")
''', long=True)

K.code('mrr', r'''
# Measure what re-ranking buys: mean reciprocal rank of the right page before and after
before = [3, 1, 5, 2, 8, 1, 4]        # position of the right page after the first pass, per question
after = [1, 1, 2, 1, 3, 1, 1]         # after re-ranking the top 10

mrr = lambda ranks: sum(1 / r for r in ranks) / len(ranks)
print("MRR first pass:", round(mrr(before), 3))
print("MRR re-ranked: ", round(mrr(after), 3))
print("right page at 1:", sum(r == 1 for r in before), "->", sum(r == 1 for r in after), "of", len(before))
''')

RR_TS = '''// Plug any scorer in as a re-ranker: take the shortlist, score each (question, page) pair, sort
type Doc = { id: string; text: string };
type Scorer = (q: string, d: string) => number;

function rerank(q: string, shortlist: Doc[], score: Scorer, k: number): { id: string; score: number }[] {
  return shortlist.map((d) => ({ id: d.id, score: score(q, d.text) })).sort((a, b) => b.score - a.score).slice(0, k);
}

// A toy scorer that, like a cross-encoder, sees both texts together and notices "not" and "cannot"
const toy: Scorer = (q, d) => {
  const qw = new Set(q.toLowerCase().split(/\\W+/));
  const shared = d.toLowerCase().split(/\\W+/).filter((w) => qw.has(w)).length;
  return shared + (/\\b(not|cannot)\\b/i.test(d) && /\\bopened\\b/i.test(q) ? 2 : 0);
};

const docs: Doc[] = [
  { id: "a", text: "Unopened items can be returned within 30 days." },
  { id: "b", text: "Opened headphones cannot be returned for hygiene reasons." },
  { id: "c", text: "Headphones: features and colours." },
];
console.log(rerank("Can I return opened headphones?", docs, toy, 2));'''

CE_PY = '''# uv add sentence-transformers      (downloads the model the first time, runs on CPU or GPU)
from sentence_transformers import CrossEncoder

model = CrossEncoder("BAAI/bge-reranker-v2-m3")          # or "cross-encoder/ms-marco-MiniLM-L6-v2", smaller and English only

question = "Can I return opened headphones?"
shortlist = [row["body"] for row in first_pass(question, n=50)]   # from your hybrid search

for hit in model.rank(question, shortlist, top_k=5, return_documents=True):
    print(round(hit["score"], 3), hit["text"])            # hits come back sorted, with corpus_id, score and text'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'A second, more careful look', f'''
{talk('Vector search compares a question vector with page vectors that were made separately, long before the question existed. That is fast, but the page vector never saw the question, so subtle things slip through. A page that says opened headphones cannot be returned looks very similar to one that says unopened items can be returned. A re-ranker reads the question and the page together, word against word, like a person reading carefully, and gives a much better relevance score. It is too slow to run on every page, so we use it only on the shortlist from the first pass.')}
{wwh('Re-ranking re-scores the top N results of a fast first pass with a slower, more accurate model, usually a cross-encoder, and keeps the best k.',
     'It is one of the most reliable ways to improve RAG answers, because the model sees the best few pages in the best order.',
     'Retrieve 20 to 100 candidates with hybrid search, score each (question, page) pair with the re-ranker, sort, keep 3 to 10 for the prompt.')}
{viz('rgrerank')}
''', kw=['re-ranking', 'reranker', 'second stage', 'shortlist', 'relevance'])

K.lesson('bicross', 'Bi-encoders and cross-encoders', f'''
{talk('An embedding model is a bi-encoder: it encodes the question and each page on their own, which is why page vectors can be computed once and stored. Sentence-BERT, from Reimers and Gurevych in 2019, made this practical. A cross-encoder joins the question and the page into one input and lets every word of one attend to every word of the other, then outputs a single relevance score. Nogueira and Cho showed in 2019 that a BERT cross-encoder re-ranking search results lifted quality a lot on the MS MARCO benchmark. ColBERT, from Khattab and Zaharia in 2020, sits in between: it stores one vector per word and matches word vectors at question time, which is called late interaction.')}
{versus('Three ways to score', ['', 'Bi-encoder', 'Late interaction (ColBERT)', 'Cross-encoder'], [
    ['Sees question and page', 'Separately', 'Separately, matched word by word later', 'Together'],
    ['Pre computed', 'One vector per page', 'One vector per word piece', 'Nothing'],
    ['Speed', 'Fastest, works with indexes', 'Medium, more storage', 'Slowest, per pair'],
    ['Accuracy', 'Good', 'Better', 'Best'],
    ['Use for', 'First pass over millions', 'First pass or re-rank', 'Re-rank the top N']],
    'Fast and broad first, slow and precise last.')}
{run('twostage')}
''', kw=['bi-encoder', 'cross-encoder', 'ColBERT', 'late interaction', 'Sentence-BERT', 'MS MARCO'])

K.lesson('use', 'Using a re-ranker', f'''
{talk('Open re-rankers run on your own machine with the sentence-transformers library. BAAI’s bge-reranker-v2-m3 handles many languages, and the ms-marco MiniLM cross-encoders are small and quick for English. The rank method takes a question and a list of texts and returns them sorted with a score. Hosted options include rerank models from Cohere, Voyage and Pinecone, called over an API. Large language models can also re-rank by being asked to order a list, as RankGPT showed in 2023, but they cost more per question.')}
{show('rerank.py', CE_PY, {2: 'CrossEncoder lives in the main sentence_transformers package.', 4: 'A multilingual re-ranker from BAAI.', 7: 'The shortlist comes from your hybrid search, about 50 pages.', 9: 'rank sorts for you and returns corpus_id, score and text.'}, 'python')}
{ts('rerank.ts', RR_TS, {5: 'Score every pair, sort, keep k.', 9: 'A toy scorer that reads both texts. Real ones are neural models.', 19: 'The page that says cannot rises to the top.'})}
{note('Re-ranker scores are only comparable within one question. Do not use a fixed score threshold across questions without checking it on labelled data.', 'warn')}
''', kw=['sentence-transformers', 'CrossEncoder', 'bge-reranker-v2-m3', 'ms-marco-MiniLM', 'Cohere rerank', 'RankGPT'])

K.lesson('tune', 'How big should N be', f'''
{talk('Two numbers matter. N is how many candidates reach the re-ranker. Too small, and the right page is cut before it gets a fair look, as the animation shows. Too large, and the re-ranker takes too long, because its cost grows with every pair. k is how many re-ranked pages go into the prompt. Measure both on labelled questions: track whether the right page is inside the top N of the first pass, which is recall at N, and where it lands after re-ranking, which is mean reciprocal rank.')}
{fx('Two stage cost', 'time &asymp; first pass + N &times; time per pair', 'Re-ranker time grows with N and with page length.', key=True)}
{run('mrr')}
{steps('Tune a re-ranker', [
    'Label 50 to 200 questions with their right pages.',
    'Measure recall at N for the first pass with N from 10 to 200.',
    'Pick the smallest N with recall near its ceiling.',
    'Measure MRR and nDCG after re-ranking, and the added latency.',
    'Choose k for the prompt by answer quality, not only retrieval scores.'])}
''', kw=['shortlist size', 'N', 'k', 'recall at N', 'MRR', 'latency budget'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know a second, careful look improves the order. Intermediate learners use a cross-encoder on the top N. Professionals tune N and k with recall and MRR. Experts train or fine tune re-rankers on their own click and label data, and balance cost per question.')}
{ladder(
    '<p>Fast search first, careful reading of the best few second.</p>',
    '<p>Bi-encoders against cross-encoders, CrossEncoder.rank.</p>',
    '<p>N and k tuned with recall at N, MRR and latency budgets.</p>',
    '<p>Fine tuned or distilled re-rankers, LLM re-ranking where it pays, cost per question.</p>')}
{grow('Explain re-ranking.', 'Add a cross-encoder to a RAG app.', 'Tune and own the ranking stack.')}
{lab('Measure a re-ranker', 'On your lab, retrieve the top 50 with hybrid search for 30 labelled questions, re-rank with bge-reranker-v2-m3, and compare MRR and latency before and after. Repeat with N = 10, 20 and 100.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Re-ranking</b>: a careful model re-scores the top N of a fast first pass.',
    '<b>Bi-encoders</b> score separately and fast. <b>Cross-encoders</b> read both together, slower and better.',
    '<b>ColBERT</b> is late interaction, one vector per word piece.',
    '<b>Tools</b>: sentence-transformers CrossEncoder.rank, bge-reranker-v2-m3, hosted rerank APIs.',
    '<b>Tune</b> N with recall at N and k with answer quality.'],
    'Hybrid search and ranking 2.2: improving the question.')}
{files('Two tasks: re-rank a shortlist with a scorer, and mean reciprocal rank.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A re-ranker is used on', ['Every page', 'Only the top N of a first pass', 'Only the question', 'The embeddings'], 1, 'Shortlist.', 'Too slow for everything.')
K.quiz('e', 'A cross-encoder reads', ['Only the page', 'The question and page together', 'Only the question', 'Only numbers'], 1, 'Together.', 'One score per pair.')
K.quiz('e', 'Which can be pre computed and indexed?', ['Cross-encoder scores', 'Bi-encoder page vectors', 'Both', 'Neither'], 1, 'Separate encoding.', 'That is why vector search is fast.')
K.quiz('m', 'ColBERT is called', ['Early fusion', 'Late interaction', 'Sparse', 'Graph search'], 1, 'Word vectors matched later.', 'Khattab and Zaharia 2020.')
K.quiz('m', 'N too small means', ['Slower', 'The right page may never reach the re-ranker', 'Better accuracy', 'Nothing'], 1, 'Cut early.', 'Measure recall at N.')
K.quiz('m', 'CrossEncoder.rank returns', ['Vectors', 'Sorted dicts with corpus_id and score', 'A matrix', 'Nothing'], 1, 'Sorted.', 'Add return_documents for text.')
K.quiz('m', 'Re-ranker cost grows with', ['The number of stored pages', 'N and page length', 'The index type', 'Nothing'], 1, 'Per pair.', 'Only the shortlist.')
K.quiz('h', 'Why do cross-encoders handle "cannot" better?', ['Bigger vectors', 'Words of the question and page attend to each other in one pass', 'They use BM25', 'Luck'], 1, 'Joint reading.', 'Bi-encoders compress each text alone.')
K.quiz('h', 'Using one fixed re-ranker score threshold across all questions is', ['Always fine', 'Risky, scores are best compared within one question', 'Required', 'Faster'], 1, 'Calibration.', 'Check on labelled data.')
K.quiz('h', 'RankGPT showed that', ['LLMs cannot rank', 'LLMs can re-rank by ordering candidate lists', 'Re-ranking hurts', 'BM25 is best'], 1, '2023.', 'At higher cost.')
K.quiz('x', 'Interview: answers often cite a related but wrong page. What do you add first?', ['A bigger LLM', 'A cross-encoder re-ranking stage on the top 50 hybrid results, tuned with recall at N and MRR on labelled questions', 'More chunks in the prompt', 'Lower temperature'], 1, 'Ordering problem.', 'Measure before and after.')

K.calc('e', 'Right page at rank 4. Reciprocal rank?', '0.25', '1 / rank.', ['Rank 4.', '1 / 4.', eq('0.25')], check=0.25, tol=0.001)
K.calc('e', 'Ranks 1, 2 and 4 for three questions. MRR? 3 decimals.', '0.583', 'Average of 1/r.', ['1 + 0.5 + 0.25 = 1.75.', 'Divide by 3.', eq('0.583')], check=round(1.75 / 3, 3), tol=0.0005)
K.calc('m', 'Re-ranker 4 ms per pair, N = 50. Added ms?', '200', 'Multiply.', ['50 pairs.', '4 ms each.', eq('200 ms')], check=200)
K.calc('m', 'Same in batches of 25 that each take 30 ms. ms?', '60', 'Batches &times; time.', ['50 / 25 = 2 batches.', '30 ms each.', eq('60 ms')], check=60)
K.calc('h', 'Re-ranking all 10,000 pages at 4 ms each: seconds?', '40', 'Multiply.', ['10,000 &times; 4 ms.', '40,000 ms.', eq('40 s')], check=40)
K.calc('h', 'Right page inside top 50 for 46 of 50 questions. Recall at 50?', '0.92', 'Divide.', ['46 found.', '50 questions.', eq('0.92')], check=0.92, tol=0.001)

K.assign('rerankfn', 'e', 'Re-rank a shortlist',
         '<p>Write <code>rerank(question, shortlist, score, k)</code>. shortlist is a list of texts and score(question, text) returns a number. Return the k texts with the highest scores, best first, ties by original order.</p>',
         '''
def rerank(question, shortlist, score, k):
    # your code here
    pass
''', [('rerank("q", ["aa", "b", "ccc"], lambda q, t: len(t), 2)', ['ccc', 'aa']), ('rerank("q", ["x", "y"], lambda q, t: 1, 1)', ['x'])],
         '''
def rerank(question, shortlist, score, k):
    scored = [(score(question, t), -i, t) for i, t in enumerate(shortlist)]
    return [t for _, _, t in sorted(scored, reverse=True)[:k]]
''', 'Sort by (score, minus position) descending to keep ties in order.', '<p>Swap the lambda for CrossEncoder.predict in real code.</p>')
K.assign('mrrfn', 'm', 'Mean reciprocal rank',
         '<p>Write <code>mrr(results, right)</code>. results is a list of ranked id lists, right the list of correct ids, one per question. Each question scores 1 / position of its right id (from 1), or 0 if missing. Return the mean rounded to 3 decimals.</p>',
         '''
def mrr(results, right):
    # your code here
    pass
''', [('mrr([["a", "b"], ["c", "d"]], ["b", "c"])', 0.75), ('mrr([["a"]], ["z"])', 0.0), ('mrr([["x", "y", "z", "w"]], ["w"])', 0.25)],
         '''
def mrr(results, right):
    total = 0
    for ranked, r in zip(results, right):
        if r in ranked:
            total += 1 / (ranked.index(r) + 1)
    return round(total / len(results), 3)
''', 'Use list.index plus 1 for the position.', '<p>The standard number for "how high is the right answer".</p>')

K.must('Idea', 'Fast first pass (bi-encoder or hybrid) for N candidates, slow careful re-ranker for the top k.')
K.must('Kinds', 'Bi-encoder: separate, indexable. Cross-encoder: joint, best, per pair. ColBERT: late interaction.')
K.must('Tools', 'sentence_transformers.CrossEncoder(...).rank(q, docs, top_k), bge-reranker-v2-m3, hosted rerank APIs, LLM re-ranking.')
K.must('Tune', 'Recall at N for the first pass, MRR or nDCG after re-ranking, latency grows with N.')
K.must('Care', 'Compare scores within a question only. Measure on labelled questions before and after.')

T = K.topic(
    slug='rg-rerank', topic='rg-rerank', step=(2, 'Better ranking', 'rg-h2', 'Re-rank results, improve the question and measure retrieval quality.', 'Hybrid search and ranking'),
    title='Re-ranking: a careful second look', short='Re-ranking', badge='2.1', minutes=45,
    lead='Why a fast vector search misses subtle meaning, how cross-encoders read the question and page together, how ColBERT sits in between, and how to add a re-ranker with sentence-transformers and tune how many candidates it sees.',
    desc='re-ranking, reranker, cross-encoder, bi-encoder, ColBERT, late interaction, sentence-transformers CrossEncoder, bge-reranker-v2-m3, ms-marco MiniLM, Cohere rerank, RankGPT, two stage retrieval, MRR',
    summary='Two stage retrieval, bi-encoders against cross-encoders, ColBERT, CrossEncoder.rank and tuning N and k.',
    keywords=['re-ranking', 'cross-encoder', 'ColBERT', 'two stage', 'MRR'],
    recap='<p>Search wide and fast, then read the best few carefully. Tune how many get the careful read.</p>',
    added='2026-12-07')
