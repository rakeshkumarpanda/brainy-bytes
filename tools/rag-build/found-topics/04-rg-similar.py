# Foundations 2.2: similarity and distance. Checked against the pgvector README (operators <-> L2, <#> negative inner
# product, <=> cosine distance, <+> L1, <~> Hamming and <%> Jaccard for bit, functions l2_normalize, vector_norm,
# inner_product, cosine_distance, binary_quantize, types vector, halfvec, sparsevec, bit) and the outputs of pgvector
# 0.8.7 in PGlite, the FAISS wiki (METRIC_INNER_PRODUCT, METRIC_L2, normalise for cosine), the Pinecone documentation
# (metrics cosine, euclidean, dotproduct) and Aggarwal, Hinneburg and Keim 2001 (on distance in high dimensions).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-similar')
K = Kit()

K.code('four', r'''
# Four ways to measure how close two vectors are
import math

def dot(a, b):       return sum(x * y for x, y in zip(a, b))
def length(a):       return math.sqrt(dot(a, a))
def cosine(a, b):    return dot(a, b) / (length(a) * length(b))
def euclid(a, b):    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
def manhattan(a, b): return sum(abs(x - y) for x, y in zip(a, b))

q = [3, 1]
pages = {"A": [2, 2], "B": [3, -1], "C": [6, 2]}
print("page  cosine   dot  euclid  manhattan")
for name, v in pages.items():
    print(f"{name:4s}  {cosine(q, v):6.3f}  {dot(q, v):4.0f}  {euclid(q, v):6.3f}  {manhattan(q, v):6.0f}")
''')

K.code('unit', r'''
# For vectors of length 1, cosine, dot product and Euclidean distance all give the same order
import math

def normalise(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]

q = normalise([3, 1])
pages = {name: normalise(v) for name, v in {"A": [2, 2], "B": [3, -1], "C": [6, 2]}.items()}
for name, v in pages.items():
    d = sum(x * y for x, y in zip(q, v))
    e = math.dist(q, v)
    print(f"{name}: dot = cosine = {d:.4f}   euclid = {e:.4f}   check 2 - 2*cos = {2 - 2 * d:.4f} = euclid^2 = {e * e:.4f}")
''')

K.code('curse', r'''
# In very high dimensions random vectors are all nearly the same distance apart, so structure matters
import numpy as np

rng = np.random.default_rng(1)
for dim in [2, 10, 100, 1000]:
    pts = rng.random((300, dim))
    d = np.linalg.norm(pts[1:] - pts[0], axis=1)
    print(f"{dim:5d} dims: nearest {d.min():6.2f}  farthest {d.max():6.2f}  ratio {d.max() / d.min():5.2f}")
''')

METRIC_TS = '''// Similarity and distance functions for number arrays
function dot(a: number[], b: number[]): number {
  return a.reduce((s, x, i) => s + x * b[i], 0);
}
function cosine(a: number[], b: number[]): number {
  return dot(a, b) / (Math.sqrt(dot(a, a)) * Math.sqrt(dot(b, b)));
}
function euclidean(a: number[], b: number[]): number {
  return Math.sqrt(a.reduce((s, x, i) => s + (x - b[i]) ** 2, 0));
}
function hamming(a: string, b: string): number {
  let d = 0;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) d++;
  return d;
}

const q = [3, 1];
const c = [6, 2];
console.log("cosine", cosine(q, c).toFixed(3));
console.log("dot", dot(q, c));
console.log("euclidean", euclidean(q, c).toFixed(3));
console.log("hamming 1011 vs 1110:", hamming("1011", "1110"));'''

OPS = '''CREATE EXTENSION IF NOT EXISTS vector;

-- The same two vectors with every pgvector distance operator
SELECT '[3,1]'::vector <-> '[6,2]' AS l2_distance,
       '[3,1]'::vector <#> '[6,2]' AS negative_inner_product,
       '[3,1]'::vector <=> '[6,2]' AS cosine_distance,
       '[3,1]'::vector <+> '[6,2]' AS l1_distance;

-- Helper functions
SELECT vector_norm('[3,4]'::vector) AS length,
       l2_normalize('[3,4]'::vector) AS unit_vector,
       inner_product('[1,2]'::vector, '[3,4]'::vector) AS dot;'''

PAGES = '''
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE pages (name text PRIMARY KEY, embedding vector(2));
INSERT INTO pages VALUES ('A', '[2,2]'), ('B', '[3,-1]'), ('C', '[6,2]');
'''

RANK = '''-- Rank the same three pages by three measures. Smaller distance means closer.
SELECT name,
       round((embedding <=> '[3,1]')::numeric, 3) AS cosine_distance,
       round((embedding <#> '[3,1]')::numeric, 3) AS neg_dot,
       round((embedding <-> '[3,1]')::numeric, 3) AS l2
FROM pages
ORDER BY embedding <=> '[3,1]';

-- Nearest page by L2: a different winner
SELECT name FROM pages ORDER BY embedding <-> '[3,1]' LIMIT 1;

-- Turn cosine distance back into cosine similarity
SELECT name, round((1 - (embedding <=> '[3,1]'))::numeric, 3) AS cosine_similarity
FROM pages ORDER BY cosine_similarity DESC;'''

BITS = '''-- Binary vectors: Hamming counts differing bits, Jaccard compares the 1 bits
SELECT '1011'::bit(4) <~> '1110'::bit(4) AS hamming,
       round(('1011'::bit(4) <%> '1110'::bit(4))::numeric, 3) AS jaccard_distance;

-- binary_quantize keeps only the sign of each number: positive becomes 1
SELECT binary_quantize('[0.5,-0.2,0.1,-0.9]'::vector);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What “close” means for vectors', f'''
{talk('Once every text is a vector, search means finding the vectors closest to the question’s vector. But close can be measured in several ways. Think of two friends walking from the same gate. You can compare the direction they walked in, the straight line gap between where they ended up, or the number of blocks between them on a city grid. Each answer is useful for a different job. Vector databases offer the same choices: cosine similarity, dot product, Euclidean distance and Manhattan distance, plus Hamming distance for binary vectors. Picking the wrong one can quietly hurt your search quality.')}
{wwh('A similarity measure says how alike two vectors are (bigger is closer). A distance measure says how far apart they are (smaller is closer).',
     'The search index ranks results with this measure, so it must match how the embedding model was trained.',
     'Read the embedding model card. Most text models are trained for cosine similarity. Normalise vectors to length 1 and cosine, dot product and Euclidean distance all agree.')}
{scene('two friends leaving a school gate', '<p>Asha walks 3 blocks east and 1 north. Ben walks 6 east and 2 north. They walked in exactly the same direction (cosine says they are identical), but Ben went twice as far (Euclidean distance says they are apart). Which answer is right depends on whether you care about direction or end point.</p>')}
''', kw=['similarity', 'distance', 'nearest neighbour', 'metric', 'cosine', 'Euclidean'])

K.lesson('measures', 'Cosine, dot product, Euclidean and Manhattan', f'''
{talk('Cosine similarity measures the angle between two arrows and ignores their length. It is 1 when they point the same way, 0 when they are at right angles, and minus 1 when opposite. The dot product multiplies matching numbers and adds them up. It grows with both the angle and the lengths, so a long vector can win just by being long. Euclidean distance is the straight line gap between the arrow tips, the one you would measure with a ruler. Manhattan distance adds the gaps along each axis, like walking city blocks. Step through the animation and watch the winner change when page C is long.')}
{viz('rgdist')}
{fxs(fx('Cosine similarity', 'cos(a, b) = (a &middot; b) / (|a| |b|)', 'From &minus;1 to 1. Ignores length.', key=True),
     fx('Dot product', 'a &middot; b = &Sigma; a<sub>i</sub> b<sub>i</sub>', 'Rewards long vectors. Fastest to compute.'),
     fx('Euclidean (L2) distance', '|a &minus; b| = &radic;( &Sigma; (a<sub>i</sub> &minus; b<sub>i</sub>)<sup>2</sup> )', 'Straight line gap between the tips.'),
     fx('Manhattan (L1) distance', '&Sigma; |a<sub>i</sub> &minus; b<sub>i</sub>|', 'City block distance.'))}
{run('four')}
{ts('metrics.ts', METRIC_TS, {2: 'Multiply matching numbers and add them up.', 6: 'Cosine divides the dot product by both lengths.', 11: 'Hamming counts positions where two bit strings differ.'})}
''', kw=['cosine similarity', 'dot product', 'inner product', 'Euclidean distance', 'L2', 'Manhattan distance', 'L1', 'angle'])

K.lesson('normal', 'Normalise once, and they all agree', f'''
{talk('Here is a neat fact that saves a lot of confusion. If every vector has length 1, the dot product is exactly the cosine similarity, and the squared Euclidean distance equals two minus two times the cosine. So all three give the same ranking. That is why most systems normalise every vector once when they store it, then use the fastest operation, the dot product, during search. Many embedding APIs already return normalised vectors. The program checks the formula on the three pages.')}
{fx('Unit vectors link the measures', '|a &minus; b|<sup>2</sup> = 2 &minus; 2 cos(a, b)  when |a| = |b| = 1', 'So ranking by Euclidean distance equals ranking by cosine similarity.', key=True)}
{run('unit')}
{note('If your model was trained with dot product and does not normalise (some are), do not normalise its vectors yourself. Vector length then carries meaning, for example popularity or confidence. Follow the model card.', 'warn')}
''', kw=['normalisation', 'unit vector', 'L2 normalise', 'equivalence', 'dot product equals cosine'])

K.lesson('pgvector', 'Distance operators in pgvector', f'''
{talk('pgvector gives each measure its own operator. The arrow operator, less than minus greater than, is Euclidean distance. Less than equals greater than is cosine distance, which is one minus cosine similarity. Less than hash greater than is the negative inner product. It is negative on purpose, because PostgreSQL sorts from small to large and the biggest dot product should come first. Less than plus greater than is Manhattan distance. For binary vectors there are Hamming and Jaccard operators too. Every example below runs in real PostgreSQL with pgvector in your browser. Notice that cosine ranks page C first while Euclidean picks page A.')}
{table(['Operator', 'Measure', 'Index operator class', 'Smaller means'], [
    ['&lt;-&gt;', 'Euclidean (L2) distance', 'vector_l2_ops', 'Closer'],
    ['&lt;#&gt;', 'Negative inner product', 'vector_ip_ops', 'Bigger dot product'],
    ['&lt;=&gt;', 'Cosine distance (1 &minus; cosine)', 'vector_cosine_ops', 'Closer in angle'],
    ['&lt;+&gt;', 'Manhattan (L1) distance', 'vector_l1_ops', 'Closer'],
    ['&lt;~&gt;', 'Hamming distance (bit)', 'bit_hamming_ops', 'Fewer different bits'],
    ['&lt;%&gt;', 'Jaccard distance (bit)', 'bit_jaccard_ops', 'More shared 1 bits']])}
{pg('Every distance operator', OPS, {4: 'Euclidean distance between the tips: about 3.162.', 5: 'Minus the dot product: minus 20.', 6: 'The arrows point the same way, so cosine distance is 0.', 10: 'l2_normalize scales a vector to length 1.'})}
{pg('Rank pages three ways', RANK, {2: 'round needs numeric, so the distance is cast first.', 7: 'ORDER BY the operator is what an index can speed up.', 10: 'A different measure, a different winner.', 13: 'Similarity = 1 minus cosine distance.'}, setup_sql=PAGES)}
{pglab('Nearest by dot product', 'Return the <b>name</b> of every page ordered from the <b>largest dot product</b> with <code>[3,1]</code> to the smallest. Use the inner product operator so that an index could help.',
       "SELECT name FROM pages\nORDER BY name;", "SELECT name FROM pages\nORDER BY embedding <#> '[3,1]';", setup_sql=PAGES, hint='The negative inner product sorts the biggest dot product first when you order ascending.')}
''', kw=['pgvector operators', '<->', '<=>', '<#>', '<+>', 'cosine distance', 'negative inner product', 'vector_cosine_ops', 'operator class'])

K.lesson('binary', 'Binary vectors, Hamming and Jaccard', f'''
{talk('Sometimes a vector is squeezed into bits: every number becomes 1 if it is positive and 0 otherwise. This is called binary quantization and it shrinks a vector 32 times compared with float32 numbers. Binary vectors are compared with Hamming distance, the count of positions where the bits differ, which computers do very fast. Jaccard distance looks only at the 1 bits and asks how many are shared. Binary search is rough, so teams use it to find many candidates quickly and then re-score the best ones with the full vectors. The Quantisation chapter builds this two stage trick.')}
{pg('Hamming, Jaccard and binary_quantize', BITS, {2: 'Bits 1011 and 1110 differ in 2 positions.', 3: 'Jaccard distance is 1 minus shared ones over all ones.', 6: 'Positive numbers become 1, others 0.'})}
{deep('Why distance gets strange in high dimensions', '<p>In two or three dimensions some points are clearly near and others far. In hundreds of dimensions, random points end up almost the same distance from each other. This is part of the curse of dimensionality, studied by Aggarwal, Hinneburg and Keim in 2001. Real embeddings are not random, so meaningful neighbours still stand out, but it explains why approximate indexes and good embedding models both matter. The program shows the ratio between the farthest and nearest random point shrinking as dimensions grow.</p>')}
{run('curse')}
''', kw=['binary quantization', 'Hamming distance', 'Jaccard distance', 'bit vectors', 'curse of dimensionality'])

K.lesson('choose', 'Choosing the measure', f'''
{talk('In practice the choice is short. Use whatever the embedding model was trained with, which for almost every text model is cosine. If the vectors are normalised, use dot product or inner product for speed, since the ranking is identical. Use Euclidean distance for things like image features or coordinates where length matters. Use Hamming for binary codes. And make sure the database index is built for the same measure you query with. In pgvector an index built with vector_cosine_ops will not be used by a query that orders by the Euclidean operator.')}
{versus('Which measure when', ['', 'Cosine', 'Dot / inner product', 'Euclidean', 'Hamming'], [
    ['Typical use', 'Text embeddings', 'Normalised vectors, recommendation scores', 'Image features, coordinates', 'Binary codes'],
    ['Length matters', 'No', 'Yes', 'Yes', 'Not applicable'],
    ['Speed', 'Fast', 'Fastest', 'Fast', 'Very fast'],
    ['pgvector', '&lt;=&gt;', '&lt;#&gt;', '&lt;-&gt;', '&lt;~&gt;'],
    ['Pinecone metric', 'cosine', 'dotproduct', 'euclidean', 'not offered']],
    'Match the model card. Normalise, then dot product and cosine are the same.')}
{note('The index operator class must match the query operator. An HNSW index with vector_cosine_ops helps ORDER BY embedding &lt;=&gt; q, but not ORDER BY embedding &lt;-&gt; q.', 'exam')}
''', kw=['choosing a metric', 'model card', 'index operator class', 'Pinecone metric', 'FAISS metric'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners learn that close vectors mean similar meaning. Intermediate learners know the four measures and when they agree. Professionals pick the measure from the model card and match it with the index. Experts reason about high dimensional geometry, anisotropy in embedding spaces and learned similarity functions.')}
{ladder(
    '<p>Arrows that point the same way mean similar things.</p>',
    '<p>Cosine, dot, Euclidean and Manhattan, normalisation, pgvector operators.</p>',
    '<p>Matching the model, index operator classes, binary vectors with Hamming, re-scoring.</p>',
    '<p>Curse of dimensionality, hubness and anisotropy in embedding spaces, learned metrics.</p>')}
{grow('Compute cosine by hand.', 'Query pgvector with the right operator.', 'Choose measures and indexes for a production system.')}
{lab('Measure your own embeddings', 'Embed five sentences with any model from the last chapter. Compute cosine, dot product and Euclidean distance between the first sentence and the rest. Check whether the vectors already have length 1 (print their norms) and whether the three rankings agree.')}
''', kw=['beginner', 'expert', 'hubness', 'anisotropy'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Cosine</b>: angle only. <b>Dot</b>: angle and length. <b>Euclidean</b>: straight gap. <b>Manhattan</b>: block gap.',
    '<b>Normalised</b> vectors: dot = cosine, and L2 squared = 2 &minus; 2 cos, so the rankings agree.',
    '<b>pgvector</b>: &lt;-&gt; L2, &lt;#&gt; negative inner product, &lt;=&gt; cosine distance, &lt;+&gt; L1, &lt;~&gt; Hamming, &lt;%&gt; Jaccard.',
    '<b>Binary</b> vectors: 32 times smaller, Hamming distance, used for fast first pass search.',
    '<b>Choose</b> by the model card and match the index operator class.'],
    'Foundations 3.1: set up your RAG lab on your own computer.')}
{files('Two tasks: cosine similarity, and checking the unit vector identity.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Cosine similarity of two arrows pointing the same way is', ['0', '1', '&minus;1', '100'], 1, 'Same direction.', 'Angle 0, cosine 1.')
K.quiz('e', 'For a distance, a smaller number means', ['Farther', 'Closer', 'Error', 'Nothing'], 1, 'Distance.', 'Similarities are the other way round.')
K.quiz('e', 'Which pgvector operator is cosine distance?', ['&lt;-&gt;', '&lt;=&gt;', '&lt;#&gt;', '@@'], 1, 'Equals sign.', '&lt;-&gt; is L2, &lt;#&gt; is negative inner product.')
K.quiz('m', 'Why does pgvector return the NEGATIVE inner product?', ['A bug', 'So ascending order puts the biggest dot product first', 'To save space', 'For security'], 1, 'Sorting.', 'Index scans return the smallest values first.')
K.quiz('m', 'Vector C = 2 &times; vector A. Their cosine similarity is', ['0.5', '1', '2', '0'], 1, 'Same direction.', 'Cosine ignores length.')
K.quiz('m', 'Which measure rewards long vectors?', ['Cosine', 'Dot product', 'Hamming', 'Jaccard'], 1, 'No division by length.', 'A long vector can win just by being long.')
K.quiz('m', 'With unit vectors, ranking by Euclidean distance equals ranking by', ['Manhattan', 'Cosine similarity', 'Random order', 'Length'], 1, 'L2 squared = 2 &minus; 2 cos.', 'So all three agree.')
K.quiz('h', 'An HNSW index uses vector_cosine_ops. Which query can use it?', ['ORDER BY embedding &lt;-&gt; q', 'ORDER BY embedding &lt;=&gt; q', 'ORDER BY name', 'WHERE id = 1'], 1, 'Match the class.', 'The operator must match the operator class.')
K.quiz('h', 'Hamming distance between 1100 and 1010?', ['0', '1', '2', '4'], 2, 'Count differing positions.', 'Positions 2 and 3 differ.')
K.quiz('h', 'Your model card says “trained with dot product, do not normalise”. You should', ['Normalise anyway', 'Use inner product on the raw vectors', 'Use Hamming', 'Use Manhattan'], 1, 'Follow the card.', 'Length may carry meaning for that model.')
K.quiz('x', 'Interview: search results got worse after a teammate switched the pgvector query from &lt;=&gt; to &lt;-&gt; on unnormalised vectors and queries became slower too. Explain.', ['Nothing changed', 'The ranking changed because L2 is sensitive to length on unnormalised vectors, and the HNSW index was built with cosine ops so the new query fell back to a full scan', 'PostgreSQL bug', 'The model changed'], 1, 'Two effects.', 'Metric mismatch changes results and disables the index.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Dot product of (3, 1) and (6, 2)?', '20', 'Multiply and add.', ['3 &times; 6 = 18.', '1 &times; 2 = 2.', eq('18 + 2 = 20')], check=20)
K.calc('e', 'Length of the vector (3, 4)?', '5', 'Square root of the sum of squares.', ['3<sup>2</sup> + 4<sup>2</sup> = 25.', '&radic;25.', eq('5')], check=5)
K.calc('m', 'Cosine similarity of (1, 2) and (2, 1)?', '0.8', 'Dot over lengths.', ['Dot: 2 + 2 = 4.', 'Lengths: &radic;5 each, product 5.', eq('4 / 5 = 0.8')], check=0.8)
K.calc('m', 'Euclidean distance between (3, 1) and (6, 5)?', '5', 'Differences 3 and 4.', ['Differences: 3 and 4.', '9 + 16 = 25.', eq('&radic;25 = 5')], check=5)
K.calc('h', 'Two unit vectors have cosine 0.82. What is their squared Euclidean distance?', '0.36', 'Use 2 &minus; 2 cos.', ['2 &times; 0.82 = 1.64.', '2 &minus; 1.64.', eq('0.36')], check=0.36, tol=1e-9)
K.calc('h', 'pgvector cosine distance is 0.25. What is the cosine similarity?', '0.75', 'Similarity = 1 &minus; distance.', ['Cosine distance = 1 &minus; cosine similarity.', 'So similarity = 1 &minus; 0.25.', eq('0.75')], check=0.75)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cos', 'e', 'Cosine similarity',
         '<p>Write <code>cosine(a, b)</code> for two equal length lists of numbers. Return the cosine similarity rounded to 4 decimals. If either vector has length 0, return 0.0.</p>',
         '''
import math

def cosine(a, b):
    # your code here
    pass
''', [('cosine([1, 0], [0, 1])', 0.0), ('cosine([3, 1], [6, 2])', 1.0), ('cosine([1, 2], [2, 1])', 0.8), ('cosine([0, 0], [1, 1])', 0.0)],
         '''
import math

def cosine(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return round(sum(x * y for x, y in zip(a, b)) / (na * nb), 4)
''', 'Compute both lengths first and guard against zero.', '<p>Every vector database computes this billions of times a day.</p>')
K.assign('rank', 'm', 'Rank pages by a chosen measure',
         '<p>Write <code>rank(query, pages, measure)</code>. pages maps a name to a vector. measure is "cosine", "dot" or "l2". Return the names ordered from closest to farthest (biggest similarity first for cosine and dot, smallest distance first for l2). Break ties by name.</p>',
         '''
import math

def rank(query, pages, measure):
    # your code here
    pass
''', [('rank([3, 1], {"A": [2, 2], "B": [3, -1], "C": [6, 2]}, "cosine")', ['C', 'A', 'B']), ('rank([3, 1], {"A": [2, 2], "B": [3, -1], "C": [6, 2]}, "dot")', ['C', 'A', 'B']), ('rank([3, 1], {"A": [2, 2], "B": [3, -1], "C": [6, 2]}, "l2")', ['A', 'B', 'C'])],
         '''
import math

def rank(query, pages, measure):
    def dot(a, b):
        return sum(x * y for x, y in zip(a, b))
    def score(v):
        if measure == "dot":
            return -dot(query, v)
        if measure == "cosine":
            return -dot(query, v) / (math.sqrt(dot(query, query)) * math.sqrt(dot(v, v)))
        return math.dist(query, v)
    return sorted(pages, key=lambda n: (round(score(pages[n]), 12), n))
''', 'Turn every measure into a number where smaller is better, then sort.', '<p>The same trick is why pgvector returns the negative inner product.</p>')

K.must('Measures', 'Cosine (angle), dot (angle and length), Euclidean L2 (straight gap), Manhattan L1 (block gap), Hamming (differing bits).')
K.must('Unit vectors', 'Normalise once: dot = cosine, L2 squared = 2 &minus; 2 cos. Same ranking, use the fastest.')
K.must('pgvector', '&lt;-&gt; L2, &lt;#&gt; negative inner product, &lt;=&gt; cosine distance, &lt;+&gt; L1, &lt;~&gt; Hamming, &lt;%&gt; Jaccard. Similarity = 1 &minus; cosine distance.')
K.must('Index match', 'Operator class (vector_cosine_ops, vector_l2_ops, vector_ip_ops) must match the query operator or the index is skipped.')
K.must('Choosing', 'Follow the model card. Most text models use cosine. Binary vectors use Hamming for fast first pass search.')

T = K.topic(
    slug='rg-similar', topic='rg-similar', step=(2, 'Meaning as numbers', 'rg-f2', 'Embeddings, how they are trained and chosen, and how to measure closeness.', 'Foundations'),
    title='Similarity and distance: cosine, dot product, Euclidean and Hamming', short='Similarity and distance', badge='2.2', minutes=50,
    lead='The four everyday ways to say two vectors are close, why they agree for unit vectors, every pgvector distance operator running live in your browser, binary vectors with Hamming distance, and how to choose the measure.',
    desc='cosine similarity, dot product, inner product, Euclidean distance, L2, Manhattan, L1, Hamming, Jaccard, normalisation, unit vectors, pgvector operators, vector_cosine_ops, binary quantize, curse of dimensionality',
    summary='Cosine, dot product, Euclidean, Manhattan and Hamming, why unit vectors agree, and the pgvector distance operators.',
    keywords=['cosine similarity', 'dot product', 'Euclidean distance', 'pgvector operators', 'Hamming'],
    recap='<p>Match the measure to the model, normalise once, and use the operator your index was built for.</p>',
    added='2026-12-07')
