# Hybrid search and ranking 1.2: hybrid search. Checked against Cormack, Clarke and Buettcher 2009 (Reciprocal Rank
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
<h3>Two friends who know the way</h3>
<p>You are looking for a small restaurant in a city you do not know and ask two friends. The first knows every street name. If you say &ldquo;Station Road 14&rdquo;, they lead you straight there. But if you say &ldquo;the place with the green door near the river&rdquo;, they shrug. The second friend knows no street names. They know the green door at once and take you to the river, but &ldquo;Station Road 14&rdquo; means nothing to them.</p>
<p>If you may only take one of them along, you have to know beforehand what kind of description you have. If you take both, you do not have to think about it. And if both of them point to the same house, you can be quite sure.</p>
<p>Searching by words is the first friend, searching by meaning is the second. Hybrid search takes both along.</p>
<h3>Each has a blind spot</h3>
<p>Let us take a shop for telephones. A customer types &ldquo;refund XJ-4471&rdquo;. There are five pages.</p>
<p>The search by words finds page 5, &ldquo;XJ-4471 refund and return form&rdquo;, because both words are in it. It does not find the page &ldquo;How to get your money back for a faulty phone&rdquo;, since no word matches. For a customer whose code is wrong or who does not know the word refund, this would be the most helpful page.</p>
<p>The search by meaning finds both pages about money. But XJ-4471 is only some kind of model name for it. In a shop with 300 models it would mix up the pages of XJ-4471 and XJ-4417 without hesitating.</p>
<p>What is missing in one, the other one has. This is not a coincidence. The one compares letters, the other compares sense.</p>
{wwh('Hybrid search runs keyword (BM25 or full text) and vector search on the same question and fuses the two ranked lists into one.',
     'It catches exact terms and paraphrases at once, and is the default retrieval in most production RAG systems.',
     'Fetch the top 20 to 100 from each, then merge with reciprocal rank fusion or a weighted sum of normalised scores, and optionally re-rank the merged list.')}
<h3>Two lists become one</h3>
{viz('rghybrid')}
<p>Follow the three steps. The words bring pages 5, 1 and 3 in this order. The meaning brings 3, 5, 2, 4 and 1. Then the lists are joined by giving points for each place. Page 5 wins, because it is at the very front in both. Page 3 comes second. Page 1 mentions the right model but is about batteries. It was second by words, last by meaning, and lands in the middle.</p>
<p>Now choose the second question, &ldquo;money back for a broken phone&rdquo;. It contains no code, and the word list becomes short or empty. The meaning carries the result alone, and nothing breaks. This is the beauty of the method: if one friend knows nothing, the other still leads you to your destination.</p>
<p>Hybrid search is the starting point in most RAG systems that are used seriously. The extra effort is small, and the errors it prevents are exactly the ones that users find embarrassing: somebody types the correct product number and does not get the product.</p>
''', kw=['hybrid search', 'keyword search', 'vector search', 'fusion', 'blind spots'])

K.lesson('fts', 'The keyword half in PostgreSQL', f'''
<h3>PostgreSQL has been able to do this for a long time</h3>
<p>For the word half you do not need a second system. PostgreSQL has had a full text search for many years. It consists of three parts.</p>
<p>The first is the type <code>tsvector</code>. It contains the words of a text in a tidied form. Capital letters become small, &ldquo;running&rdquo; and &ldquo;runs&rdquo; become &ldquo;run&rdquo;, and little words such as &ldquo;the&rdquo; and &ldquo;and&rdquo; are thrown out. In addition the position of each word is noted.</p>
<p>The second is the type <code>tsquery</code>. It is the question, tidied in the same way. The function <code>websearch_to_tsquery</code> understands what people type into a search field: quotation marks for a fixed phrase, a minus sign to exclude something, and the word or.</p>
<p>The third is a GIN index. You know it as the inverted index from the first part: for each word there is a list of the rows in which it occurs.</p>
{pg('Full text search with tsvector and GIN', FTS, {2: 'The code becomes xj and -4471.', 5: 'Both words must match, so only row 5 qualifies.', 9: 'or lets either word match.'}, setup_sql=HELP)}
<p>The first statement shows how a text is taken apart. &ldquo;XJ-4471 refund and return form&rdquo; becomes form, refund, return, xj and -4471. The word &ldquo;and&rdquo; has disappeared. And look at the product code. It was torn into two parts, &ldquo;xj&rdquo; and &ldquo;-4471&rdquo;, and the second one has a minus sign in front of it. PostgreSQL took it for a negative number.</p>
<h3>Two traps</h3>
<p>This is the first trap. As long as the question is taken apart in the same way as the text, it still matches. But if a customer types &ldquo;XJ4471&rdquo; without the hyphen, it becomes one word, &ldquo;xj4471&rdquo;, and nothing is found. If your documents contain many such codes, extract them when you read the documents in and store them in a column of their own, in a uniform spelling. For the question you do the same.</p>
<p>The second trap is in the second statement. The question &ldquo;refund XJ-4471&rdquo; only finds row 5, because all words must be present. That is strict. If someone writes a whole sentence, such as &ldquo;how can I get a refund for my damaged phone&rdquo;, every important word would have to occur in the text, and usually nothing comes back at all. In hybrid search you often want the opposite: any of the words may match, and the more, the better. The third statement does that with &ldquo;or&rdquo;. For questions from users you can join the words with or in your program before you pass them on.</p>
{note('Keep the tsvector in a generated column so it can never fall out of date with the text, and choose the language configuration that matches your documents.', 'tip')}
<h3>Is this BM25</h3>
<p>Not quite. The function <code>ts_rank_cd</code> judges how often and how close together the words occur. But it does not know how rare a word is in the whole collection. You can see the consequence in the third result: all four rows have the same value of 0.1, although &ldquo;refund&rdquo; and &ldquo;battery&rdquo; occur with different frequency.</p>
<p>For the fusion by places this is usually enough. If you want genuine BM25 in PostgreSQL, there are extensions such as pg_search by ParadeDB. Or you store BM25 weights as sparsevec, as in the last chapter.</p>
{see('sql', 'sql-intro', 'SQL: what a database is', 'The basics of tables and queries behind the full text examples.')}
''', kw=['full text search', 'tsvector', 'GIN index', 'websearch_to_tsquery', 'ts_rank_cd', 'pg_search', 'ParadeDB'])

K.lesson('rrf', 'Fusion with RRF', f'''
<h3>Why you may not simply add</h3>
<p>The word search says: page 5 has 7.1 points. The meaning says: page 5 has 0.84. If you add these up, the word search wins every time, only because its numbers are larger. It is as if you added a length in centimetres to a weight in tonnes.</p>
<p>You could try to convert the numbers. The next lesson does that. The simpler way is to throw them away and look only at the places. First, second, third means the same everywhere.</p>
{fx('Reciprocal rank fusion', 'RRF(d) = &Sigma;<sub>lists</sub> 1 / (k + rank<sub>list</sub>(d)),  k = 60', 'rank starts at 1. Pages missing from a list earn nothing from it.', key=True)}
<p>You already met RRF briefly in the chapter on Pinecone. Gordon Cormack, Charles Clarke and Stefan B&uuml;ttcher published it in 2009, and their finding was astonishing: this short formula beat much more complicated methods that had been trained with data.</p>
<h3>What the 60 is for</h3>
<p>Let us calculate with different values for k. With k = 0 first place gets 1 point, second gets 0.5 and tenth gets 0.1. A page that is first in one list and is missing in the other has 1 point. A page that is third in both has 0.33 + 0.33 = 0.67 and loses. A single vote decides everything.</p>
<p>With k = 60 first place gets 0.0164 and third gets 0.0159, almost the same. The page with two third places has 0.0317, and the one with a single first place has 0.0164. Now agreement wins. That is what we want: we trust two friends who both say &ldquo;quite good&rdquo; more than one who is enthusiastic alone.</p>
<p>The value 60 comes from the experiments of the authors. It has proved itself, and hardly anybody changes it.</p>
<h3>Everything in one query</h3>
{pg('Hybrid search with RRF in one SQL query', HYB, {2: 'Meaning list with its ranks.', 6: 'Keyword list with its ranks.', 11: 'Add 1 / (60 + rank) from each list. Missing means 0.', 13: 'FULL OUTER JOIN keeps pages found by only one search.'}, setup_sql=HELP)}
<p>This query looks long, but it is built from three simple parts. The first part, <code>semantic</code>, makes the list by meaning and numbers it from 1. The second, <code>keyword</code>, does the same with the words. The third joins both lists and calculates the points.</p>
<p>FULL OUTER JOIN is important. A normal JOIN would only keep the pages that occur in both lists. But we also want those that only one of the two found. In their case the other place is empty, and <code>coalesce</code> turns the empty value into 0.</p>
<p>In the output page 5 has 0.03252. This is 1/61 + 1/62, so first place in one and second in the other. All the others have only one contribution, since the strict word search found only page 5.</p>
<p>Each part fetches 20 candidates, although we only want to show 5. That is intentional. A page that is in place 12 in both lists can be better in the end than one in place 3 in a single list. If you had fetched only 5 from each, you would never have seen it. Between 20 and 100 is usual.</p>
{ts('rrf.ts', RRF_TS, {4: 'Each position earns 1 / (k + position).', 9: 'doc5 is in both lists, so it rises to the top.'})}
<p>The TypeScript program does the same with lists of names. Here doc1 is second by words and only fifth by meaning, and it still lands in second place overall. doc2, the winner by meaning, is third. Whether that is good depends on the case, and it leads us to the next lesson.</p>
''', kw=['reciprocal rank fusion', 'RRF', 'k = 60', 'FULL OUTER JOIN', 'CTE', 'hybrid SQL'])

K.lesson('weighted', 'Weighted fusion and tuning alpha', f'''
<h3>When one friend is more reliable</h3>
<p>RRF treats both lists in the same way. But perhaps you know that for your documents the meaning is more reliable. Then you would like to give it more weight. And perhaps you do not want to throw the points away either. If the first page has 0.95 and the second 0.40, this is a clear matter. By places it is just first and second.</p>
<p>The second method therefore keeps the points and brings them to a common scale first. The usual way is this: the lowest value of a list becomes 0, the highest becomes 1, and everything in between is divided proportionally. This is called min-max normalisation. Then both are mixed. A number between 0 and 1, called alpha, says how much the meaning counts. With alpha 1 only the meaning counts, with alpha 0 only the words.</p>
{run('fuse')}
<p>Look at doc1. RRF puts it in second place, the weighted sum in last place. Why? doc1 is the lowest in both lists. The lowest value becomes 0, regardless of how good it was. In the word list there were only two pages, and with 3.2 points doc1 was not bad at all. After the conversion it has 0, exactly as if it had not been found at all.</p>
<p>This is the weakness of the method. The conversion depends on which other pages happen to be in the list. A single outlier at the top presses all the others down to almost 0. RRF does not have this problem.</p>
<h3>Finding alpha</h3>
<p>How large should alpha be? Do not guess. Take questions for which you know the right page, try out several values and measure.</p>
{run('alpha')}
<p>The measured value is the MRR. For each question you look at the place where the right page stands. In first place there is 1 point, in second 1/2, in third 1/3. Then you take the average.</p>
<p>With alpha 0, so only words, it is 0.556. With 0.25 and 0.5 it is 0.833, with 0.75 it falls to 0.667, and with 1 it is 0.833 again. This up and down looks strange. The reason is that there are only three questions. One single question that changes its place moves the average considerably. With three questions you cannot choose a value. You need at least fifty, better two hundred. The example is so small so that you can recalculate it, and it also shows how easily you can deceive yourself with too little data.</p>
{versus('RRF or weighted sum', ['', 'RRF', 'Weighted sum'], [
    ['Needs', 'Only ranks', 'Normalised scores'],
    ['Tuning', 'k, usually left at 60', 'alpha, tune on labelled questions'],
    ['Robust', 'Very, ignores score scales', 'Sensitive to normalisation and outliers'],
    ['Best when', 'No labelled data yet', 'You can measure and tune'],
    ['Where', 'Elasticsearch rrf retriever, pgvector examples, Pinecone advice', 'Weaviate alpha, OpenSearch normalization processor']],
    'Start with RRF. Move to a tuned weighted sum when you have labelled questions to tune on.')}
<p>Sebastian Bruch, Siyu Gai and Amir Ingber compared both methods carefully in 2023. A well-chosen alpha was better than RRF, and not much data was needed for the choice. But without any test questions at all RRF is the safer choice. So begin with RRF, collect real questions, and then see whether a weighted sum brings more.</p>
<h3>What hybrid search cannot do</h3>
<p>It joins two lists. If the right page is in neither of them, joining does not help. And it does not read the pages. It does not know whether a page answers the question or merely contains the same words. For that there is a further step, in which a model looks at question and page together. It is called re-ranking and is the next chapter.</p>
<p>A wrong belief that you meet often: that hybrid search always costs double the time. Both searches can run at the same time, and the word search is usually finished in one or two milliseconds. What it costs is a second index and a little care. For that you get rid of the most embarrassing errors.</p>
<h3>Look at the kinds of questions and not only at the average</h3>
<p>An average over all questions can deceive you. Suppose you have 100 test questions. With meaning alone the right page is among the first five for 82 of them, and with hybrid search for 88. This sounds like a modest gain of six questions.</p>
<p>Now sort the questions into three groups before you count. In 60 cases people have described something in their own words. In 25 they have mentioned a code, a number or a name. In 15 they typed only one or two words. For the first group meaning alone finds 55 of 60, and hybrid finds 54. For the second it is 14 of 25, and hybrid finds 22. For the third it is 13 of 15, and hybrid finds 12. (These are invented numbers, but the pattern is one that you will meet.)</p>
<p>Now the picture is a completely different one. Hybrid search has not made everything a little better. It has rescued the questions with codes and has cost one question each in the other two groups. If your customers mostly ask with article numbers, it is indispensable. If they never do, you could just as well leave it out.</p>
<p>This division also leads to a better idea. You could recognise whether a question contains a code. A simple pattern that looks for letters followed by digits is enough. If there is one, give the word search more weight. If there is none, give the meaning more. In this way each group gets what suits it, and you lose nothing in the others.</p>
<p>So make it a habit to give each test question a label that says what kind of question it is. It takes a few seconds per question, and it will help you in every chapter from here on.</p>
''', kw=['weighted sum', 'convex combination', 'alpha', 'min max normalisation', 'Weaviate alpha', 'tuning'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From two lists to one habit</h3>
<p>At the beginning you are glad to be able to write the long SQL query. Keep it and turn it into a function in your database, then you only have to write it once.</p>
<p>The next step is to look at the questions. Collect a hundred real ones and sort them roughly: with codes, with names, whole sentences, single words. You will then see where which half helps. In a shop for spare parts perhaps 60 percent of all questions contain a number. In a help centre for an app it is 2 percent.</p>
<p>Experts treat different questions differently. If a question contains something that looks like an article number, the words get more weight. If it is a long sentence, the meaning gets more. A simple rule in the program often achieves more than a week of fine tuning.</p>
{ladder(
    '<p>Ask two different searches, trust what both agree on.</p>',
    '<p>tsvector and GIN, RRF with k = 60, full outer join.</p>',
    '<p>Weighted fusion with tuned alpha, code aware tokenising, top N per list chosen by measurement.</p>',
    '<p>Learned sparse plus dense, re-ranking on top, per domain fusion, online tests.</p>')}
{grow('Explain hybrid search.', 'Write hybrid SQL with RRF.', 'Tune and ship hybrid retrieval.')}
<h3>The word half by yourself</h3>
<p>In the exercise you write the part <code>keyword</code> from the big query on its own, with an or. Remember that after the points you also sort by id, so that the order is clear when points are equal.</p>
{pglab('Keyword list with or', 'Using <code>docs</code> with its <code>tsv</code> column, return <b>id</b> of every row matching <code>websearch_to_tsquery(&#39;english&#39;, &#39;money or battery&#39;)</code>, ordered by <code>ts_rank_cd</code> descending, then id.',
       "SELECT id FROM docs ORDER BY id;",
       """SELECT id FROM docs, websearch_to_tsquery('english', 'money or battery') q
WHERE tsv @@ q ORDER BY ts_rank_cd(tsv, q) DESC, id;""", setup_sql=HELP, hint='Join with the query, filter with @@, order by ts_rank_cd descending then id.')}
<h3>Count what it brings</h3>
<p>In your lab you count for 20 questions how often the right piece is among the first five: with meaning alone, with words alone and with both. These three numbers are the best argument when somebody asks you why the system became more complicated.</p>
{lab('Hybrid on your lab', 'Add a generated tsvector column and a GIN index to your chunks table. For 20 questions, compare the top 5 from vector only, keyword only and RRF hybrid. Count how often the right chunk is in the top 5 for each.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Searching by words finds exact terms, searching by meaning finds different wordings, and hybrid search joins both. PostgreSQL brings the word half along, but it splits codes and joins words with AND. RRF adds up points for places and needs no settings. A weighted sum uses the points themselves and can be better if you determine alpha with enough test questions. Fetch more candidates from each list than you want to show.</p>
{recap([
    '<b>Hybrid</b> = keyword plus vector search, fused. Each covers the other’s blind spot.',
    '<b>PostgreSQL keyword half</b>: generated tsvector, GIN, websearch_to_tsquery, ts_rank_cd.',
    '<b>RRF</b>: 1 / (60 + rank) from each list, no score scaling needed.',
    '<b>Weighted sum</b>: normalise, alpha &times; meaning + (1 - alpha) &times; keyword, tune alpha.',
    '<b>Traps</b>: AND by default, hyphenated codes split by the parser.'],
    'Hybrid search and ranking 2.1: re-ranking.')}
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
    title='Hybrid search: keywords and meaning together', short='Hybrid search', badge='1.2', minutes=55,
    lead='Why keyword and vector search miss different things, how PostgreSQL full text search gives you the keyword half, and how to fuse both lists with reciprocal rank fusion or a tuned weighted sum, in one live SQL query.',
    desc='hybrid search, keyword and vector search, reciprocal rank fusion, RRF, weighted sum, alpha, min max normalisation, PostgreSQL full text search, tsvector, GIN, websearch_to_tsquery, ts_rank_cd, ParadeDB, Weaviate hybrid',
    summary='Keyword plus vector search, PostgreSQL full text search, RRF in SQL and tuned weighted fusion.',
    keywords=['hybrid search', 'RRF', 'full text search', 'tsvector', 'alpha'],
    recap='<p>Run both searches, fuse with RRF to start, and tune a weighted mix once you can measure.</p>',
    added='2026-12-07')
