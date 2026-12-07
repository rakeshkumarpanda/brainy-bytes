# Foundations 1.2: keyword search, TF-IDF and BM25. Checked against Robertson and Zaragoza 2009 (The Probabilistic
# Relevance Framework: BM25 and Beyond), Manning, Raghavan and Schutze (Introduction to Information Retrieval, 2008,
# chapters 1, 6 and 11), the Lucene BM25Similarity documentation (k1 1.2, b 0.75, idf ln(1 + (N - n + 0.5) / (n + 0.5))),
# Elastic's note that BM25 became the default similarity in Elasticsearch 5.0 (2016) and the PostgreSQL 19
# documentation for full text search (tsvector, tsquery, to_tsvector, websearch_to_tsquery, ts_rank, GIN indexes).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-keyword')
K = Kit()

K.code('index', r'''
# An inverted index: for every word, the list of pages that contain it
pages = [
    "refund policy refund within 7 days",
    "shipping takes 3 to 5 days",
    "return a damaged product for a refund",
]
index = {}
for page_id, text in enumerate(pages):
    for word in set(text.split()):
        index.setdefault(word, []).append(page_id)

print("refund ->", sorted(index["refund"]))
print("days   ->", sorted(index["days"]))
# Search for pages that have BOTH words: intersect the two lists
print("refund AND days ->", sorted(set(index["refund"]) & set(index["days"])))
''')

K.code('tfidf', r'''
# TF-IDF: a word counts more when it is frequent in this page but rare across all pages
import math

pages = ["cheap phone cheap price", "phone repair shop", "price list for laptops"]
N = len(pages)

def tf_idf(word, page):
    tf = page.split().count(word)
    df = sum(1 for p in pages if word in p.split())
    idf = math.log(N / df) if df else 0.0
    return tf * idf

for word in ["cheap", "phone", "price"]:
    print(word.ljust(6), [round(tf_idf(word, p), 3) for p in pages])
''')

K.code('bm25', r'''
# BM25 from scratch, with the Lucene IDF formula
import math

pages = ["refund policy refund within 7 days of delivery",
         "shipping to every state takes 3 to 5 days",
         "return a damaged product and get a full refund",
         "gift cards cannot be refunded"]
docs = [p.split() for p in pages]
N = len(docs)
avgdl = sum(len(d) for d in docs) / N

def idf(word):
    n = sum(1 for d in docs if word in d)
    return math.log((N - n + 0.5) / (n + 0.5) + 1)

def bm25(query, doc, k1=1.2, b=0.75):
    score = 0.0
    for word in query.split():
        f = doc.count(word)
        score += idf(word) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(doc) / avgdl))
    return score

query = "refund days"
for i, d in sorted(enumerate(docs), key=lambda x: -bm25(query, x[1])):
    print(f"page {i + 1}: {bm25(query, d):.3f}  {pages[i]}")
''')

K.code('sat', r'''
# Term frequency saturation: the 10th "refund" helps far less than the 1st (k1 = 1.2, b = 0)
k1 = 1.2
for f in [1, 2, 3, 5, 10, 50]:
    gain = f * (k1 + 1) / (f + k1)
    print(f"{f:3d} times -> {gain:.3f}")
print("Never more than k1 + 1 =", k1 + 1)
''')

BM_TS = '''// BM25 in TypeScript, the same formula search engines use
const pages: string[] = [
  "refund policy refund within 7 days of delivery",
  "shipping to every state takes 3 to 5 days",
  "return a damaged product and get a full refund",
];
const docs: string[][] = pages.map((p) => p.split(" "));
const N = docs.length;
const avgdl = docs.reduce((s, d) => s + d.length, 0) / N;

function idf(word: string): number {
  const n = docs.filter((d) => d.includes(word)).length;
  return Math.log((N - n + 0.5) / (n + 0.5) + 1);
}

function bm25(query: string, doc: string[], k1 = 1.2, b = 0.75): number {
  let score = 0;
  for (const w of query.split(" ")) {
    const f = doc.filter((x) => x === w).length;
    score += (idf(w) * f * (k1 + 1)) / (f + k1 * (1 - b + (b * doc.length) / avgdl));
  }
  return score;
}

docs.forEach((d, i) => console.log(`page ${i + 1}: ${bm25("refund days", d).toFixed(3)}`));'''

SETUP = '''
CREATE TABLE articles (id int PRIMARY KEY, title text, body text);
INSERT INTO articles VALUES
 (1, 'Refund policy', 'You can ask for a refund within 7 days of delivery. Refunds reach your bank in 5 working days.'),
 (2, 'Shipping times', 'We ship to every state in India. Delivery takes 3 to 5 days.'),
 (3, 'Returns', 'Return a damaged product and we will send a full refund or a replacement.'),
 (4, 'Gift cards', 'Gift cards cannot be refunded or returned.'),
 (5, 'Contact us', 'Our office is open Monday to Saturday from 9 am.');
'''

FTS = '''-- Full text search inside PostgreSQL: tsvector holds the words of a page, tsquery holds the search
SELECT to_tsvector('english', 'Refunds reach your bank in 5 working days');

SELECT websearch_to_tsquery('english', 'refund days');

-- @@ means "matches". ts_rank scores how well a page matches.
SELECT id, title,
       round(ts_rank(to_tsvector('english', title || ' ' || body),
                     websearch_to_tsquery('english', 'refund days'))::numeric, 4) AS rank
FROM articles
WHERE to_tsvector('english', title || ' ' || body) @@ websearch_to_tsquery('english', 'refund days')
ORDER BY rank DESC;'''

GIN = '''-- Store the tsvector in a generated column and index it with GIN, so search does not read every row
ALTER TABLE articles
  ADD COLUMN fts tsvector
  GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || body)) STORED;

CREATE INDEX articles_fts_idx ON articles USING gin (fts);

SELECT id, title FROM articles
WHERE fts @@ websearch_to_tsquery('english', 'refund OR return')
ORDER BY ts_rank(fts, websearch_to_tsquery('english', 'refund OR return')) DESC, id;

-- Stemming at work: "returned" and "returns" both become "return"
SELECT to_tsvector('english', 'returned returns returning');'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Keyword search: the first retriever', f'''
{talk('Before embeddings, every search engine matched words. You type “refund days” and the engine finds pages that contain those words, then sorts them so the best page comes first. This is called lexical or keyword search. It is still everywhere: in your email search, in online shops, in library catalogues and inside Elasticsearch. It is also half of the hybrid search that most serious RAG systems use today, because it is very good at exact things such as product codes, names, error messages and rare words. To understand RAG well you first need to understand how keyword search ranks pages.')}
{wwh('Keyword search finds documents that contain the words of a query and ranks them with a scoring formula such as TF-IDF or BM25.',
     'It is fast, cheap, explainable and excellent for exact terms such as order numbers, names and error codes, which embeddings often blur.',
     'Build an inverted index of word to pages once. At query time look up each word, collect matching pages and add up a score for each.')}
{scene('the index at the back of a textbook', '<p>A science textbook has an index at the back: “photosynthesis, pages 42, 57, 103”. You do not read the whole book to find photosynthesis. Search engines keep exactly this kind of index for every word in every page, which is why searching millions of pages takes milliseconds.</p>')}
''', kw=['keyword search', 'lexical search', 'full text search', 'exact match', 'search engine'])

K.lesson('index', 'The inverted index', f'''
{talk('An inverted index flips the usual view of a page. Instead of storing each page with its words, it stores each word with the list of pages that contain it. That list is called a posting list. To answer a search for two words, the engine fetches both posting lists and merges them. Before indexing, text is normalised: lower case, punctuation removed, very common words such as “the” often removed, and words reduced to a stem so that “refunds” and “refunded” both become “refund”. Elasticsearch, OpenSearch, Solr and Lucene, and the full text search inside PostgreSQL, all work this way.')}
{run('index')}
{steps('Text analysis before indexing', [
    '<b>Tokenise</b>: split text into words.',
    '<b>Normalise</b>: lower case, strip punctuation and accents.',
    '<b>Stop words</b>: optionally drop very common words such as the, is, of.',
    '<b>Stem or lemmatise</b>: refunds, refunded, refunding become refund.'])}
{note('The same analysis must run on the documents and on the query. If documents are stemmed and queries are not, “refunds” will never match.', 'warn')}
''', kw=['inverted index', 'posting list', 'tokenise', 'stemming', 'stop words', 'normalisation', 'Lucene'])

K.lesson('tfidf', 'TF-IDF: frequent here, rare elsewhere', f'''
{talk('Counting shared words is a start, but not every word is equally useful. The word “phone” on a phone shop website appears on every page, so it tells you almost nothing. A rare word like “warranty” is a strong clue. TF-IDF captures both ideas. Term frequency, TF, says how often the word appears in this page. Inverse document frequency, IDF, is large for rare words and small for common ones. Multiply them and you get a weight for every word in every page. Karen Spärck Jones described IDF in 1972, and it is still inside every modern ranking formula.')}
{fxs(fx('Term frequency', 'tf(t, d) = number of times word t appears in page d', 'Repeated words count more.'),
     fx('Inverse document frequency', 'idf(t) = log( N / df(t) )', 'N pages in total, df(t) pages that contain t. A word in every page gets log(1) = 0.', key=True),
     fx('TF-IDF weight', 'w(t, d) = tf(t, d) &times; idf(t)', 'High when a word is common here and rare elsewhere.'))}
{run('tfidf')}
''', kw=['TF-IDF', 'term frequency', 'inverse document frequency', 'Sparck Jones', 'weighting'])

K.lesson('bm25', 'BM25: the ranking formula behind search engines', f'''
{talk('BM25 improves TF-IDF in two clever ways. First, saturation. The tenth time a page says “refund” should not count ten times as much as the first. BM25 lets repeats help less and less, controlled by a setting called k1. Second, length normalisation. A long page naturally contains more words, so it should not win just for being long. The setting b controls how much long pages are damped. BM25 came from the Okapi system at City University London in the 1990s, built by Stephen Robertson and colleagues. Lucene uses k1 of 1.2 and b of 0.75 by default, and Elasticsearch made BM25 its default ranking in version 5.0 in 2016. Play with k1 and b in the animation.')}
{viz('rgbm25')}
{fx('BM25 score of a page for a query', 'score(D, Q) = &Sigma;<sub>t in Q</sub> idf(t) &times; f(t, D) (k1 + 1) / ( f(t, D) + k1 (1 &minus; b + b &times; |D| / avgdl) )', 'f is how often t appears in D, |D| is the page length, avgdl the average page length. Lucene IDF: ln(1 + (N &minus; n + 0.5) / (n + 0.5)).', key=True)}
{run('bm25')}
{run('sat')}
{ts('bm25.ts', BM_TS, {10: 'IDF: rare words get a larger weight.', 15: 'k1 and b have the Lucene defaults.', 18: 'How often the word appears in this page.', 19: 'The BM25 formula, word by word.'})}
''', kw=['BM25', 'Okapi', 'k1', 'b', 'saturation', 'length normalisation', 'Robertson', 'Lucene', 'Elasticsearch'])

K.lesson('postgres', 'Full text search in PostgreSQL', f'''
{talk('You do not need a separate search engine to try keyword search. PostgreSQL has full text search built in. A tsvector is a sorted list of normalised words with their positions. A tsquery is a search with AND, OR and NOT. The match operator, two at signs, says whether a page matches, and ts_rank gives a score. The function websearch_to_tsquery accepts the kind of text people type into a search box. The examples below run in real PostgreSQL inside your browser. Press Step to run one statement at a time. This matters for RAG because later you will combine this keyword score with pgvector’s vector score in one SQL query.')}
{pg('Keyword search over a help centre', FTS, {2: 'Stemming turns Refunds into refund and drops filler words like your and in.', 4: 'The search box text becomes refund AND day.', 7: 'ts_rank gives a relevance score. It is not BM25, but similar in spirit.', 10: 'Only pages that match the query are returned.'}, setup_sql=SETUP)}
{pg('Index it with GIN', GIN, {2: 'A generated column keeps the tsvector in sync with title and body.', 6: 'GIN is an inverted index, exactly the idea of lesson 2.', 9: 'OR finds pages with either word.'}, setup_sql=SETUP)}
{note('ts_rank is not BM25. It uses term frequency and optional weights but no IDF across the table. If you need true BM25 inside PostgreSQL, extensions such as pg_search (ParadeDB) and VectorChord-bm25 add it. Check that your cloud provider supports the extension before relying on it.', 'tip')}
{pglab('Find the shipping page', 'Write a query that returns the <b>id and title</b> of every article that matches the search text <code>delivery days</code>, using <code>websearch_to_tsquery</code> on title and body, ordered by id.',
       "SELECT id, title FROM articles\nORDER BY id;", """SELECT id, title FROM articles
WHERE to_tsvector('english', title || ' ' || body) @@ websearch_to_tsquery('english', 'delivery days')
ORDER BY id;""", setup_sql=SETUP, hint='Add a WHERE clause with the @@ match operator.')}
''', kw=['PostgreSQL full text search', 'tsvector', 'tsquery', 'websearch_to_tsquery', 'ts_rank', 'GIN index', 'generated column'])

K.lesson('limits', 'What keyword search cannot do', f'''
{talk('Keyword search has a famous weakness called the vocabulary mismatch problem. A customer asks “how do I get my money back” and the right page is titled “refund policy”. Not one word is shared, so BM25 gives it a score of zero. Synonyms, other languages, spelling mistakes and paraphrases all cause the same failure. Embeddings, the subject of the next chapter, fix this by comparing meanings instead of words. But embeddings have their own weakness: they can blur exact things like the product code “XR-2210” or a person’s name. That is why the best systems use both, which you will build in the Hybrid search section.')}
{versus('Keyword search against vector search', ['', 'Keyword (BM25)', 'Vector (embeddings)'], [
    ['Matches', 'The same words', 'Similar meaning'],
    ['Great at', 'Codes, names, rare terms, exact phrases', 'Paraphrases, synonyms, questions in plain words'],
    ['Weak at', 'Synonyms and other languages', 'Exact identifiers and rare jargon'],
    ['Explainable', 'Yes, you can see which words matched', 'Harder, it is a distance between vectors'],
    ['Needs a model', 'No', 'Yes, an embedding model']],
    'Use both. Hybrid search combines their strengths.')}
{see('sql', 'sql-select', 'SELECT in the SQL subject', 'New to SELECT, WHERE and ORDER BY? The SQL subject starts here.')}
''', kw=['vocabulary mismatch', 'synonyms', 'paraphrase', 'exact match', 'keyword vs vector', 'hybrid'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('At the start, keyword search is just counting shared words. With practice you learn the text analysis pipeline and why stemming matters. Professionals tune BM25 settings and field weights, for example making a title match count more than a body match. Experts design analyzers for many languages, handle phrase and proximity queries, and build learned sparse models such as SPLADE, which you meet later in this subject.')}
{ladder(
    '<p>An index at the back of the book: word to pages. More shared words means a better page.</p>',
    '<p>Inverted index, stemming, TF-IDF and BM25 with k1 and b. PostgreSQL tsvector and GIN.</p>',
    '<p>Field boosts, phrase and proximity search, language analyzers, BM25 in Elasticsearch, OpenSearch or ParadeDB.</p>',
    '<p>Learned sparse retrieval (SPLADE), query likelihood models, tuning on relevance judgements with nDCG.</p>')}
{grow('Explain an inverted index.', 'Compute BM25 by hand and in SQL.', 'Tune lexical search as half of a hybrid system.')}
{lab('BM25 on your own notes', 'Copy 15 short paragraphs from your notes into a Python list. Use the bm25 program above to search them with five queries. Then try a query that uses a synonym of a word in the notes and see BM25 fail. Keep this list, you will reuse it with embeddings in the next chapter.')}
''', kw=['beginner', 'expert', 'field boost', 'phrase search', 'SPLADE'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Inverted index</b>: word to posting list of pages. Same text analysis for documents and queries.',
    '<b>TF-IDF</b>: frequent in this page times rare across pages.',
    '<b>BM25</b>: TF-IDF with saturation (k1, default 1.2) and length normalisation (b, default 0.75). Default in Lucene and Elasticsearch.',
    '<b>PostgreSQL</b>: tsvector, tsquery, @@, ts_rank and a GIN index.',
    '<b>Limit</b>: vocabulary mismatch. Embeddings fix it, hybrid search combines both.'],
    'Foundations 1.3: embeddings, turning meaning into numbers.')}
{files('Two tasks: build an inverted index, and compute an IDF weight.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An inverted index maps', ['Pages to colours', 'Each word to the pages that contain it', 'Users to passwords', 'Vectors to images'], 1, 'Like a book index.', 'Called a posting list per word.')
K.quiz('e', 'Which word gets the highest IDF?', ['A word in every page', 'A word in half the pages', 'A word in one page', 'A word in no page'], 2, 'Rare words.', 'Rare words are better clues. A word in no page cannot match at all.')
K.quiz('e', 'Stemming turns “refunded” into', ['refunded', 'refund', 'fund', 'money'], 1, 'Root form.', 'So refunds, refunded and refund all match.')
K.quiz('m', 'In BM25, what does k1 control?', ['Page length damping', 'How quickly repeated words stop adding score', 'The number of results', 'The language'], 1, 'Saturation.', 'Higher k1 lets repeats keep helping longer.')
K.quiz('m', 'In BM25, b = 0 means', ['Long pages are fully damped', 'Page length is ignored', 'No results', 'Only titles count'], 1, 'No length normalisation.', 'b = 1 gives full normalisation.')
K.quiz('m', 'Which PostgreSQL operator checks if a tsvector matches a tsquery?', ['<=>', '@@', '->', '||'], 1, 'Two at signs.', '<=> is pgvector cosine distance, not text match.')
K.quiz('m', 'Which index type speeds up PostgreSQL full text search?', ['B-tree on the text', 'GIN on the tsvector', 'HNSW', 'Hash'], 1, 'Inverted.', 'GIN stores word to rows.')
K.quiz('h', 'A user searches “money back” and the right page says “refund policy”. BM25 score?', ['High', 'Zero, no shared words', 'Negative', 'Same as any page'], 1, 'Vocabulary mismatch.', 'This is why embeddings are needed.')
K.quiz('h', 'Which query is keyword search better at than embeddings?', ['How do I get my money back', 'Error code XR-2210', 'Tell me about holidays', 'Something like a cheap phone'], 1, 'Exact identifiers.', 'Embeddings can blur codes.')
K.quiz('h', 'Who developed BM25?', ['Robertson and colleagues at City University London (Okapi)', 'Google Brain', 'Malkov and Yashunin', 'Lewis et al.'], 0, 'Okapi.', 'Described fully by Robertson and Zaragoza in 2009.')
K.quiz('x', 'Interview: why do strong RAG systems still use BM25 when they have embeddings?', ['They do not', 'BM25 is cheap and catches exact terms, names and codes that embeddings blur, so combining both (hybrid) raises recall', 'Embeddings are illegal', 'BM25 is always better'], 1, 'Complementary errors.', 'Hybrid search is standard in production RAG.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'There are 100 pages and the word “refund” appears in 10 of them. What is idf = log10(N / df)?', '1', 'N / df then log base 10.', ['100 / 10 = 10.', 'log10(10).', eq('idf = 1')], check=1)
K.calc('e', 'A page says “cheap” 3 times and its IDF is 0.4. TF-IDF weight?', '1.2', 'Multiply.', ['tf = 3.', 'idf = 0.4.', eq('3 &times; 0.4 = 1.2')], check=1.2, tol=1e-9)
K.calc('m', 'Lucene IDF for N = 4 pages and n = 1 page with the word: ln(1 + (N &minus; n + 0.5) / (n + 0.5)). Give 3 decimals.', '1.204', 'Inside the log first.', ['(4 &minus; 1 + 0.5) / (1 + 0.5) = 3.5 / 1.5 = 2.333.', '1 + 2.333 = 3.333.', eq('ln(3.333) = 1.204')], check=1.204, tol=0.001)
K.calc('m', 'BM25 saturation with b = 0: gain = f(k1 + 1) / (f + k1). With k1 = 1.2 and f = 2, give 3 decimals.', '1.375', 'Plug in.', ['Top: 2 &times; 2.2 = 4.4.', 'Bottom: 2 + 1.2 = 3.2.', eq('4.4 / 3.2 = 1.375')], check=1.375)
K.calc('h', 'With k1 = 1.2, what is the most a single word can ever add per unit of IDF, as f grows very large?', '2.2', 'Limit of f(k1+1)/(f+k1).', ['As f grows, f / (f + k1) approaches 1.', 'So the gain approaches k1 + 1.', eq('1.2 + 1 = 2.2')], check=2.2)
K.calc('h', 'Length factor 1 &minus; b + b &times; |D| / avgdl with b = 0.75, a page of 20 words and avgdl = 10?', '1.75', 'Plug in.', ['|D| / avgdl = 2.', '0.75 &times; 2 = 1.5.', eq('1 &minus; 0.75 + 1.5 = 1.75')], check=1.75)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('inv', 'e', 'Build an inverted index',
         '<p>Write <code>inverted(pages)</code>. pages is a list of strings. Lower case each page and split on spaces. Return a dict that maps each word to a sorted list of the page numbers (starting at 0) that contain it, with no repeats.</p>',
         '''
def inverted(pages):
    # your code here
    pass
''', [('inverted(["a b", "b c"])', {'a': [0], 'b': [0, 1], 'c': [1]}), ('inverted(["Refund refund"])', {'refund': [0]}), ('inverted([])', {})],
         '''
def inverted(pages):
    index = {}
    for i, page in enumerate(pages):
        for w in set(page.lower().split()):
            index.setdefault(w, []).append(i)
    return {w: sorted(ids) for w, ids in index.items()}
''', 'Loop over pages with enumerate and use a set of words per page.', '<p>This is the core data structure of Lucene and PostgreSQL GIN.</p>')
K.assign('idf', 'm', 'Lucene IDF',
         '<p>Write <code>lucene_idf(n_docs, df)</code> that returns ln(1 + (n_docs &minus; df + 0.5) / (df + 0.5)) rounded to 4 decimals. Use math.log.</p>',
         '''
import math

def lucene_idf(n_docs, df):
    # your code here
    pass
''', [('lucene_idf(4, 1)', 1.204), ('lucene_idf(10, 10)', 0.0465), ('lucene_idf(1000, 1)', 6.5033)],
         '''
import math

def lucene_idf(n_docs, df):
    return round(math.log(1 + (n_docs - df + 0.5) / (df + 0.5)), 4)
''', 'Follow the formula exactly, then round.', '<p>The + 1 inside the log keeps IDF positive even for very common words.</p>')

K.must('Inverted index', 'Word to posting list. Same analysis (tokenise, lower case, stop words, stemming) for documents and queries.')
K.must('TF-IDF', 'tf &times; log(N / df). Spärck Jones 1972 introduced IDF.')
K.must('BM25', 'Sum over query words of idf &times; f(k1+1) / (f + k1(1 &minus; b + b|D|/avgdl)). k1 1.2, b 0.75 in Lucene. Okapi, Robertson.')
K.must('PostgreSQL FTS', 'to_tsvector, websearch_to_tsquery, @@, ts_rank (not BM25), GIN index on a generated tsvector column.')
K.must('Limits', 'Vocabulary mismatch: no shared words, no match. Great for codes and names. Combine with vectors in hybrid search.')

T = K.topic(
    slug='rg-keyword', topic='rg-keyword', step=(1, 'Why retrieval', 'rg-f1', 'What RAG is, how classic keyword search ranks pages, and why it still matters.', 'Foundations'),
    title='Keyword search: inverted indexes, TF-IDF and BM25', short='Keyword search and BM25', badge='1.2', minutes=55,
    lead='How search engines find pages by words: the inverted index, text analysis, TF-IDF, the BM25 formula you can tune in an animation, full text search running in PostgreSQL in your browser, and why keyword search alone is not enough.',
    desc='keyword search, lexical search, inverted index, posting list, stemming, stop words, TF-IDF, IDF, BM25, k1, b, Okapi, Lucene, Elasticsearch, PostgreSQL full text search, tsvector, tsquery, ts_rank, GIN, vocabulary mismatch',
    summary='Inverted indexes, TF-IDF, BM25 with k1 and b, PostgreSQL full text search, and the vocabulary mismatch problem.',
    keywords=['BM25', 'TF-IDF', 'inverted index', 'full text search', 'tsvector'],
    recap='<p>Index every word once, weight rare words more, damp repeats and long pages, and remember that words are not meanings.</p>',
    added='2026-12-07')
