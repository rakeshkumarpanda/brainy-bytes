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
<h3>The page at the back of the book</h3>
<p>Take any science textbook and open it at the very end. There is a list of words in alphabetical order, and after each word stand a few numbers. &ldquo;Photosynthesis, 42, 57, 103.&rdquo; Somebody prepared this list once, before the book was printed. Since then thousands of readers have found photosynthesis in five seconds, without reading the other 300 pages.</p>
<p>Keyword search is this list, made by a program, for every word in every document. You type two words, the program looks them up, collects the pages behind them and sorts these pages so that the best one stands on top. It is also called lexical search, from the Greek word for word, because it compares words as they are written and knows nothing about what they mean.</p>
{scene('the index at the back of a textbook', '<p>A science textbook has an index at the back: “photosynthesis, pages 42, 57, 103”. You do not read the whole book to find photosynthesis. Search engines keep exactly this kind of index for every word in every page, which is why searching millions of pages takes milliseconds.</p>')}
<h3>Two jobs that are easy to confuse</h3>
<p>A search has two parts, and it is worth keeping them apart from the beginning.</p>
<p>The first part is finding. Which pages contain the words at all. For this part the answer is yes or no.</p>
<p>The second part is ranking. If 4,000 pages contain the word refund, nobody will read 4,000 pages. So each of them needs a number that says how well it fits, and the page with the highest number comes first. This number is called the score. Finding is solved by a clever way of storing words, which is the subject of the next lesson. Ranking is solved by a formula, and the rest of the chapter builds that formula from nothing.</p>
<h3>Why an old method matters for a new one</h3>
<p>You may wonder why a subject about vectors and language models starts with a technique from the 1970s. There are three good reasons.</p>
<p>The first is that it still wins in many cases. Suppose a customer writes &ldquo;error E-4471 on my washing machine&rdquo;. The right page is the one that contains exactly E-4471. A search by letters finds it with certainty. A search by meaning knows that the text is about a washing machine with some error, and it happily returns the page for E-4417, because both codes mean nearly the same to it. The same is true for names, order numbers and rare technical terms.</p>
<p>The second reason is that it can be explained. If a page appears at the top, you can point to the words that brought it there. If it is missing, you can see which word was missing. With vectors all you can say is that two lists of numbers were close.</p>
<p>The third reason is that good RAG systems use both. They run a keyword search and a vector search next to each other and join the results. That is called hybrid search, and you will build it later in this subject. You can only join two rankings sensibly if you understand what each of the scores says.</p>
{wwh('Keyword search finds documents that contain the words of a query and ranks them with a scoring formula such as TF-IDF or BM25.',
     'It is fast, cheap, explainable and excellent for exact terms such as order numbers, names and error codes, which embeddings often blur.',
     'Build an inverted index of word to pages once. At query time look up each word, collect matching pages and add up a score for each.')}
<h3>What it costs</h3>
<p>A keyword index needs no model and no graphics card. It is built once by reading each document, and it takes up space that is often smaller than the texts themselves. A question is answered in a few milliseconds, also with millions of pages. That makes it the cheapest retriever you can have, and the fair opponent for every more expensive one. If a new vector search does not beat the keyword search on your own questions, then you have not gained anything yet.</p>
''', kw=['keyword search', 'lexical search', 'full text search', 'exact match', 'search engine'])

K.lesson('index', 'The inverted index', f'''
<h3>Turning the pages around</h3>
<p>A document is stored the natural way: here is page 1, and it contains these words. For reading this is perfect. For searching it is the wrong way round. To find all pages with the word refund you would have to open each page and look. With 10 pages this is nothing. With 10 million pages of 500 words each it means comparing 5 billion words for a single question.</p>
<p>So we turn it around. We do not ask which words a page has. We ask which pages a word has. The result is called an inverted index, and &ldquo;inverted&rdquo; means nothing more than this change of direction. For each word it holds the list of pages where the word occurs. That list is called a posting list.</p>
<h3>Building one by hand</h3>
<p>Take three very short pages. Page 0 says &ldquo;refund policy refund within 7 days&rdquo;. Page 1 says &ldquo;shipping takes 3 to 5 days&rdquo;. Page 2 says &ldquo;return a damaged product for a refund&rdquo;.</p>
<p>Go through page 0 and write its number behind each of its words: refund gets 0, policy gets 0, within, 7 and days get 0 too. The second refund on the same page adds nothing, since page 0 is already on that list. Then page 1: shipping gets 1, and days, which has 0 already, now has 0 and 1. Then page 2: refund now has 0 and 2.</p>
<p>To find pages about refund days, you look up two lists. Refund has 0 and 2. Days has 0 and 1. You want both words, so you keep only the numbers that stand on both lists. That is page 0. You never read a page again. You only compared two short lists of numbers.</p>
<p>The program does exactly these steps.</p>
{run('index')}
<p>The first two lines of the output are the two posting lists that we wrote by hand, and the third line is what they have in common. Note that the program counts pages from 0, as Python does. If you replace the sign & by the sign | in the last line, you get all pages with at least one of the words, and the answer becomes 0, 1 and 2.</p>
<p>Now think about the size. If a word appears on 2,000 of 10 million pages, its list has 2,000 numbers, and the other 9,998,000 pages are never touched. Because the lists are sorted, two of them can be compared by walking through both at the same time, like two people who read their sorted name lists aloud and stop when they say the same name. This is why search in huge collections takes milliseconds.</p>
<h3>Why the words must be cleaned first</h3>
<p>Our small program has a fault that you will notice as soon as you use real text. The word &ldquo;Refund&rdquo; with a capital letter would get its own list, &ldquo;refund.&rdquo; with a full stop another one, and &ldquo;refunds&rdquo; a third one. A person who searches for refund would miss two of them.</p>
<p>So the text goes through a small production line before it is stored. The whole line is called text analysis. First the text is cut into words, which is called tokenising. Then the words are normalised: everything becomes lower case, and full stops, commas and accents are removed. Often very frequent words such as the, is and of are left out. They are called stop words, and they appear on nearly every page, so their lists would be long and useless. At the end each word is reduced to its stem, the part that stays the same. Refunds, refunded and refunding all become refund. This last step is called stemming.</p>
{steps('Text analysis before indexing', [
    '<b>Tokenise</b>: split text into words.',
    '<b>Normalise</b>: lower case, strip punctuation and accents.',
    '<b>Stop words</b>: optionally drop very common words such as the, is, of.',
    '<b>Stem or lemmatise</b>: refunds, refunded, refunding become refund.'])}
<p>A stemmer works with simple rules about word endings, and it makes mistakes. Some English stemmers turn both &ldquo;university&rdquo; and &ldquo;universe&rdquo; into &ldquo;univers&rdquo;, and then a search for one finds the other. A lemmatiser is more careful and uses a dictionary, so that &ldquo;better&rdquo; becomes &ldquo;good&rdquo;. It is slower. For most help centres and manuals the simple stemmer is good enough.</p>
<h3>The mistake that makes everything vanish</h3>
<p>There is one rule that you must never break. The question has to pass through exactly the same line as the documents. If the documents were stemmed, the index contains refund and does not contain refunds. If the question is not stemmed, the program looks up refunds, finds no list and returns nothing, although there are 2,000 matching pages.</p>
<p>In practice this happens after a change. Somebody improves the text analysis for new documents, and the old index was built with the old rules. Half of the searches suddenly return nothing. The remedy is to rebuild the index each time the analysis changes, and to keep both settings in one place so that they cannot drift apart.</p>
{note('The same analysis must run on the documents and on the query. If documents are stemmed and queries are not, “refunds” will never match.', 'warn')}
<p>The programs that you will meet in companies work in this way. Lucene is the library that does the actual work, and Elasticsearch, OpenSearch and Solr are servers built around it. The search inside PostgreSQL, which you will use in a few minutes, follows the same idea.</p>
''', kw=['inverted index', 'posting list', 'tokenise', 'stemming', 'stop words', 'normalisation', 'Lucene'])

K.lesson('tfidf', 'TF-IDF: frequent here, rare elsewhere', f'''
<h3>Which word is the better clue</h3>
<p>A detective hears two descriptions of the same person. The first witness says &ldquo;they wore shoes&rdquo;. The second says &ldquo;they wore one red and one green shoe&rdquo;. The first sentence is true for nearly everyone in the city. The second one leads to one person. Both are facts, but they are not worth the same.</p>
<p>Words are like this too. Imagine the website of a phone shop with 1,000 pages. The word phone stands on almost all of them, so it says next to nothing about which page you want. The word warranty stands on 12 pages. If your question contains both, warranty should decide.</p>
<p>Counting shared words, as we did in the last chapter, treats both words as equal. We need a weight for each word.</p>
<h3>First idea: how often does it appear here</h3>
<p>A page that says refund five times is probably about refunds. A page that says it once, in the last sentence, probably is not. So the first ingredient is a simple count: how often does the word appear on this page. It is called the term frequency, TF. A term is simply a word in the index.</p>
<p>Alone, this number is not enough. On a page of the phone shop the word phone may appear 20 times and the word warranty twice. By count, phone would win, and we just agreed that it is the weaker clue.</p>
<h3>Second idea: how rare is it everywhere</h3>
<p>So we also count on how many pages the word appears at all. This is the document frequency, DF. A high number means a common word and a weak clue. We want a weight that is large when DF is small, so we divide the number of all pages, N, by DF.</p>
<p>For warranty that gives 1,000 ÷ 12, which is about 83. For phone, on 980 pages, it gives about 1.02. The order is right, but the distances are extreme. Is warranty really 80 times as important as phone. A word on a single page would even count a thousand times. So we take the logarithm, which makes big differences smaller: ln(83.3) is 4.42 and ln(1.02) is 0.02. This number is the inverse document frequency, IDF. The British computer scientist Karen Sp&auml;rck Jones described it in 1972, and it is still part of nearly every ranking formula.</p>
<p>There is an elegant detail in the logarithm. If a word stands on every page, then N ÷ DF is 1, and ln(1) is exactly 0. A word that everyone uses gets no weight at all. Nobody has to write a list of unimportant words. The formula finds them.</p>
<h3>Together</h3>
<p>Now we multiply. The weight of a word on a page is its frequency here times its rarity everywhere. It is large only if both are large. A common word that appears often gets little, because its rarity is near zero. A rare word that does not appear on this page gets nothing, because its count is zero.</p>
{fxs(fx('Term frequency', 'tf(t, d) = number of times word t appears in page d', 'Repeated words count more.'),
     fx('Inverse document frequency', 'idf(t) = log( N / df(t) )', 'N pages in total, df(t) pages that contain t. A word in every page gets log(1) = 0.', key=True),
     fx('TF-IDF weight', 'w(t, d) = tf(t, d) &times; idf(t)', 'High when a word is common here and rare elsewhere.'))}
<h3>Three pages, worked out by hand</h3>
<p>Take three pages: &ldquo;cheap phone cheap price&rdquo;, &ldquo;phone repair shop&rdquo; and &ldquo;price list for laptops&rdquo;. So N is 3.</p>
<p>The word cheap is on one page, so its IDF is ln(3 ÷ 1) = 1.099. On page one it appears twice, so its weight there is 2 × 1.099 = 2.197. The word phone is on two pages, so its IDF is ln(3 ÷ 2) = 0.405. It appears once on page one and once on page two, and gets 0.405 on both. The word price is also on two pages and gets 0.405 on the first and the third.</p>
<p>The program prints one line per word with the three weights.</p>
{run('tfidf')}
<p>The numbers match our calculation. Look at the first line. For somebody who searches &ldquo;cheap phone&rdquo;, the word cheap contributes more than five times as much as the word phone to page one. There are two reasons: it is there twice, and no other page has it. The zeros matter as well. Page three contains neither of the two words, so its sum is 0 and it will not be shown at all.</p>
<p>Add a fourth page that also contains cheap, and run it again. You will see the first number drop from 2.197 to 1.386, although page one did not change. The weight of a word depends on the whole collection. This is the reason why scores from two different collections must not be compared with each other.</p>
<h3>What still bothers us</h3>
<p>Two things are not good yet. A page that repeats refund 50 times gets 50 times the weight of a page with one mention. Is it really 50 times as relevant, or was somebody just trying to be found. And a page with 5,000 words will contain every word more often than a page with 100 words, simply because it is long. Both faults are repaired in the next lesson, and the result is the formula that search engines use today.</p>
''', kw=['TF-IDF', 'term frequency', 'inverse document frequency', 'Sparck Jones', 'weighting'])

K.lesson('bm25', 'BM25: the ranking formula behind search engines', f'''
<h3>The tenth glass of water</h3>
<p>You come home on a hot day and you are very thirsty. The first glass of water is wonderful. The second is still good. By the tenth you do not want any more. Each glass is the same, and yet each one brings less than the one before.</p>
<p>Mentions of a word should count in the same way. When a page says refund once, we learn a lot: it has something to do with refunds. The second mention strengthens this. If it says the word for the fiftieth time, we learn nothing new. The simple formula from the last lesson gives the fiftieth mention the same value as the first. BM25 does not.</p>
<p>BM25 stands for Best Match number 25. It was one in a row of formulas that Stephen Robertson, Karen Sp&auml;rck Jones and their colleagues tried out in the 1980s and 1990s, and which they used in a search system called Okapi at City University in London. Number 25 worked so well that it is still the standard. It keeps the IDF from the last lesson and changes two things.</p>
<h3>First change: repeats bring less and less</h3>
<p>Instead of the plain count f we use f × (k1 + 1) ÷ (f + k1). The number k1 is a setting, and 1.2 is the usual value. Let us see what happens. For one mention we get 1 × 2.2 ÷ 2.2 = 1. For two mentions it is 2 × 2.2 ÷ 3.2 = 1.375. For ten it is 10 × 2.2 ÷ 11.2 = 1.964. The count grew from 1 to 10, and the value has not even doubled.</p>
<p>The program continues the row.</p>
{run('sat')}
<p>Compare the last two lines. Going from 10 to 50 mentions adds less than 0.2. The value can never pass k1 + 1 = 2.2, no matter how often a page repeats the word. This behaviour is called saturation. It also protects against a trick from the early days of the web, when people wrote the same word a hundred times in white letters on a white background in order to be found first.</p>
<p>With k1 you decide how fast the saturation comes. If you set it to 0, it only matters whether the word is there at all. With a large value the formula comes close to simple counting again.</p>
<h3>Second change: long pages must not win by length alone</h3>
<p>A page of 5,000 words mentions refund three times, in passing. A page of 60 words mentions it twice and is about nothing else. The short one is the better answer, but the long one has the higher count.</p>
<p>So BM25 compares the length of the page with the average length of all pages. Is the page longer than average, then a mention counts a little less. Is it shorter, it counts a little more. The setting b says how strongly this works. With b = 0 the length is ignored. With b = 1 it is taken fully into account. The usual value is 0.75.</p>
{fx('BM25 score of a page for a query', 'score(D, Q) = &Sigma;<sub>t in Q</sub> idf(t) &times; f(t, D) (k1 + 1) / ( f(t, D) + k1 (1 &minus; b + b &times; |D| / avgdl) )', 'f is how often t appears in D, |D| is the page length, avgdl the average page length. Lucene IDF: ln(1 + (N &minus; n + 0.5) / (n + 0.5)).', key=True)}
<p>The formula looks frightening, but you know all its parts already. In front stands the IDF, the rarity of the word. In the middle is the count f with its saturation. The bracket with b is the comparison of lengths: |D| is the length of this page, and avgdl is the average length. The big sign in front only says that we do this for every word of the question and add up the results. The IDF here has a few extra halves in it. They keep the number positive and sensible when a word is on very many pages.</p>
<h3>See the score grow word by word</h3>
<p>In the animation the question is &ldquo;refund days&rdquo; and there are five pages. First it works out how rare each word is. Then it goes through the pages and adds up the points. Before you start, guess which page will come second.</p>
{viz('rgbm25')}
<p>Page 1 wins with 1.65, because it is the only one with both words, and it has refund twice. The interesting part is steps 6 to 8, where three pages each have the word days exactly once. They get 0.50, 0.47 and 0.62. The word is the same and the count is the same. Only the length is different: the page with 4 words gets the most, and the page with 8 words gets the least.</p>
<p>Now set b to 0 and play it again. The three values become equal. Then set b back, and change k1 to 0. The second mention of refund on page 1 no longer brings anything.</p>
<h3>The same calculation in code</h3>
<p>The program has four pages and the same question. Before you read the output, look at the last page, &ldquo;gift cards cannot be refunded&rdquo;. It is clearly about refunds. Try to say what score it will get.</p>
{run('bm25')}
<p>Page 1 comes first with 1.629. We can check this by hand. There are 4 pages, and refund is on 2 of them, so its IDF is ln((4 − 2 + 0.5) ÷ (2 + 0.5) + 1) = ln(2) = 0.693. The same holds for days. Page 1 has 8 words and the average is 7.75. For refund with two mentions we get 0.944, for days with one mention 0.684, and together that is 1.629.</p>
<p>Pages 2 and 3 are equal with 0.650. Each has one of the two words once, both words are equally rare, and both pages have 9 words. For BM25 they are equally good, and the order between them is only the order in which they were stored.</p>
<p>Page 4 gets 0. The word there is refunded and not refund, and this program does no stemming. That is the lesson about text analysis once more, now with a visible result: a page that would help the customer stands at the very end because of two letters.</p>
{ts('bm25.ts', BM_TS, {10: 'IDF: rare words get a larger weight.', 15: 'k1 and b have the Lucene defaults.', 18: 'How often the word appears in this page.', 19: 'The BM25 formula, word by word.'})}
<h3>Living with the scores</h3>
<p>The TypeScript version has three pages instead of four, so its scores are different, although the formula is the same. This confirms what we saw earlier. A BM25 score has no fixed scale. A 7 can be excellent in one collection and poor in another, and the same page gets a different number tomorrow, when new pages have been added. So a rule like &ldquo;show only results above 5&rdquo; does not work well. What you can rely on is the order.</p>
<p>In practice you rarely need to change k1 and b. Lucene uses 1.2 and 0.75, and Elasticsearch made BM25 its standard in version 5.0 in 2016 with the same values. Larger gains usually come from something else: from better text analysis, or from counting a word in the title more than the same word in the text.</p>
''', kw=['BM25', 'Okapi', 'k1', 'b', 'saturation', 'length normalisation', 'Robertson', 'Lucene', 'Elasticsearch'])

K.lesson('postgres', 'Full text search in PostgreSQL', f'''
<h3>A search engine you may already have</h3>
<p>Many teams hear &ldquo;search&rdquo; and immediately plan a new server. A new server has to be paid, watched and kept up to date, and the documents have to be copied to it all the time. If your texts already live in PostgreSQL, you have a keyword search without any of this. It has been part of the database for many years, it is called full text search, and it is built from the same parts as the ones you have just learned.</p>
<p>This is also the reason why we use it here. Later in this subject PostgreSQL will store the vectors too. Then one single query can use both scores, and the two searches always see the same data.</p>
<h3>Two new types and one new sign</h3>
<p>The first type is the <code>tsvector</code>. It is a page after text analysis: a sorted list of stems, each with the positions where it stood. The second type is the <code>tsquery</code>. It is a question after text analysis, with the words connected by and, or and not. The sign <code>@@</code> between them asks whether the page fits the question, and the answer is true or false.</p>
<p>You do not write a tsquery by hand. The function <code>websearch_to_tsquery</code> takes the text as people type it into a search box, including quotation marks for exact phrases and a minus for words that must not appear.</p>
<p>In the next example there are five articles of a small help centre. Run the statements one at a time.</p>
{pg('Keyword search over a help centre', FTS, {2: 'Stemming turns Refunds into refund and drops filler words like your and in.', 4: 'The search box text becomes refund AND day.', 7: 'ts_rank gives a relevance score. It is not BM25, but similar in spirit.', 10: 'Only pages that match the query are returned.'}, setup_sql=SETUP)}
<p>In the first statement the sentence was &ldquo;Refunds reach your bank in 5 working days&rdquo;, and the result shows what remained. Refunds became refund, working became work and days became day. The words your and in are gone, because they are stop words. The numbers after the colons are positions, so refund:1 means that it was the first word. The positions are kept because they allow the search for a phrase, where the words must stand next to each other.</p>
<p>The second statement shows the question after the same treatment. &ldquo;Refund days&rdquo; became refund and day, connected by the sign for and. Both sides were stemmed by the same rules, so they can meet.</p>
<p>The third statement is the real search. Of the five articles only one contains both words, the refund policy, and it comes back with a rank of 0.2897. Do not try to compare this number with our BM25 scores. PostgreSQL uses its own formula, and we come to that at the end of the lesson.</p>
<h3>Making it fast</h3>
<p>That query has a hidden weakness. For every question the database works out the tsvector of every article again. With five articles you do not notice it. With a million you wait for minutes.</p>
<p>Two changes solve this. We store the tsvector in a column of its own, and we let the database fill it. Such a column is called a generated column, and it is brought up to date by itself each time the title or the text changes. Then we create an index of the type GIN on it. GIN means generalised inverted index, and it is the structure from the second lesson: for every stem the list of rows that contain it.</p>
{pg('Index it with GIN', GIN, {2: 'A generated column keeps the tsvector in sync with title and body.', 6: 'GIN is an inverted index, exactly the idea of lesson 2.', 9: 'OR finds pages with either word.'}, setup_sql=SETUP)}
<p>This time the question was &ldquo;refund OR return&rdquo;, so one of the two words is enough, and three articles came back. The page about returns stands first and the refund policy last, although the refund policy mentions refund three times. The first two contain both words, and the last one contains only one of them. A page that covers more of the question ranks higher here.</p>
<p>The last statement shows three forms of return that all became the same stem, at the positions 1, 2 and 3.</p>
<h3>Not quite BM25</h3>
<p>The function <code>ts_rank</code> looks at how often the words appear on a page, and you can give titles more weight. It does not look at how rare a word is in the whole table. The IDF is missing. For a help centre with short and similar articles this hardly matters. For a large collection, where the questions mix common and rare words, the difference can be clearly felt.</p>
{note('ts_rank is not BM25. It uses term frequency and optional weights but no IDF across the table. If you need true BM25 inside PostgreSQL, extensions such as pg_search (ParadeDB) and VectorChord-bm25 add it. Check that your cloud provider supports the extension before relying on it.', 'tip')}
<p>If you work with a hosted database, check first whether an extension is allowed there. Many providers offer only a fixed list.</p>
<h3>Your turn</h3>
<p>The customer now asks about delivery days. Before you write the query, predict which articles contain both words after stemming. Two of the five do.</p>
{pglab('Find the shipping page', 'Write a query that returns the <b>id and title</b> of every article that matches the search text <code>delivery days</code>, using <code>websearch_to_tsquery</code> on title and body, ordered by id.',
       "SELECT id, title FROM articles\nORDER BY id;", """SELECT id, title FROM articles
WHERE to_tsvector('english', title || ' ' || body) @@ websearch_to_tsquery('english', 'delivery days')
ORDER BY id;""", setup_sql=SETUP, hint='Add a WHERE clause with the @@ match operator.')}
<p>If your query returned an empty table, you probably searched only in the title. If it returned five rows, the condition with <code>@@</code> is missing. And if you received the refund policy and the shipping times, you have written your first real keyword search. The refund policy is in the result because it says &ldquo;within 7 days of delivery&rdquo;, which is not quite what the customer had in mind. The words fit and the meaning does not, and that brings us to the limits of the method.</p>
''', kw=['PostgreSQL full text search', 'tsvector', 'tsquery', 'websearch_to_tsquery', 'ts_rank', 'GIN index', 'generated column'])

K.lesson('limits', 'What keyword search cannot do', f'''
<h3>The customer who used the wrong words</h3>
<p>A customer types: &ldquo;How do I get my money back?&rdquo; The help centre has the perfect page. It is called Refund policy, and it says that you can ask for a refund within 7 days of delivery. Read both sentences again and look for a word they share, apart from small words such as you and get. There is none.</p>
<p>BM25 adds up points for shared words. No shared words means no points, so the best page of the whole help centre gets a score of 0. The customer reads &ldquo;no results&rdquo; and calls the hotline. This is called the vocabulary mismatch problem. The person who asks and the person who wrote the page use different words for the same thing. It happens all the time, because the page was written by someone who knows the technical terms, and the question comes from someone who does not.</p>
<h3>Where else it hurts</h3>
<p>The same gap appears in other forms. Someone writes &ldquo;laptop&rdquo; and the page says &ldquo;notebook&rdquo;. Someone asks in Hindi and the page is in English. Someone types &ldquo;recieve&rdquo; with a spelling mistake. Someone asks a complete question, &ldquo;why does my screen stay black after the update&rdquo;, while the page is titled &ldquo;Display does not turn on&rdquo;.</p>
<p>You can fight each of these with extra work. A synonym list tells the index that laptop and notebook are the same. A spelling correction catches typing errors. Such lists help, and large shops look after them with great care. But they never end. Every new product and every new way of asking needs a new entry, and one wrong entry spoils other searches. If you tell the index that apple and fruit belong together, the shop for computers has a problem.</p>
<p>What we really want is a search that knows that &ldquo;money back&rdquo; and &ldquo;refund&rdquo; say almost the same, without being told for each pair. Embeddings do that, and they are the subject of the next chapter.</p>
<h3>The opposite weakness</h3>
<p>It would be wrong to conclude that the new method replaces the old one. Vectors have the opposite weakness. They describe the general meaning of a text, and small exact things get lost in it. To an embedding model &ldquo;invoice 48213&rdquo; and &ldquo;invoice 48231&rdquo; are nearly the same sentence. For the accountant they are two different customers. A keyword search never mixes them up.</p>
{versus('Keyword search against vector search', ['', 'Keyword (BM25)', 'Vector (embeddings)'], [
    ['Matches', 'The same words', 'Similar meaning'],
    ['Great at', 'Codes, names, rare terms, exact phrases', 'Paraphrases, synonyms, questions in plain words'],
    ['Weak at', 'Synonyms and other languages', 'Exact identifiers and rare jargon'],
    ['Explainable', 'Yes, you can see which words matched', 'Harder, it is a distance between vectors'],
    ['Needs a model', 'No', 'Yes, an embedding model']],
    'Use both. Hybrid search combines their strengths.')}
<p>Read the table from the point of view of a question. Does it contain a code, a name or a rare term, then the letters decide. Is it a normal sentence in everyday language, then the meaning decides. Many real questions contain both: &ldquo;Can I return my XR-2210 if the box is open?&rdquo; That is why serious systems run both searches and join the two lists. The section on hybrid search shows how.</p>
<h3>How you notice it in a running system</h3>
<p>There is a simple measurement that every team can take tomorrow. Collect the searches that returned nothing and read a hundred of them. You will see the synonyms, the spelling mistakes and the foreign languages with your own eyes, and you will know how large the gap is for your users. If nearly all empty searches are product codes that do not exist, then embeddings will not help you, and you need a friendlier message. If they are normal sentences, you have found the best argument for the next chapter.</p>
{see('sql', 'sql-select', 'SELECT in the SQL subject', 'New to SELECT, WHERE and ORDER BY? The SQL subject starts here.')}
''', kw=['vocabulary mismatch', 'synonyms', 'paraphrase', 'exact match', 'keyword vs vector', 'hybrid'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>What grows with experience</h3>
<p>The formula in this chapter fits into one line, and it has hardly changed in thirty years. What people learn over the years is everything around it.</p>
<p>At first you are happy that a word is found. Then you notice that text analysis decides more than the formula. A German text needs other rules than an English one, because German joins words into long new ones. A product code such as XR-2210 must not be cut apart at the hyphen. Then you learn that a word in the title should count more than the same word in a footnote, and that &ldquo;New York&rdquo; should be found as a phrase and not as two words on different ends of a page.</p>
<p>At the top of this road stand models that learn which words matter. One of them is SPLADE. It produces an index with words and weights just like the one you know, but the weights come from a neural network, which can even add words that are not on the page. You will meet it in the section on hybrid search, and it will look familiar.</p>
{ladder(
    '<p>An index at the back of the book: word to pages. More shared words means a better page.</p>',
    '<p>Inverted index, stemming, TF-IDF and BM25 with k1 and b. PostgreSQL tsvector and GIN.</p>',
    '<p>Field boosts, phrase and proximity search, language analyzers, BM25 in Elasticsearch, OpenSearch or ParadeDB.</p>',
    '<p>Learned sparse retrieval (SPLADE), query likelihood models, tuning on relevance judgements with nDCG.</p>')}
{grow('Explain an inverted index.', 'Compute BM25 by hand and in SQL.', 'Tune lexical search as half of a hybrid system.')}
<h3>Break it on purpose</h3>
<p>The best way to understand a method is to find the point where it fails. Do the next exercise with notes that you wrote yourself, because then you know which note should be found.</p>
{lab('BM25 on your own notes', 'Copy 15 short paragraphs from your notes into a Python list. Use the bm25 program above to search them with five queries. Then try a query that uses a synonym of a word in the notes and see BM25 fail. Keep this list, you will reuse it with embeddings in the next chapter.')}
''', kw=['beginner', 'expert', 'field boost', 'phrase search', 'SPLADE'])

K.lesson('recap', 'Chapter summary', f'''
<p>Keyword search finds with an inverted index and ranks with BM25. The index makes it fast, because only the lists of the searched words are read. The formula makes it sensible, because rare words count more, repeats count less and less, and long pages get no advantage from their length. What it cannot do is recognise the same meaning in other words.</p>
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
