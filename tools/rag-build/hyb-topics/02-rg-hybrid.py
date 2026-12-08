# Hybrid search and ranking 5.2: hybrid search. Checked against Cormack, Clarke and Buettcher 2009 (Reciprocal Rank
# Fusion, SIGIR, k = 60), Bruch, Gai and Ingber 2023 (An Analysis of Fusion Functions for Hybrid Retrieval, ACM TOIS:
# a tuned convex combination of normalised scores can beat RRF, and RRF is sensitive to k), the pgvector README (Hybrid
# Search with PostgreSQL full text search, RRF and cross encoder examples in pgvector-python), the PostgreSQL 19 docs
# (tsvector, to_tsvector, generated columns, GIN indexes, websearch_to_tsquery with or and quotes, ts_rank_cd, the
# default parser splitting hyphenated codes), the Weaviate docs (hybrid search with alpha, 1 is pure vector), the
# Elasticsearch docs (rrf retriever), the OpenSearch docs (hybrid query with a normalization processor), and the
# ParadeDB pg_search docs (BM25 in PostgreSQL built on Tantivy). SQL run in PGlite with pgvector 0.8.7.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-hybrid')
K = Kit()

K.code('fuse', r'''
# Two ways to fuse: reciprocal rank fusion, and a weighted sum of min max normalised scores
keyword = {"doc5": 7.1, "doc1": 3.2}                                  # BM25 scores, unbounded
meaning = {"doc2": 0.93, "doc3": 0.91, "doc5": 0.84, "doc4": 0.41, "doc1": 0.30}   # cosine similarity

def ranks(scores):
    return {d: r for r, d in enumerate(sorted(scores, key=scores.get, reverse=True), start=1)}

def rrf(*lists, k=60):
    out = {}
    for scores in lists:
        for d, r in ranks(scores).items():
            out[d] = out.get(d, 0) + 1 / (k + r)
    return sorted(out, key=out.get, reverse=True)

def minmax(scores):
    lo, hi = min(scores.values()), max(scores.values())
    return {d: (s - lo) / (hi - lo or 1) for d, s in scores.items()}

def weighted(alpha):
    kn, mn = minmax(keyword), minmax(meaning)
    docs = set(kn) | set(mn)
    out = {d: alpha * mn.get(d, 0) + (1 - alpha) * kn.get(d, 0) for d in docs}
    return sorted(out, key=lambda d: (-out[d], d))

print("RRF:          ", rrf(keyword, meaning))
for a in [0.2, 0.5, 0.8]:
    print(f"weighted a={a}:", weighted(a))
''')

K.code('alpha', r'''
# Tune alpha on labelled questions: pick the value with the best average reciprocal rank of the right page
labelled = [  # (keyword scores, meaning scores, the right page)
    ({"a": 9.0, "b": 1.0}, {"b": 0.9, "a": 0.5, "c": 0.4}, "a"),
    ({}, {"c": 0.95, "a": 0.6, "b": 0.2}, "c"),
    ({"b": 4.0, "c": 3.5}, {"c": 0.8, "b": 0.7, "a": 0.1}, "c"),
]

def norm(s):
    if not s:
        return {}
    lo, hi = min(s.values()), max(s.values())
    return {d: (v - lo) / (hi - lo or 1) for d, v in s.items()}

def mrr(alpha):
    total = 0
    for kw, me, right in labelled:
        kn, mn = norm(kw), norm(me)
        score = {d: alpha * mn.get(d, 0) + (1 - alpha) * kn.get(d, 0) for d in set(kn) | set(mn)}
        order = sorted(score, key=lambda d: (-score[d], d))
        total += 1 / (order.index(right) + 1)
    return total / len(labelled)

for a in [0.0, 0.25, 0.5, 0.75, 1.0]:
    print(f"alpha {a:4.2f}: MRR {mrr(a):.3f}")
''', long=True)

RRF_TS = '''// RRF over any number of ranked id lists. Only positions matter, so BM25 and cosine scores never need scaling.
function rrf(lists: string[][], k = 60): [string, number][] {
  const s = new Map<string, number>();
  lists.forEach((list) => list.forEach((id, i) => s.set(id, (s.get(id) ?? 0) + 1 / (k + i + 1))));
  return [...s.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

const keyword = ["doc5", "doc1"];
const meaning = ["doc2", "doc3", "doc5", "doc4", "doc1"];
for (const [id, score] of rrf([keyword, meaning])) console.log(id, score.toFixed(5));'''

HELP = '''
CREATE TABLE docs (
  id int PRIMARY KEY, body text, embedding vector(3),
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED
);
INSERT INTO docs (id, body, embedding) VALUES
  (1, 'XJ-4471 battery replacement guide',               '[0.1,0.9,0.1]'),
  (2, 'How to get your money back for a faulty phone',   '[0.9,0.2,0.1]'),
  (3, 'Refund rules for damaged devices',                '[0.85,0.3,0.1]'),
  (4, 'Battery care tips for all phones',                '[0.2,0.8,0.3]'),
  (5, 'XJ-4471 refund and return form',                  '[0.6,0.5,0.1]');
CREATE INDEX ON docs USING gin (tsv);
'''

FTS = '''-- How PostgreSQL splits a product code: watch the hyphen
SELECT to_tsvector('english', 'XJ-4471 refund and return form') AS tsv;

-- websearch_to_tsquery joins words with AND by default
SELECT id, body FROM docs, websearch_to_tsquery('english', 'refund XJ-4471') q
WHERE tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC;

-- With "or" any word may match, so more pages qualify
SELECT id, body, round(ts_rank_cd(tsv, q)::numeric, 3) AS rank
FROM docs, websearch_to_tsquery('english', 'refund or battery') q
WHERE tsv @@ q ORDER BY rank DESC, id;'''

HYB = '''-- Hybrid search in one SQL statement: two ranked lists fused with RRF (k = 60)
WITH semantic AS (
  SELECT id, rank() OVER (ORDER BY embedding <=> '[0.8,0.4,0.1]') AS r
  FROM docs ORDER BY embedding <=> '[0.8,0.4,0.1]' LIMIT 20
),
keyword AS (
  SELECT id, rank() OVER (ORDER BY ts_rank_cd(tsv, q) DESC) AS r
  FROM docs, websearch_to_tsquery('english', 'refund XJ-4471') q
  WHERE tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC LIMIT 20
)
SELECT coalesce(s.id, k.id) AS id,
       round(coalesce(1.0 / (60 + s.r), 0) + coalesce(1.0 / (60 + k.r), 0), 5) AS rrf_score
FROM semantic s FULL OUTER JOIN keyword k ON s.id = k.id
ORDER BY rrf_score DESC, id
LIMIT 5;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why two searches beat one', f'''
{talk('Keyword search and meaning search fail in opposite ways. Keyword search finds the exact product code XJ-4471 instantly, but misses a page about getting money back when you typed refund. Meaning search finds that page, but may rank a guide for a different model above the one with your exact code. Hybrid search runs both and merges their answers, so each covers the other’s blind spot. It is like asking two friends for directions, one who knows the street names and one who knows the landmarks, and going where both point.')}
{wwh('Hybrid search runs keyword (BM25 or full text) and vector search on the same question and fuses the two ranked lists into one.',
     'It catches exact terms and paraphrases at once, and is the default retrieval in most production RAG systems.',
     'Fetch the top 20 to 100 from each, then merge with reciprocal rank fusion or a weighted sum of normalised scores, and optionally re-rank the merged list.')}
{viz('rghybrid')}
''', kw=['hybrid search', 'keyword search', 'vector search', 'fusion', 'blind spots'])

K.lesson('fts', 'The keyword half in PostgreSQL', f'''
{talk('PostgreSQL has had full text search for many years. A tsvector column stores the important words of each row in a normalised form, and a GIN index finds rows that contain given words quickly. websearch_to_tsquery reads a search box string the way people type it, with quotes for phrases, the word or, and a minus to exclude. Note two traps that the first example shows: words are joined with AND unless you say or, and the default parser splits a hyphenated code like XJ-4471 into pieces. ts_rank_cd scores how well a row matches. It is not BM25, but it works well for hybrid search, and extensions such as ParadeDB’s pg_search add true BM25 to PostgreSQL.')}
{pg('Full text search with tsvector and GIN', FTS, {2: 'The code becomes xj and -4471.', 5: 'Both words must match, so only row 5 qualifies.', 9: 'or lets either word match.'}, setup_sql=HELP)}
{note('Keep the tsvector in a generated column so it can never fall out of date with the text, and choose the language configuration that matches your documents.', 'tip')}
{see('sql', 'sql-intro', 'SQL: what a database is', 'The basics of tables and queries behind the full text examples.')}
''', kw=['full text search', 'tsvector', 'GIN index', 'websearch_to_tsquery', 'ts_rank_cd', 'pg_search', 'ParadeDB'])

K.lesson('rrf', 'Fusion with RRF', f'''
{talk('Keyword scores and cosine similarities live on different scales, so you cannot just add them. Reciprocal rank fusion, published by Cormack, Clarke and Büttcher in 2009, ignores the scores and uses only positions. A page at position r in a list earns one divided by sixty plus r. Add the earnings from both lists and sort. A page that is near the top of both lists wins. The constant sixty keeps one first place from dominating. The SQL example does the whole thing in one statement, with a full outer join so pages found by only one search still count.')}
{fx('Reciprocal rank fusion', 'RRF(d) = &Sigma;<sub>lists</sub> 1 / (k + rank<sub>list</sub>(d)),  k = 60', 'rank starts at 1. Pages missing from a list earn nothing from it.', key=True)}
{pg('Hybrid search with RRF in one SQL query', HYB, {2: 'Meaning list with its ranks.', 6: 'Keyword list with its ranks.', 11: 'Add 1 / (60 + rank) from each list. Missing means 0.', 13: 'FULL OUTER JOIN keeps pages found by only one search.'}, setup_sql=HELP)}
{ts('rrf.ts', RRF_TS, {4: 'Each position earns 1 / (k + position).', 9: 'doc5 is in both lists, so it rises to the top.'})}
''', kw=['reciprocal rank fusion', 'RRF', 'k = 60', 'FULL OUTER JOIN', 'CTE', 'hybrid SQL'])

K.lesson('weighted', 'Weighted fusion and tuning alpha', f'''
{talk('The other common way is a weighted sum. First squeeze both kinds of score into the range zero to one, for example with min max scaling. Then mix them: alpha times the meaning score plus one minus alpha times the keyword score. Weaviate exposes exactly this alpha, where one means pure vector search. Bruch, Gai and Ingber studied fusion in 2023 and found that a weighted sum with a tuned alpha can beat RRF, while RRF needs no tuning and is hard to break. The second program tunes alpha on a few labelled questions, which is how you should choose it too.')}
{run('fuse')}
{run('alpha')}
{versus('RRF or weighted sum', ['', 'RRF', 'Weighted sum'], [
    ['Needs', 'Only ranks', 'Normalised scores'],
    ['Tuning', 'k, usually left at 60', 'alpha, tune on labelled questions'],
    ['Robust', 'Very, ignores score scales', 'Sensitive to normalisation and outliers'],
    ['Best when', 'No labelled data yet', 'You can measure and tune'],
    ['Where', 'Elasticsearch rrf retriever, pgvector examples, Pinecone advice', 'Weaviate alpha, OpenSearch normalization processor']],
    'Start with RRF. Move to a tuned weighted sum when you have labelled questions to tune on.')}
''', kw=['weighted sum', 'convex combination', 'alpha', 'min max normalisation', 'Weaviate alpha', 'tuning'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know two kinds of search can be combined. Intermediate learners write RRF in SQL. Professionals tune fusion on labelled questions and fix tokenizer traps such as product codes. Experts combine hybrid retrieval with re-ranking, query rewriting and per domain tuning.')}
{ladder(
    '<p>Ask two different searches, trust what both agree on.</p>',
    '<p>tsvector and GIN, RRF with k = 60, full outer join.</p>',
    '<p>Weighted fusion with tuned alpha, code aware tokenising, top N per list chosen by measurement.</p>',
    '<p>Learned sparse plus dense, re-ranking on top, per domain fusion, online tests.</p>')}
{grow('Explain hybrid search.', 'Write hybrid SQL with RRF.', 'Tune and ship hybrid retrieval.')}
{pglab('Keyword list with or', 'Using <code>docs</code> with its <code>tsv</code> column, return <b>id</b> of every row matching <code>websearch_to_tsquery(&#39;english&#39;, &#39;money or battery&#39;)</code>, ordered by <code>ts_rank_cd</code> descending, then id.',
       "SELECT id FROM docs ORDER BY id;",
       """SELECT id FROM docs, websearch_to_tsquery('english', 'money or battery') q
WHERE tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC, id;""", setup_sql=HELP, hint='Join with the query, filter with @@, order by ts_rank_cd descending then id.')}
{lab('Hybrid on your lab', 'Add a generated tsvector column and a GIN index to your chunks table. For 20 questions, compare the top 5 from vector only, keyword only and RRF hybrid. Count how often the right chunk is in the top 5 for each.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Hybrid</b> = keyword plus vector search, fused. Each covers the other’s blind spot.',
    '<b>PostgreSQL keyword half</b>: generated tsvector, GIN, websearch_to_tsquery, ts_rank_cd.',
    '<b>RRF</b>: 1 / (60 + rank) from each list, no score scaling needed.',
    '<b>Weighted sum</b>: normalise, alpha &times; meaning + (1 - alpha) &times; keyword, tune alpha.',
    '<b>Traps</b>: AND by default, hyphenated codes split by the parser.'],
    'Hybrid search and ranking 5.3: re-ranking.')}
{files('Two tasks: reciprocal rank fusion, and a min max weighted fusion.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Hybrid search combines', ['Two databases', 'Keyword search and vector search', 'Two models', 'SQL and NoSQL'], 1, 'Two kinds of search.', 'Fused into one list.')
K.quiz('e', 'Which finds an exact product code best?', ['Vector search', 'Keyword search', 'Neither', 'Random'], 1, 'Exact words.', 'Watch tokenizers.')
K.quiz('e', 'The usual k in RRF is', ['1', '10', '60', '100'], 2, 'From the 2009 paper.', '1 / (60 + rank).')
K.quiz('m', 'Why not just add BM25 and cosine scores?', ['It is illegal', 'They are on different scales', 'They are equal', 'It is slow'], 1, 'Scales.', 'Normalise first or use ranks.')
K.quiz('m', 'websearch_to_tsquery(\'english\', \'refund XJ-4471\') joins words with', ['OR', 'AND', 'NOT', 'Phrase'], 1, 'Default AND.', 'Type or for either.')
K.quiz('m', 'In RRF SQL, why FULL OUTER JOIN?', ['Speed', 'Keep pages found by only one of the searches', 'Required by CTE', 'To sort'], 1, 'Both sides.', 'Missing ranks count 0.')
K.quiz('m', 'Weaviate alpha = 1 means', ['Pure keyword', 'Pure vector', 'Equal mix', 'No search'], 1, 'Alpha weights meaning.', '0 is pure keyword.')
K.quiz('h', 'RRF of a page ranked 1st in one list only, k = 60?', ['1/60', '1/61', '2/61', '1'], 1, 'Rank from 1.', '1 / (60 + 1).')
K.quiz('h', 'Bruch et al. 2023 found a tuned convex combination', ['Always loses', 'Can beat RRF', 'Equals BM25', 'Needs no tuning'], 1, 'With tuning.', 'RRF is the safe default.')
K.quiz('h', 'The PostgreSQL parser turns XJ-4471 into', ['One token', 'xj and -4471', 'Nothing', 'xj4471'], 1, 'Hyphen handling.', 'Index codes in a separate column if needed.')
K.quiz('x', 'Interview: how many results do you take from each list before fusing?', ['Exactly k', 'More than the final k, often 20 to 100 each, chosen by measuring recall against latency', 'All rows', 'One'], 1, 'Room to fuse.', 'A page at rank 30 in one list can still win.')

K.calc('e', 'RRF for rank 1 in one list only, k = 60? 5 decimals.', '0.01639', '1 / 61.', ['k + 1 = 61.', '1 / 61.', eq('0.01639')], check=round(1 / 61, 5), tol=0.00001)
K.calc('e', 'Rank 1 in both lists? 5 decimals.', '0.03279', '2 / 61.', ['1 / 61 twice.', 'Add.', eq('0.03279')], check=round(2 / 61, 5), tol=0.00001)
K.calc('m', 'Rank 2 and rank 3? 5 decimals.', '0.03200', '1/62 + 1/63.', ['1/62 = 0.016129.', '1/63 = 0.015873.', eq('0.03200')], check=round(1 / 62 + 1 / 63, 5), tol=0.00001)
K.calc('m', 'Min max scale 0.84 between 0.30 and 0.93. 3 decimals.', '0.857', '(x - lo) / (hi - lo).', ['0.84 - 0.30 = 0.54.', '0.93 - 0.30 = 0.63.', eq('0.857')], check=round(0.54 / 0.63, 3), tol=0.0005)
K.calc('h', 'alpha 0.5, meaning 0.857, keyword 1.0. Weighted score? 4 decimals.', '0.9286', '0.5 &times; 0.857 + 0.5 &times; 1.', ['0.4286 + 0.5.', 'Using 0.8571.', eq('0.9286')], check=round(0.5 * (0.54 / 0.63) + 0.5, 4), tol=0.0005)
K.calc('h', 'alpha 0.8, meaning 1.0, keyword 0. Weighted score?', '0.8', 'alpha &times; meaning.', ['0.8 &times; 1.0 = 0.8.', '0.2 &times; 0 = 0.', eq('0.8')], check=0.8, tol=0.001)

K.assign('rrfa', 'e', 'Reciprocal rank fusion',
         '<p>Write <code>rrf(lists, k=60)</code> taking ranked id lists (best first) and returning ids sorted by total 1 / (k + rank), rank from 1, highest first, ties by id.</p>',
         '''
def rrf(lists, k=60):
    # your code here
    pass
''', [('rrf([["doc5", "doc1"], ["doc2", "doc3", "doc5", "doc4", "doc1"]])', ['doc5', 'doc1', 'doc2', 'doc3', 'doc4']), ('rrf([["a"], ["b"]])', ['a', 'b'])],
         '''
def rrf(lists, k=60):
    s = {}
    for ranked in lists:
        for r, d in enumerate(ranked, start=1):
            s[d] = s.get(d, 0) + 1 / (k + r)
    return sorted(s, key=lambda d: (-s[d], d))
''', 'Accumulate in a dict, then sort by minus score and id.', '<p>Only positions matter, so scales never need matching.</p>')
K.assign('wfuse', 'm', 'Weighted fusion',
         '<p>Write <code>weighted(keyword, meaning, alpha)</code>. Both are dicts of id to score. Min max scale each dict to 0..1 (if all values are equal, use 1 for each), treat missing ids as 0, and return ids sorted by alpha &times; meaning + (1 - alpha) &times; keyword, highest first, ties by id.</p>',
         '''
def weighted(keyword, meaning, alpha):
    # your code here
    pass
''', [('weighted({"a": 9, "b": 1}, {"b": 0.9, "a": 0.5, "c": 0.4}, 0.5)', ['a', 'b', 'c']), ('weighted({}, {"x": 0.2, "y": 0.8}, 1.0)', ['y', 'x'])],
         '''
def weighted(keyword, meaning, alpha):
    def norm(s):
        if not s:
            return {}
        lo, hi = min(s.values()), max(s.values())
        return {d: (v - lo) / (hi - lo) if hi > lo else 1.0 for d, v in s.items()}
    kn, mn = norm(keyword), norm(meaning)
    ids = set(kn) | set(mn)
    score = {d: alpha * mn.get(d, 0) + (1 - alpha) * kn.get(d, 0) for d in ids}
    return sorted(score, key=lambda d: (-score[d], d))
''', 'Write a small norm helper, then combine with get(d, 0).', '<p>Tune alpha on labelled questions, never by feel.</p>')

K.must('Why', 'Keyword search catches exact words and codes, vector search catches meaning. Hybrid fuses both lists.')
K.must('PostgreSQL', 'Generated tsvector column, GIN index, websearch_to_tsquery (AND by default, or, quotes, minus), ts_rank_cd.')
K.must('RRF', 'Sum of 1 / (60 + rank) per list, Cormack et al. 2009. FULL OUTER JOIN in SQL. No score scaling.')
K.must('Weighted', 'Min max normalise, alpha &times; meaning + (1 - alpha) &times; keyword, tune alpha on labelled data.')
K.must('Traps', 'Hyphenated codes split by the parser, AND semantics, too few candidates per list before fusing.')

T = K.topic(
    slug='rg-hybrid', topic='rg-hybrid', step=(1, 'Two kinds of search, together', 'rg-h1', 'Sparse vectors and hybrid search that combines keyword and meaning.', 'Hybrid search and ranking'),
    title='Hybrid search: keywords and meaning together', short='Hybrid search', badge='5.2', minutes=55,
    lead='Why keyword and vector search miss different things, how PostgreSQL full text search gives you the keyword half, and how to fuse both lists with reciprocal rank fusion or a tuned weighted sum, in one live SQL query.',
    desc='hybrid search, keyword and vector search, reciprocal rank fusion, RRF, weighted sum, alpha, min max normalisation, PostgreSQL full text search, tsvector, GIN, websearch_to_tsquery, ts_rank_cd, ParadeDB, Weaviate hybrid',
    summary='Keyword plus vector search, PostgreSQL full text search, RRF in SQL and tuned weighted fusion.',
    keywords=['hybrid search', 'RRF', 'full text search', 'tsvector', 'alpha'],
    recap='<p>Run both searches, fuse with RRF to start, and tune a weighted mix once you can measure.</p>',
    added='2026-12-07')
