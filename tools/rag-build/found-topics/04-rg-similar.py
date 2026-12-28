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
<h3>Two friends at the school gate</h3>
<p>Asha and Ben leave through the same school gate. Asha walks 3 blocks to the east and 1 block to the north. Ben walks 6 blocks to the east and 2 to the north. Now someone asks: are the two close to each other?</p>
<p>You can give two honest answers. They walked in exactly the same direction, so in that sense they are identical. But when they stop, Ben is more than three blocks away from Asha, so in that sense they are far apart. Neither answer is wrong. They answer two different questions, one about the direction and one about the place.</p>
{scene('two friends leaving a school gate', '<p>Asha walks 3 blocks east and 1 north. Ben walks 6 east and 2 north. They walked in exactly the same direction (cosine says they are identical), but Ben went twice as far (Euclidean distance says they are apart). Which answer is right depends on whether you care about direction or end point.</p>')}
<p>With embeddings we face the same question every time. A text has become a list of numbers, and such a list can be read in two ways. It is a point, the place where you end up if you follow all the numbers. It is also an arrow that starts at zero and points to that place, and an arrow has a direction and a length.</p>
<h3>Why the search depends on it</h3>
<p>A search for the nearest texts needs a rule that says what near means. Such a rule is called a measure, and there are two kinds. A similarity says how alike two vectors are, so a larger number is better. A distance says how far apart they are, so a smaller number is better. Mixing the two up is one of the most frequent beginner mistakes, and it is easy to recognise: the search returns the worst results first.</p>
<p>The choice of the measure changes the results. In this chapter you will see three pages and one question, and the winner depends only on the rule. All three pages are the same, the numbers are the same, and still another page is in first place.</p>
{wwh('A similarity measure says how alike two vectors are (bigger is closer). A distance measure says how far apart they are (smaller is closer).',
     'The search index ranks results with this measure, so it must match how the embedding model was trained.',
     'Read the embedding model card. Most text models are trained for cosine similarity. Normalise vectors to length 1 and cosine, dot product and Euclidean distance all agree.')}
<h3>What does the direction mean for a text</h3>
<p>For text the direction is nearly always what we want. It describes the mixture of subjects: much about money, a little about delivery. The length is mostly an accident of the model. In some models it depends on how long the text is or how frequent its words are. If you compared the places instead of the directions, two texts about the same subject could be far apart only because one of them is longer.</p>
<p>That is why cosine similarity, which looks only at the direction, is the usual choice for texts. But there are good reasons to know the others as well. The database asks you to choose one when you create an index, some of them are faster to calculate, and some models were trained for another one.</p>
''', kw=['similarity', 'distance', 'nearest neighbour', 'metric', 'cosine', 'Euclidean'])

K.lesson('measures', 'Cosine, dot product, Euclidean and Manhattan', f'''
<h3>One question and three pages</h3>
<p>We work with vectors of only two numbers, because then you can draw them on paper. The question is the arrow (3, 1): three to the right and one up. Page A is (2, 2), page B is (3, −1), and page C is (6, 2). Take a sheet of squared paper and draw them. You will see that C lies exactly on the line of the question, only twice as far out. A points a little higher, and B points below.</p>
<h3>The dot product, multiply and add</h3>
<p>The first measure is the easiest to calculate. You multiply the first numbers with each other, then the second numbers, and add up. For the question and page A that is 3 × 2 + 1 × 2 = 8. For page B it is 3 × 3 + 1 × (−1) = 8. For page C it is 3 × 6 + 1 × 2 = 20.</p>
<p>Why does this say anything about similarity? If both vectors have a large number in the same place, the product is large and adds a lot. If one has a large number where the other has zero, nothing is added. If the signs are opposite, something is subtracted. So the dot product rewards agreement.</p>
<p>It also rewards size. Page C gets 20 instead of 8, and part of this comes only from its length. If you doubled all numbers of page A, its result would double too, although its meaning has not changed.</p>
<h3>Cosine, the direction alone</h3>
<p>To remove the influence of the length, we divide by both lengths. The length of an arrow follows from the theorem of Pythagoras. For the question it is &radic;(3² + 1²) = &radic;10 = 3.162. For page A it is &radic;(2² + 2²) = &radic;8 = 2.828.</p>
<p>So the cosine similarity of the question and page A is 8 ÷ (3.162 × 2.828) = 0.894. For page B the length is also 3.162, and we get 8 ÷ 10 = 0.8. For page C the length is &radic;40 = 6.325, and we get 20 ÷ (3.162 × 6.325) = 1. The value 1 is the maximum. It says that the two arrows point in exactly the same direction, and that is what we saw on the paper.</p>
<p>A cosine of 0 means a right angle, which for texts means nothing in common. A cosine of −1 means the opposite direction. With text embeddings you will rarely see negative values. Many models even give 0.6 or 0.7 for texts that have nothing to do with each other. So do not ask whether 0.7 is high. Ask whether it is higher than the others from the same model.</p>
<h3>The two distances</h3>
<p>The Euclidean distance is what you would measure with a ruler between the two points. The difference between the question and page A is 1 to the side and 1 up, so the distance is &radic;(1² + 1²) = 1.414. For page C the differences are 3 and 1, and the distance is &radic;10 = 3.162. It is often called L2.</p>
<p>The Manhattan distance adds the differences without squares: 1 + 1 = 2 for page A and 3 + 1 = 4 for page C. It is named after the streets of Manhattan, where you cannot walk diagonally through the houses. It is often called L1.</p>
{fxs(fx('Cosine similarity', 'cos(a, b) = (a &middot; b) / (|a| |b|)', 'From &minus;1 to 1. Ignores length.', key=True),
     fx('Dot product', 'a &middot; b = &Sigma; a<sub>i</sub> b<sub>i</sub>', 'Rewards long vectors. Fastest to compute.'),
     fx('Euclidean (L2) distance', '|a &minus; b| = &radic;( &Sigma; (a<sub>i</sub> &minus; b<sub>i</sub>)<sup>2</sup> )', 'Straight line gap between the tips.'),
     fx('Manhattan (L1) distance', '&Sigma; |a<sub>i</sub> &minus; b<sub>i</sub>|', 'City block distance.'))}
<h3>Watch the winner change</h3>
<p>The animation draws the arrows and calculates one page per step. Play it first with cosine similarity. Then change the measure to the Euclidean distance and play it again.</p>
{viz('rgdist')}
<p>With cosine similarity the order is C, A, B, because C points in the same direction as the question. With the Euclidean distance A wins, and C, which had a perfect 1.000 before, comes last. The page did not change. Only our idea of near did.</p>
<h3>All four at once</h3>
<p>The program calculates the four measures for the three pages. The numbers from our calculation should appear again.</p>
{run('four')}
<p>Look at A and B in the column of the dot product. Both have 8, so this measure cannot say which of them is better. In the Manhattan column they are equal too, with 2. Only cosine and the Euclidean distance separate them, and both prefer A. Whenever two results have exactly the same value, the database decides by chance, or by the order of storage. With hundreds of dimensions such ties hardly ever happen.</p>
{ts('metrics.ts', METRIC_TS, {2: 'Multiply matching numbers and add them up.', 6: 'Cosine divides the dot product by both lengths.', 11: 'Hamming counts positions where two bit strings differ.'})}
<p>The TypeScript version confirms the numbers for page C and adds one more function, the Hamming distance, which compares two rows of zeros and ones. We come back to it in the lesson about binary vectors.</p>
''', kw=['cosine similarity', 'dot product', 'inner product', 'Euclidean distance', 'L2', 'Manhattan distance', 'L1', 'angle'])

K.lesson('normal', 'Normalise once, and they all agree', f'''
<h3>Bringing everybody to the same length</h3>
<p>Before a singing competition, the sound engineer sets every microphone to the same volume. After that nobody can win by being louder. Only the voice counts.</p>
<p>We can do the same with vectors. We divide each number of a vector by its length. The direction stays, and the new length is exactly 1. This is called normalising, and the result is called a unit vector. The vector (3, 1) has the length 3.162, so it becomes (0.949, 0.316). Check it: 0.949² + 0.316² is 0.9 + 0.1, and that is 1.</p>
<h3>Why the measures now agree</h3>
<p>With cosine similarity we divided by both lengths. If both lengths are 1, there is nothing left to divide. So the dot product of two unit vectors is already the cosine. We save two square roots and a division for each comparison.</p>
<p>With the Euclidean distance something similar happens. The squared distance of two vectors is |a|² + |b|² − 2 times their dot product. This is the same rule as (a − b)² = a² + b² − 2ab from school. With lengths of 1 this becomes 1 + 1 − 2 cos, so 2 − 2 cos.</p>
{fx('Unit vectors link the measures', '|a &minus; b|<sup>2</sup> = 2 &minus; 2 cos(a, b)  when |a| = |b| = 1', 'So ranking by Euclidean distance equals ranking by cosine similarity.', key=True)}
<p>Read what this means for the order of results. If the cosine becomes larger, the distance becomes smaller, always, without exception. The document with the highest cosine is therefore also the one with the smallest distance. The three measures give different numbers and the same ranking.</p>
<p>The program normalises the question and the three pages and checks both statements.</p>
{run('unit')}
<p>In each line the last two numbers agree: 0.2111 twice for page A, 0.4000 twice for page B. The Euclidean distance now puts C first with 0.0000, although it was last before. The question (3, 1) and page C (6, 2) have become the same unit vector. They always had the same direction, and now their different lengths are gone.</p>
<h3>What you do with this in practice</h3>
<p>The usual procedure follows directly. You normalise each vector once, when you store it, and you normalise the question. During the search the database uses the dot product, the fastest of the operations. One comparison saves only a few billionths of a second, but a large search makes millions of comparisons.</p>
<p>Many services already return normalised vectors, and OpenAI is one of them. You can test it in one line: calculate the length of a few vectors. If it is 1.000 each time, you have nothing to do.</p>
<p>One point is often forgotten. If you shorten a Matryoshka vector or calculate the average of several vectors, the result no longer has the length 1. Normalise it again.</p>
<h3>When you should leave the length alone</h3>
<p>In some systems the length carries a meaning. A recommendation system may learn long vectors for films that nearly everybody likes and short ones for films with a small audience. With the dot product the popular film gets a natural bonus. If you normalise, this knowledge disappears. A few text models were also trained in this way. So the rule is not &ldquo;always normalise&rdquo;. It is &ldquo;do what the model card says&rdquo;.</p>
{note('If your model was trained with dot product and does not normalise (some are), do not normalise its vectors yourself. Vector length then carries meaning, for example popularity or confidence. Follow the model card.', 'warn')}
''', kw=['normalisation', 'unit vector', 'L2 normalise', 'equivalence', 'dot product equals cosine'])

K.lesson('pgvector', 'Distance operators in pgvector', f'''
<h3>Four signs for four measures</h3>
<p>PostgreSQL does not know by itself how to compare vectors. The extension pgvector teaches it a new column type and a small family of operators. An operator is a sign between two values, like the plus sign. The sign <code>&lt;=&gt;</code> stands for cosine distance, <code>&lt;-&gt;</code> for the Euclidean distance, <code>&lt;#&gt;</code> for the dot product and <code>&lt;+&gt;</code> for the Manhattan distance.</p>
<p>All of them return distances, so smaller is always better. That is not a matter of taste. In a database you sort with ORDER BY, and the normal order begins with the smallest value. The indexes for vectors can only deliver results in this order as well. So everything had to be turned into a distance.</p>
<p>For cosine this is simple: the cosine distance is 1 minus the cosine similarity. The same direction gives 0, a right angle gives 1. For the dot product there is a trick that surprises everyone the first time. The operator returns it with a minus sign. The largest product, 20, becomes −20, and −20 is the smallest number and comes first.</p>
{table(['Operator', 'Measure', 'Index operator class', 'Smaller means'], [
    ['&lt;-&gt;', 'Euclidean (L2) distance', 'vector_l2_ops', 'Closer'],
    ['&lt;#&gt;', 'Negative inner product', 'vector_ip_ops', 'Bigger dot product'],
    ['&lt;=&gt;', 'Cosine distance (1 &minus; cosine)', 'vector_cosine_ops', 'Closer in angle'],
    ['&lt;+&gt;', 'Manhattan (L1) distance', 'vector_l1_ops', 'Closer'],
    ['&lt;~&gt;', 'Hamming distance (bit)', 'bit_hamming_ops', 'Fewer different bits'],
    ['&lt;%&gt;', 'Jaccard distance (bit)', 'bit_jaccard_ops', 'More shared 1 bits']])}
<p>The third column of the table will become important when we build indexes. Every index is made for exactly one of these measures. The last two rows are for binary vectors, which are the subject of the next lesson.</p>
<h3>The same numbers in a real database</h3>
<p>The first query compares the question (3, 1) with page C, the vector (6, 2), using all four operators. You know all results from the second lesson. Predict them before you press Step.</p>
{pg('Every distance operator', OPS, {4: 'Euclidean distance between the tips: about 3.162.', 5: 'Minus the dot product: minus 20.', 6: 'The arrows point the same way, so cosine distance is 0.', 10: 'l2_normalize scales a vector to length 1.'})}
<p>The Euclidean distance is 3.162, the negative dot product is −20, the cosine distance is 0 and the Manhattan distance is 4. The second query shows three useful functions. The vector (3, 4) has the length 5, because 3² + 4² = 25. Normalised, it becomes (0.6, 0.8). And the dot product of (1, 2) and (3, 4) is 3 + 8 = 11.</p>
<h3>Sorting a table by similarity</h3>
<p>Now the three pages are in a table, and we ask as a RAG system would ask: which ones are closest to the question.</p>
{pg('Rank pages three ways', RANK, {2: 'round needs numeric, so the distance is cast first.', 7: 'ORDER BY the operator is what an index can speed up.', 10: 'A different measure, a different winner.', 13: 'Similarity = 1 minus cosine distance.'}, setup_sql=PAGES)}
<p>The first result has the order C, A, B, from the smallest cosine distance to the largest. The second statement asks for the single nearest page with the other operator and receives A. In a small example this is a curiosity. In a real system it is a mistake that can go unnoticed for months, because each of the two queries returns something reasonable.</p>
<p>The third statement turns the distance back into a similarity with 1 minus the value. People find 0.894 easier to understand than 0.106, so you often do this when you show the number to somebody. Do it only in the SELECT part. If you write ORDER BY 1 − distance DESC, the order is right, but PostgreSQL cannot use the index any more and compares the question with every row.</p>
<h3>Your turn</h3>
<p>The task asks for the largest dot product first. Think of the minus sign before you decide about the direction of sorting.</p>
{pglab('Nearest by dot product', 'Return the <b>name</b> of every page ordered from the <b>largest dot product</b> with <code>[3,1]</code> to the smallest. Use the inner product operator so that an index could help.',
       "SELECT name FROM pages\nORDER BY name;", "SELECT name FROM pages\nORDER BY embedding <#> '[3,1]';", setup_sql=PAGES, hint='The negative inner product sorts the biggest dot product first when you order ascending.')}
<p>If your list is the wrong way round, you have added DESC. The operator has already turned the order around, so the normal ascending order is right.</p>
''', kw=['pgvector operators', '<->', '<=>', '<#>', '<+>', 'cosine distance', 'negative inner product', 'vector_cosine_ops', 'operator class'])

K.lesson('binary', 'Binary vectors, Hamming and Jaccard', f'''
<h3>A questionnaire with yes and no</h3>
<p>Two people fill in a questionnaire with 1,000 questions, each with a scale from −10 to 10. To compare them exactly you would have to look at 1,000 differences. But suppose you only note for each question whether the answer was positive or negative. You lose much detail. Yet if two people agree in 950 of 1,000 signs, they are most probably very similar, and you can see that at a glance.</p>
<p>This is the idea of binary vectors. Each number becomes a single bit: 1 if it is positive, 0 if it is not. A normal number takes 32 bits, so the vector becomes 32 times smaller. A vector with 1,024 numbers shrinks from 4,096 bytes to 128 bytes. The method is called binary quantisation.</p>
<h3>Counting differences</h3>
<p>To compare two rows of bits, we count the places where they differ. This is the Hamming distance, named after the mathematician Richard Hamming, who used it in 1950 to find errors in stored data. For 1011 and 1110 we go through the places: 1 and 1 are equal, 0 and 1 are different, 1 and 1 are equal, 1 and 0 are different. The distance is 2.</p>
<p>A processor can do this for 64 places in a single step and then count the ones with another. For this reason a computer can compare millions of such vectors in the time in which it would compare perhaps a hundred thousand normal ones.</p>
<p>The second measure for bits is the Jaccard distance. It is meant for cases where only the ones are interesting, for example a list of tags. We count the places where both have a 1 and divide by the places where at least one of them has a 1. For our two rows, places one and three are common, and all four places have a 1 in at least one row. So the similarity is 2 ÷ 4 = 0.5, and the distance is 1 − 0.5 = 0.5.</p>
{pg('Hamming, Jaccard and binary_quantize', BITS, {2: 'Bits 1011 and 1110 differ in 2 positions.', 3: 'Jaccard distance is 1 minus shared ones over all ones.', 6: 'Positive numbers become 1, others 0.'})}
<p>The first result shows both numbers, 2 and 0.500. The second statement turns the vector (0.5, −0.2, 0.1, −0.9) into bits. The two positive numbers become 1, and the two negative ones 0, so the result is 1010. Notice what has been lost: the strong −0.9 and the weak −0.2 are now the same.</p>
<h3>A rough search followed by an exact one</h3>
<p>Because so much is lost, nobody relies on the bits alone. The method is used in two stages. In the first stage the bits quickly find 200 candidates out of ten million. In the second stage only these 200 are compared with the full vectors and sorted properly. The first stage may put the best document in place 37 without any harm. It only must not lose it. The chapter on quantisation builds this and measures how often it goes wrong.</p>
<p>It works well with long vectors, from about 1,000 dimensions on. With only 100 dimensions there are too few signs to separate the documents.</p>
<h3>Why many dimensions behave strangely</h3>
<p>There is another surprise in high dimensions, and it concerns all measures. In a room you clearly notice who stands near you and who stands far away. The next program makes 300 random points, first in 2 dimensions and then in more and more, and compares the nearest with the farthest one.</p>
{run('curse')}
<p>In 2 dimensions the farthest point is 26 times as far away as the nearest. In 10 dimensions it is less than 4 times, and in 1,000 dimensions only 1.1 times. All points are nearly equally far away, and the word neighbour has almost lost its meaning.</p>
<p>The reason lies in the addition. A distance in 1,000 dimensions is a sum of 1,000 small random differences. Sometimes they are large and sometimes small, and in such a long sum this evens out. With 100 coins you nearly always throw about 50 heads, too.</p>
{deep('Why distance gets strange in high dimensions', '<p>In two or three dimensions some points are clearly near and others far. In hundreds of dimensions, random points end up almost the same distance from each other. This is part of the curse of dimensionality, studied by Aggarwal, Hinneburg and Keim in 2001. Real embeddings are not random, so meaningful neighbours still stand out, but it explains why approximate indexes and good embedding models both matter. The program shows the ratio between the farthest and nearest random point shrinking as dimensions grow.</p>')}
<p>Real embeddings are not random, and that is what saves the search. Texts about the same subject lie together in groups, so there are real neighbours. But the effect explains two things that you will meet in the coming chapters: why the similarities of quite different texts often lie so close together, and why it is hard to divide such a space into clean regions.</p>
''', kw=['binary quantization', 'Hamming distance', 'Jaccard distance', 'bit vectors', 'curse of dimensionality'])

K.lesson('choose', 'Choosing the measure', f'''
<h3>Ask the model first</h3>
<p>After so many measures the decision is pleasantly short. The model was trained with one of them, and during the training its vectors were arranged so that this measure gives the right order. If you use another one, you look at a map through the wrong glasses. The model card names the measure. For text models it is nearly always the cosine.</p>
<p>If the vectors have the length 1, you are free to choose between cosine and dot product, because the ranking is the same. Then choose what is faster in your database. In pgvector this is the inner product.</p>
<p>If the length means something, for example in recommendations, take the dot product without normalising. For places on a map, for measured values from sensors or for some image features, the actual distance counts, so take the Euclidean one. And for bits there is Hamming.</p>
{versus('Which measure when', ['', 'Cosine', 'Dot / inner product', 'Euclidean', 'Hamming'], [
    ['Typical use', 'Text embeddings', 'Normalised vectors, recommendation scores', 'Image features, coordinates', 'Binary codes'],
    ['Length matters', 'No', 'Yes', 'Yes', 'Not applicable'],
    ['Speed', 'Fast', 'Fastest', 'Fast', 'Very fast'],
    ['pgvector', '&lt;=&gt;', '&lt;#&gt;', '&lt;-&gt;', '&lt;~&gt;'],
    ['Pinecone metric', 'cosine', 'dotproduct', 'euclidean', 'not offered']],
    'Match the model card. Normalise, then dot product and cosine are the same.')}
<h3>The index must know it too</h3>
<p>An index is a prepared path through the vectors, and it was laid out for one measure. An index for cosine distance has connected those vectors that have similar directions. For a question about Euclidean distance these connections are of no use.</p>
<p>pgvector takes this seriously. If the operator in your query does not fit the index, the index is simply ignored. The query still gives the correct result, only it compares the question with every single row. In your test with 1,000 rows this takes two milliseconds and nobody notices. With five million rows in production it takes many seconds. So look at the query plan with EXPLAIN after you have created an index, and check that its name appears there.</p>
{note('The index operator class must match the query operator. An HNSW index with vector_cosine_ops helps ORDER BY embedding &lt;=&gt; q, but not ORDER BY embedding &lt;-&gt; q.', 'exam')}
<h3>Two wrong beliefs</h3>
<p>The first is that a similarity of 0.8 is good. There is no such general limit. In one model unrelated texts lie at 0.1, in another at 0.7. If you need a limit below which the system says &ldquo;I found nothing&rdquo;, take 50 questions with an answer and 50 without, look at the values, and set the limit between the two groups. Repeat this when you change the model.</p>
<p>The second is that the exact measure makes a great difference. With normalised vectors, cosine, dot product and Euclidean distance give the same list. Teams sometimes spend a week comparing them and find no difference, because there cannot be one. The week would be better spent on the chunks or on the choice of the model.</p>
''', kw=['choosing a metric', 'model card', 'index operator class', 'Pinecone metric', 'FAISS metric'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>What the numbers begin to tell you</h3>
<p>In the beginning you use cosine because everybody says so. Later you can explain why the result does not change when you use the dot product, and you know the case in which it does. At some point you see a list of similarities such as 0.71, 0.70, 0.70, 0.69 and understand without a test that this search did not really find anything, because nothing stands out.</p>
<p>Experts go one step further and look at the whole cloud of vectors. In many models the vectors do not fill the space evenly. They all point roughly into the same region, like a flock of birds, and this is why unrelated texts get such high values. This is called anisotropy. Another effect is called hubness: some vectors turn up as a neighbour of almost everything. If the same useless chunk appears in every second answer, it may be such a hub, and it helps to look at it and remove or rewrite it.</p>
{ladder(
    '<p>Arrows that point the same way mean similar things.</p>',
    '<p>Cosine, dot, Euclidean and Manhattan, normalisation, pgvector operators.</p>',
    '<p>Matching the model, index operator classes, binary vectors with Hamming, re-scoring.</p>',
    '<p>Curse of dimensionality, hubness and anisotropy in embedding spaces, learned metrics.</p>')}
{grow('Compute cosine by hand.', 'Query pgvector with the right operator.', 'Choose measures and indexes for a production system.')}
<h3>Look at your own vectors</h3>
<p>In the following task you check with real embeddings what you have seen here with two numbers. The most interesting moment is the length. Only when you have printed it do you know whether the three measures have to agree.</p>
{lab('Measure your own embeddings', 'Embed five sentences with any model from the last chapter. Compute cosine, dot product and Euclidean distance between the first sentence and the rest. Check whether the vectors already have length 1 (print their norms) and whether the three rankings agree.')}
''', kw=['beginner', 'expert', 'hubness', 'anisotropy'])

K.lesson('recap', 'Chapter summary', f'''
<p>A vector is a direction and a length. Cosine looks at the direction, the dot product at both, and the distances look at the end points. If all vectors have the length 1, the three most important measures give the same order. Choose the measure that the model was trained with, and use the same one in the index and in the query.</p>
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
