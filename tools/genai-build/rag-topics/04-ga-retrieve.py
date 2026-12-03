# RAG 2.1: better retrieval. Checked against Robertson and Zaragoza 2009 (The Probabilistic Relevance Framework: BM25
# and beyond, k1 usually 1.2 to 2.0, b = 0.75), the Lucene BM25 IDF form ln(1 + (N - n + 0.5) / (n + 0.5)), Cormack,
# Clarke and Buettcher 2009 (reciprocal rank fusion with k = 60), Nogueira and Cho 2019 (passage reranking with BERT),
# the sentence-transformers CrossEncoder documentation (cross-encoder/ms-marco-MiniLM-L-6-v2), the rank_bm25 package
# (BM25Okapi), Gao et al. 2022 (HyDE, hypothetical document embeddings), Carbonell and Goldstein 1998 (maximal
# marginal relevance) and Khattab and Zaharia 2020 (ColBERT late interaction).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-retrieve')
K = Kit()

K.code('bm25', r'''
# BM25 keyword scoring on a tiny corpus (k1 = 1.5, b = 0.75)
import math
docs = ["error code E42 on the printer", "the printer is out of paper",
        "reset your password from settings", "E42 means the paper tray is open"]
toks = [d.lower().split() for d in docs]
N, avgdl = len(toks), sum(len(t) for t in toks) / len(toks)
k1, b = 1.5, 0.75

def idf(term):
    n = sum(1 for t in toks if term in t)
    return math.log(1 + (N - n + 0.5) / (n + 0.5))

def bm25(query, t):
    s = 0.0
    for q in query.lower().split():
        f = t.count(q)
        s += idf(q) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avgdl))
    return s

query = "E42 printer"
for d, t in sorted(zip(docs, toks), key=lambda p: -bm25(query, p[1])):
    print(f"{bm25(query, t):.3f}  {d}")
''')

K.code('rrf', r'''
# Reciprocal rank fusion of a keyword list and a vector list
keyword = ["D3", "D1", "D5", "D7"]
vector = ["D1", "D4", "D3", "D2"]

def rrf(lists, k=60):
    score = {}
    for ranking in lists:
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score.items(), key=lambda p: -p[1])

for doc, s in rrf([keyword, vector]):
    print(doc, round(s, 4))
''')

K.code('mmr', r'''
# Maximal marginal relevance: pick results that are relevant AND not repeats of each other
relevance = {"A": 0.90, "B": 0.89, "C": 0.70, "D": 0.60}       # similarity to the query
same = {("A", "B"): 0.98, ("A", "C"): 0.20, ("A", "D"): 0.30,     # similarity between results
        ("B", "C"): 0.25, ("B", "D"): 0.30, ("C", "D"): 0.10}
sim = lambda x, y: same.get((x, y), same.get((y, x), 1.0))

def mmr(k, lam=0.5):
    chosen, left = [], sorted(relevance)
    while left and len(chosen) < k:
        best = max(left, key=lambda d: lam * relevance[d] - (1 - lam) * max([sim(d, c) for c in chosen] or [0]))
        chosen.append(best)
        left.remove(best)
    return chosen

print("plain top 3:", sorted(relevance, key=relevance.get, reverse=True)[:3])
print("MMR top 3  :", mmr(3))
''')

RERANK = '''from sentence_transformers import CrossEncoder

reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
query = "printer shows E42"
candidates = [                      # for example the top 20 from hybrid search
    "E42 means the paper tray is open.",
    "The printer is out of paper.",
    "Reset your password from settings.",
]
scores = reranker.predict([(query, c) for c in candidates])
for score, text in sorted(zip(scores, candidates), reverse=True):
    print(round(float(score), 2), text)'''

HYBRID = '''from rank_bm25 import BM25Okapi

corpus = ["error code E42 on the printer", "the printer is out of paper",
          "reset your password from settings", "E42 means the paper tray is open"]
bm25 = BM25Okapi([d.lower().split() for d in corpus])
kw_scores = bm25.get_scores("e42 printer".split())
keyword_rank = [corpus[i] for i in sorted(range(len(corpus)), key=lambda i: -kw_scores[i])]
# vector_rank = your vector store results for the same query, best first
# fused = rrf([keyword_rank, vector_rank])'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why plain vector search is not enough', f'''
{talk('Vector search is great at meaning but weak at exact things. Ask for error code E42, a product id such as SKU 88231 or a rare name, and the embedding may treat it like any other short word and return something only loosely related. Old fashioned keyword search is the opposite: it nails exact words but misses synonyms. Production RAG systems therefore combine both, then use a stronger model to reorder the best candidates. This chapter builds that stack: BM25 keyword search, hybrid fusion, reranking, smarter queries and diverse results.')}
{wwh('Better retrieval combines keyword and vector search, reranks candidates with a stronger model, and improves the query itself.',
     'If the right chunk is not retrieved, no prompt and no model can save the answer. Retrieval quality sets the ceiling for RAG quality.',
     'Run BM25 and vector search, fuse with reciprocal rank fusion, rerank the top 20 to 50 with a cross encoder, keep the best few, and rewrite unclear queries.')}
{scene('asking at a hardware shop', '<p>Ask for “that thing to fix a dripping tap” and a good shopkeeper understands the meaning. Ask for “washer size 1/2 inch” and they need the exact item. A shop that only does one of these sends you home with the wrong part.</p>')}
''', kw=['retrieval quality', 'exact match', 'keyword search', 'vector search', 'hybrid', 'reranking'])

K.lesson('bm25', 'BM25: smart keyword search', f'''
{talk('BM25 is the keyword ranking formula behind classic search engines such as Lucene, Elasticsearch and OpenSearch. It rewards documents that contain the query words, with three sensible twists. Rare words count more than common words, which is the inverse document frequency. Repeating a word helps, but with diminishing returns, controlled by k1. And long documents are not rewarded just for being long, which b controls. Typical values are k1 between 1.2 and 2.0 and b equal to 0.75. The program scores four help desk lines for the query “E42 printer”.')}
{fx('BM25 score of document D for query Q', 'score(D, Q) = sum over terms q of IDF(q) &times; f(q, D) &times; (k<sub>1</sub> + 1) / (f(q, D) + k<sub>1</sub> &times; (1 &minus; b + b &times; |D| / avgdl))', 'f(q, D) is how often q appears in D, |D| is the length of D, avgdl the average length. IDF(q) = ln(1 + (N &minus; n<sub>q</sub> + 0.5) / (n<sub>q</sub> + 0.5)).', key=True)}
{run('bm25')}
{note('BM25 needs no training and no GPU, and it is strong on ids, codes, names and rare terms. That is exactly where embeddings are weakest.', 'tip')}
''', kw=['BM25', 'keyword search', 'IDF', 'term frequency', 'k1', 'b', 'Lucene', 'Elasticsearch', 'rank_bm25'])

K.lesson('hybrid', 'Hybrid search with reciprocal rank fusion', f'''
{talk('Hybrid search runs keyword search and vector search for the same query, then merges the two ranked lists. Their raw scores live on different scales, so adding them directly is unreliable. Reciprocal rank fusion, from Cormack and colleagues in 2009, avoids the problem by using only ranks. Each list gives a document 1 divided by k plus its rank, with k usually 60, and the scores are added. A document that both methods rank highly rises to the top. Elasticsearch, OpenSearch, Weaviate, Qdrant and others offer hybrid search with fusion built in.')}
{viz('garrf')}
{run('rrf')}
{fx('Reciprocal rank fusion', 'RRF(d) = sum over lists of 1 / (k + rank(d))', 'k is usually 60. A document missing from a list gets nothing from it.', key=True)}
{api('hybrid.py', HYBRID, {1: 'pip install rank_bm25', 5: 'Build a BM25 index from tokenised documents.', 6: 'Keyword scores for the query.', 9: 'Fuse with the vector ranking using RRF.'})}
''', kw=['hybrid search', 'reciprocal rank fusion', 'RRF', 'k = 60', 'fusion', 'Cormack 2009'])

K.lesson('rerank', 'Reranking with cross encoders', f'''
{talk('An embedding model turns the question and each chunk into vectors separately, then compares them. That is fast, but the two texts never really look at each other. A cross encoder reads the question and one chunk together and outputs a relevance score. It is much more accurate, and much slower, so we use it only on the top 20 to 50 candidates from the fast search. Nogueira and Cho showed this works well with BERT in 2019. Hosted rerankers exist too, from providers such as Cohere and Voyage AI. A late interaction model, ColBERT, sits in between: it keeps one vector per token and matches them cleverly, with near cross encoder quality at much lower cost.')}
{versus('Bi encoder and cross encoder', ['', 'Bi encoder (embeddings)', 'Cross encoder (reranker)'], [
    ['Input', 'Question and chunk encoded separately', 'Question and chunk read together'],
    ['Speed', 'Very fast, vectors precomputed', 'Slow, runs once per pair'],
    ['Accuracy', 'Good', 'Better'],
    ['Use', 'First stage over millions', 'Second stage over the top 20 to 50']],
    'Retrieve widely and fast, then rerank a short list carefully.')}
{api('rerank.py', RERANK, {3: 'A small open reranker trained on MS MARCO search data.', 10: 'Score each (question, chunk) pair together.', 11: 'Sort by score and keep the best few for the prompt.'})}
''', kw=['reranking', 'cross encoder', 'bi encoder', 'two stage retrieval', 'ColBERT', 'late interaction', 'MS MARCO', 'Cohere Rerank'])

K.lesson('query', 'Smarter queries and diverse results', f'''
{talk('Users type short, vague or chatty questions such as “and what about returns?” A query rewriting step uses the conversation to turn that into a complete search query: “return policy for electronics bought online”. Multi query retrieval asks a model for several versions of the question and searches with all of them. Decomposition splits a two part question into two searches. HyDE, from Gao and colleagues in 2022, asks a model to write a pretend answer first, then embeds that answer, because an answer looks more like the stored documents than a question does. Finally, top results are often near copies of each other. Maximal marginal relevance picks results that are both relevant and different from those already chosen, so the prompt gets more distinct facts.')}
{run('mmr')}
{table(['Technique', 'What it does', 'When it helps'], [
    ['Query rewriting', 'Makes a full search query from the chat', 'Follow up questions, pronouns'],
    ['Multi query', 'Searches several phrasings, merges results', 'Vague questions'],
    ['Decomposition', 'Splits into sub questions', 'Questions with two or more parts'],
    ['HyDE', 'Embeds a pretend answer instead of the question', 'Short questions, specialist language'],
    ['Metadata filters', 'Limits by date, product, language or access', 'Large mixed collections'],
    ['MMR', 'Balances relevance and variety', 'Many near duplicate chunks']])}
''', kw=['query rewriting', 'multi query', 'query decomposition', 'HyDE', 'metadata filters', 'MMR', 'maximal marginal relevance', 'diversity'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that keyword and meaning search each miss things. A student builds hybrid search with RRF and adds a reranker. A professional tunes candidate counts, filters and query rewriting with measurements, and watches latency. An expert trains or fine tunes embedding and reranking models on their own data, and uses late interaction models where they pay off.')}
{ladder(
    '<p>Keyword search finds exact words, vector search finds meaning. Use both.</p>',
    '<p>BM25, hybrid search with RRF, cross encoder reranking of the top candidates, MMR for variety.</p>',
    '<p>Query rewriting, metadata filters, candidate counts chosen by recall and latency, contextual chunks plus reranking.</p>',
    '<p>Fine tuned embedders and rerankers on in domain pairs, ColBERT style late interaction, learned sparse retrieval.</p>')}
{grow('Combine keyword and vector search.', 'Fuse, rerank and diversify results.', 'Tune and train a retrieval stack.')}
{lab('Hybrid beats either alone', 'Make a list of 30 short help desk answers, including some with codes like E42 or ids. Write 10 test questions with the correct answer for each. Measure how often the right answer is in the top 3 with BM25 alone, with vectors alone, and with RRF fusion of both. Then add a cross encoder reranker and measure again.')}
''', kw=['beginner', 'expert', 'learned sparse retrieval', 'fine tuned embeddings'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>BM25</b>: rare words count more, repeats saturate (k1), long documents normalised (b = 0.75).',
    '<b>Hybrid</b>: keyword plus vector, fused by rank with RRF = sum of 1 / (60 + rank).',
    '<b>Rerank</b>: cross encoder over the top 20 to 50. Accurate but slow. ColBERT is a middle path.',
    '<b>Queries</b>: rewrite, multi query, decompose, HyDE, metadata filters.',
    '<b>Variety</b>: MMR avoids near duplicate chunks.'],
    'RAG 2.2: measuring retrieval and answers so you know what to fix.')}
{files('Two tasks: implement RRF and BM25 inverse document frequency.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which search is best at exact codes like E42?', ['Vector search', 'Keyword search such as BM25', 'Image search', 'Random search'], 1, 'Exact words.', 'Embeddings blur rare tokens.')
K.quiz('e', 'Hybrid search combines', ['Two databases', 'Keyword and vector search', 'Two LLMs', 'Text and images only'], 1, 'Both kinds.', 'Then fuses the rankings.')
K.quiz('e', 'A reranker is used on', ['Every document', 'A short list of top candidates', 'Only the question', 'Nothing'], 1, 'Second stage.', 'It is accurate but slow.')
K.quiz('m', 'In BM25, why do rare words count more?', ['They are longer', 'Inverse document frequency gives them more weight', 'Random choice', 'They are capitalised'], 1, 'IDF.', 'A rare word says more about which document matches.')
K.quiz('m', 'Why fuse by rank instead of adding raw scores?', ['Ranks are prettier', 'The two methods score on different scales', 'Scores are secret', 'It is required'], 1, 'Scales differ.', 'RRF uses only positions.')
K.quiz('m', 'A cross encoder differs from embeddings because it', ['Uses no model', 'Reads the question and the chunk together', 'Is faster', 'Stores vectors'], 1, 'Joint reading.', 'More accurate, slower.')
K.quiz('m', 'HyDE embeds', ['The raw question', 'A pretend answer written by a model', 'A random document', 'Only keywords'], 1, 'Hypothetical document.', 'Answers resemble stored documents.')
K.quiz('h', 'With RRF and k = 60, what does rank 1 in one list contribute?', ['1', '1/61', '1/60', '60'], 1, '1/(k + rank).', '1/(60 + 1).')
K.quiz('h', 'Top results are five near copies. Which technique helps?', ['BM25', 'Maximal marginal relevance', 'Larger chunks', 'Higher temperature'], 1, 'Variety.', 'MMR penalises similarity to chosen results.')
K.quiz('h', 'BM25’s b parameter controls', ['Rare word weight', 'Length normalisation', 'Number of results', 'Embedding size'], 1, 'Length.', 'b = 0.75 is a common default.')
K.quiz('x', 'Interview: support search misses product codes and also misses paraphrased questions. Design?', ['Vector only', 'Hybrid BM25 plus vectors with RRF, cross encoder reranking of the top 30, query rewriting, measured recall', 'Keyword only', 'Bigger LLM'], 1, 'Full stack.', 'Each piece fixes a different failure.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'RRF with k = 60: a document is rank 1 in both lists. Its score? Give 4 decimals.', '0.0328', 'Two times 1/61.', ['Each list: 1/61 = 0.01639.', 'Two lists.', eq('2 &times; 0.01639 = 0.0328')], check=0.0328)
K.calc('e', 'A reranker scores 30 candidates at 8 ms each, one after another. Total milliseconds?', '240', 'Multiply.', ['30 pairs.', '8 ms each.', eq('240 ms')], check=240)
K.calc('m', 'RRF, k = 60: document X is rank 2 in keywords and missing from vectors. Score? Give 4 decimals.', '0.0161', '1/(60 + 2).', ['Keyword part: 1/62 = 0.01613.', 'Vector part: 0.', eq('0.0161')], check=0.0161)
K.calc('m', 'BM25 IDF with N = 4 documents and a term in n = 1 document: ln(1 + (4 &minus; 1 + 0.5) / (1 + 0.5)). Give 3 decimals.', '1.204', 'Compute the fraction first.', ['(3.5) / (1.5) = 2.333.', '1 + 2.333 = 3.333.', eq('ln(3.333) = 1.204')], check=1.204)
K.calc('h', 'Same corpus, a term in all 4 documents. IDF = ln(1 + 0.5 / 4.5)? Give 3 decimals.', '0.105', 'Common words get little weight.', ['0.5 / 4.5 = 0.111.', '1 + 0.111 = 1.111.', eq('ln(1.111) = 0.105')], check=0.105)
K.calc('h', 'Recall@5 is 70% with vectors, 64% with BM25 and 82% with hybrid. How many percentage points does hybrid add over the better single method?', '12', 'Compare with the best single.', ['Best single: 70%.', 'Hybrid: 82%.', eq('82 &minus; 70 = 12 points')], check=12)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fuse', 'e', 'Reciprocal rank fusion',
         '<p>Write <code>rrf(lists, k)</code>. lists is a list of rankings, each a list of document ids best first. Each list adds 1 / (k + rank) to a document, with rank starting at 1. Return the ids sorted by fused score, highest first, breaking ties by id in alphabetical order.</p>',
         '''
def rrf(lists, k):
    # your code here
    pass
''', [('rrf([["D3", "D1", "D5"], ["D1", "D4", "D3"]], 60)', ['D1', 'D3', 'D4', 'D5']), ('rrf([["a"], ["b"]], 60)', ['a', 'b']), ('rrf([["x", "y"]], 1)', ['x', 'y'])],
         '''
def rrf(lists, k):
    score = {}
    for ranking in lists:
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score, key=lambda d: (-round(score[d], 12), d))
''', 'A dict of running scores, enumerate from 1, then sort by minus the score and the id.', '<p>Many search engines fuse hybrid results this way.</p>')
K.assign('idf', 'm', 'BM25 inverse document frequency',
         '<p>Write <code>idf_table(docs)</code>. docs is a list of strings. Split each on spaces in lower case. For every distinct term return ln(1 + (N &minus; n + 0.5) / (n + 0.5)) rounded to 3 decimals, where N is the number of documents and n the number containing the term. Return a dict.</p>',
         '''
import math

def idf_table(docs):
    # your code here
    pass
''', [('idf_table(["a b", "a c"])', {'a': 0.182, 'b': 0.693, 'c': 0.693}), ('idf_table(["x"])', {'x': 0.288})],
         '''
import math

def idf_table(docs):
    sets = [set(d.lower().split()) for d in docs]
    N = len(sets)
    terms = set().union(*sets) if sets else set()
    out = {}
    for t in terms:
        n = sum(1 for s in sets if t in s)
        out[t] = round(math.log(1 + (N - n + 0.5) / (n + 0.5)), 3)
    return out
''', 'Use a set of words per document, count documents per term, then apply the formula.', '<p>IDF is the part of BM25 that makes rare words matter.</p>')

K.must('BM25', 'sum IDF(q) &times; f(k1+1) / (f + k1(1 &minus; b + b|D|/avgdl)). k1 1.2 to 2.0, b 0.75. Strong on codes, ids, names.')
K.must('Hybrid', 'Keyword plus vector. RRF(d) = sum 1/(k + rank), k = 60 (Cormack 2009). Scale free.')
K.must('Rerank', 'Cross encoder reads question and chunk together, run on the top 20 to 50. Bi encoder first, cross encoder second. ColBERT late interaction in between.')
K.must('Queries', 'Rewrite follow ups, multi query, decompose, HyDE (embed a pretend answer, Gao 2022), metadata filters.')
K.must('MMR', 'Pick relevant results that differ from those already chosen. Avoids near duplicates in the prompt.')

T = K.topic(
    slug='ga-retrieve', topic='ga-retrieve', step=(2, 'Better retrieval and answers', 'ga-r2', 'Hybrid search and reranking, measuring RAG, and advanced patterns such as corrective, agentic and graph RAG.', 'Retrieval augmented generation'),
    title='Better retrieval: BM25, hybrid search and reranking', short='Hybrid search and reranking', badge='2.1', minutes=55,
    lead='Why vector search alone misses things, BM25 keyword scoring you can run, hybrid search with reciprocal rank fusion you can play with, cross encoder reranking, and smarter queries with HyDE and MMR.',
    desc='BM25, keyword search, IDF, k1, b, hybrid search, reciprocal rank fusion, RRF, reranking, cross encoder, bi encoder, ColBERT, query rewriting, multi query, decomposition, HyDE, metadata filters, MMR, maximal marginal relevance',
    summary='BM25, hybrid search with RRF, cross encoder reranking, query rewriting, HyDE and MMR.',
    keywords=['BM25', 'hybrid search', 'RRF', 'reranking', 'HyDE'],
    recap='<p>Search by words and by meaning, fuse by rank, rerank a short list carefully, and fix vague queries before you search.</p>',
    added='2026-12-02')
