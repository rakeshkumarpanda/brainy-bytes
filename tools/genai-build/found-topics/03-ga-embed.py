# Foundations 1.3: embeddings. Checked against Mikolov et al. (word2vec, 2013, the king minus man plus woman analogy),
# Pennington et al. (GloVe, 2014), Reimers and Gurevych, "Sentence-BERT" (2019), the Sentence-Transformers model card
# for all-MiniLM-L6-v2 (384 dimensions), OpenAI's text-embedding-3 announcement (January 2024: 1,536 and 3,072
# dimensions, shortening supported), Kusupati et al., "Matryoshka Representation Learning" (NeurIPS 2022), the
# Anthropic documentation page on embeddings (which points to Voyage AI as an embeddings provider) and the MTEB
# benchmark paper by Muennighoff et al. (2022).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene, frac, sqrt
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, stack, setup

chapter('ga-embed')
K = Kit()

K.code('lookup', r'''
# An embedding table is just a big matrix: one row of numbers per token id
import numpy as np

vocab = {"the": 0, "cat": 1, "dog": 2, "car": 3}
rng = np.random.default_rng(0)
E = rng.normal(size=(len(vocab), 4)).round(2)   # 4 tokens, 4 numbers each (real models: 100k tokens, 4096+ numbers)

ids = [vocab[w] for w in "the cat".split()]
print("token ids:", ids)
print("their vectors:\n", E[ids])                # looking up rows is all an embedding layer does
print("table shape:", E.shape, "->", E.size, "learned numbers")
''')

K.code('cosine', r'''
# Cosine similarity: how much two vectors point the same way (1 same, 0 unrelated, -1 opposite)
import numpy as np

v = {"cat": np.array([0.9, 0.3, 0.1]), "dog": np.array([0.85, 0.4, 0.05]),
     "car": np.array([0.1, 0.2, 0.95]), "kitten": np.array([1.8, 0.6, 0.2])}

def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

for other in ["dog", "car", "kitten"]:
    print(f"cos(cat, {other:6s}) = {cosine(v['cat'], v[other]):.3f}")
print("kitten is twice as long as cat but points the same way, so cosine is 1.0")
print("dot product cat.kitten =", round(float(v["cat"] @ v["kitten"]), 3), "(changes with length)")
''')

K.code('analogy', r'''
# The famous analogy: king - man + woman lands near queen (tiny made up 3 number vectors)
import numpy as np

w = {"king": [0.9, 0.8, 0.1], "queen": [0.9, 0.1, 0.8], "man": [0.2, 0.9, 0.1],
     "woman": [0.2, 0.1, 0.9], "apple": [0.1, 0.4, 0.4]}
w = {k: np.array(x) for k, x in w.items()}
target = w["king"] - w["man"] + w["woman"]
cos = lambda a, b: float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
ranked = sorted(((cos(target, x), k) for k, x in w.items() if k not in ("king", "man", "woman")), reverse=True)
for score, k in ranked:
    print(f"{k:6s} {score:.3f}")
''')

K.code('search', r'''
# Semantic search in five lines: embed, compare by cosine, sort (made up 4 number sentence vectors)
import numpy as np

docs = {
    "How do I reset my password?":          [0.9, 0.1, 0.0, 0.2],
    "Steps to change your login password":  [0.85, 0.15, 0.05, 0.3],
    "Our office opening hours":             [0.05, 0.9, 0.1, 0.0],
    "Refund policy for damaged items":      [0.1, 0.1, 0.9, 0.1],
}
query = np.array([0.88, 0.12, 0.02, 0.25])         # "forgot my password"
M = np.array(list(docs.values()))
M = M / np.linalg.norm(M, axis=1, keepdims=True)   # normalise once, then cosine is a plain dot product
q = query / np.linalg.norm(query)
scores = M @ q
for i in np.argsort(-scores):
    print(f"{scores[i]:.3f}  {list(docs)[i]}")
''')

ST_CODE = '''from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")      # small open model, 384 numbers per text
docs = ["How do I reset my password?", "Our office opening hours"]
emb = model.encode(docs, normalize_embeddings=True)
query = model.encode("forgot my login", normalize_embeddings=True)
print(emb.shape)            # (2, 384)
print(emb @ query)          # cosine scores, higher is closer'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Embeddings: turning tokens into numbers with meaning', f'''
{talk('A neural network can only do arithmetic, so every token must become a list of numbers. That list is called an embedding, or a vector. At first the numbers are random. During training they are nudged again and again so that tokens used in similar ways end up with similar numbers. After training, cat and dog sit close together, and car sits far away. You can think of each embedding as an arrow in a space with hundreds or thousands of directions. The direction of the arrow carries meaning. An embedding layer is simply a big table with one row per token in the vocabulary, and looking up a token means reading its row.')}
{wwh('An embedding is a list of numbers (a vector) that represents a token, a sentence or a whole document, so that similar meanings get similar vectors.',
     'Computers cannot compare meanings of words directly, but they can compare vectors very fast. Embeddings power search, recommendations, clustering and the first layer of every LLM.',
     'A model learns the vectors from huge amounts of text by predicting words from their neighbours, so words that appear in similar places get similar vectors.')}
{run('lookup')}
{scene('a supermarket map', '<p>In a supermarket, apples sit near bananas and far from washing powder. If you only knew the shelf position of each item, you could still guess which items are related. Embeddings are a shelf map for meanings, except the shop has hundreds of aisles in different directions at once.</p>')}
''', kw=['embedding', 'vector', 'embedding table', 'embedding layer', 'dimensions', 'distributional hypothesis'])

K.lesson('cos', 'Measuring closeness: dot product and cosine similarity', f'''
{talk('To compare two embeddings we usually measure the angle between their arrows. The cosine of that angle is one when they point the same way, zero when they are at right angles and minus one when they point in opposite directions. To compute it, multiply the two vectors number by number, add up the products, which gives the dot product, and divide by the two lengths. Cosine ignores length, so a long arrow and a short arrow in the same direction count as identical. Many systems normalise every vector to length one first, and then cosine is just the dot product, which is very fast. Play with the animation and type your own words and coordinates.')}
{viz('gaembed')}
{fxs(fx('Dot product', 'a &middot; b = a<sub>1</sub>b<sub>1</sub> + a<sub>2</sub>b<sub>2</sub> + ... + a<sub>n</sub>b<sub>n</sub>', 'Large when the vectors are long and point the same way.'),
     fx('Cosine similarity', f'cos(a, b) = {frac("a &middot; b", "|a| |b|")}', 'Between &minus;1 and 1. Only the direction matters, not the length.', key=True),
     fx('Euclidean distance', f'd(a, b) = {sqrt("&sum; (a<sub>i</sub> &minus; b<sub>i</sub>)<sup>2</sup>")}', 'Straight line distance. For unit length vectors it ranks results the same way as cosine.'))}
{run('cosine')}
{note('For vectors of length one, cosine similarity and dot product are the same number, and Euclidean distance gives the same ranking. Normalise once and use the fast dot product.', 'tip')}
''', kw=['cosine similarity', 'dot product', 'Euclidean distance', 'normalise', 'unit vector', 'angle'])

K.lesson('analogy', 'Directions with meaning: the king and queen analogy', f'''
{talk('In 2013 Tomas Mikolov and colleagues at Google trained word2vec and noticed something striking. If you take the vector for king, subtract man and add woman, the nearest word is queen. Directions in the space capture relationships such as male to female, or country to capital. The program below shows the arithmetic with made up three number vectors. Real analogies are noisier than the famous example suggests, and they also reveal social biases that were in the training text, for example jobs linked to one gender. The NLP subject builds word2vec and GloVe from scratch.')}
{run('analogy')}
{fx('Analogy by vector arithmetic', 'king &minus; man + woman &asymp; queen', 'Find the word whose vector has the highest cosine with the result, leaving out the three input words.')}
{see('nlp', 'nn-word2vec', 'Word2vec in the NLP subject', 'Skip-gram, the softmax and how the vectors are actually learned, step by step.')}
{note('Word vectors learn the biases of their training text, such as stereotypes about jobs and gender. Test for them before using embeddings to rank people.', 'warn')}
''', kw=['word2vec', 'analogy', 'king queen', 'Mikolov 2013', 'GloVe', 'bias in embeddings'])

K.lesson('context', 'Static versus contextual embeddings', f'''
{talk('Word2vec gives each word one fixed vector, a static embedding. But the word bank means something different in river bank and bank loan. Inside a transformer, the embedding of each token is updated layer by layer using the other tokens around it, so by the top layers bank near river and bank near loan have different vectors. These are contextual embeddings, and they are a big reason LLMs understand language so well. For search we usually want one vector for a whole sentence or passage. Sentence embedding models, such as Sentence-BERT from 2019, are trained so that texts with the same meaning get close vectors even when they share no words.')}
{versus('Kinds of embeddings', ['', 'Static word', 'Contextual token', 'Sentence or document'], [
    ['One vector per', 'Word type, always the same', 'Token in this exact sentence', 'Whole text'],
    ['Example models', 'word2vec, GloVe, fastText', 'Hidden states inside any transformer', 'Sentence-Transformers, Voyage, OpenAI text-embedding-3'],
    ['“bank” in two sentences', 'Same vector', 'Different vectors', 'Each whole sentence gets its own vector'],
    ['Main use', 'Older NLP, analysis', 'Inside LLMs', 'Search, RAG, clustering, deduplication']],
    'For search and retrieval you want a sentence or document embedding model.')}
''', kw=['static embedding', 'contextual embedding', 'polysemy', 'Sentence-BERT', 'sentence embedding', 'mean pooling'])

K.lesson('search', 'Embeddings for search, and choosing a model', f'''
{talk('Semantic search means finding text by meaning, not by matching words. You embed every document once and store the vectors. When a question arrives, you embed it with the same model and return the documents with the highest cosine similarity. A user who types forgot my login finds a page called Steps to change your password, even though the words barely overlap. This is the heart of retrieval augmented generation, which you build in the RAG section. When choosing an embedding model, look at the MTEB leaderboard, the number of dimensions, the longest text it accepts, price and whether you can run it yourself. Anthropic does not make its own embedding model and its documentation points to Voyage AI. Some newer models are trained so that you can cut the vector short and keep most of the quality, a trick called Matryoshka embeddings.')}
{run('search')}
{show('embed_local.py (open model on your own computer)', ST_CODE, {1: 'pip install sentence-transformers. It downloads the model the first time.', 3: 'all-MiniLM-L6-v2 is small and fast, with 384 dimensions.', 5: 'normalize_embeddings makes every vector length one.', 8: 'With unit vectors the dot product is the cosine similarity.'})}
{stack([
    ['Sentence-Transformers (open)', 'Free models you run locally, such as all-MiniLM-L6-v2 (384 dims)', 'Learning, privacy, no per call cost'],
    ['Voyage AI', 'Hosted embedding models, also for code and finance', 'Used with Claude, strong retrieval quality'],
    ['OpenAI text-embedding-3', 'Hosted, 1,536 (small) or 3,072 (large) dims, can be shortened', 'Teams already on OpenAI'],
    ['Cohere Embed', 'Hosted, many languages', 'Multilingual search'],
    ['MTEB leaderboard', 'A public benchmark of embedding models', 'Comparing quality before you choose']])}
{note('Always embed the documents and the questions with the same model. Vectors from two different models live in different spaces and cannot be compared.', 'warn')}
''', kw=['semantic search', 'embedding model', 'MTEB', 'Voyage AI', 'text-embedding-3', 'all-MiniLM-L6-v2', 'Matryoshka embeddings', 'dimensions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that embeddings turn words into numbers with meaning, and that similar things get close numbers. A student computes cosine similarity and runs semantic search. A professional picks embedding models with benchmarks, normalises vectors, stores them in a vector database and watches retrieval quality. An expert trains embedding models with contrastive learning, studies anisotropy and bias, and compresses vectors for billion scale search.')}
{ladder(
    '<p>Every word or sentence becomes a list of numbers, like an address on a meaning map. Close addresses mean similar meanings.</p>',
    '<p>Embedding tables map token ids to vectors. Cosine similarity compares directions. Static (word2vec) and contextual (transformer) embeddings differ.</p>',
    '<p>Pick a sentence embedding model from MTEB, normalise, store in a vector database, use the same model for queries and documents, and evaluate retrieval with real questions.</p>',
    '<p>Contrastive training (InfoNCE with hard negatives), Matryoshka representations, quantised and binary vectors, anisotropy of embedding spaces, and bias measurement.</p>')}
{grow('Explain embeddings and cosine similarity.', 'Build semantic search with an embedding model.', 'Choose, tune and evaluate embeddings for production retrieval.')}
''', kw=['beginner', 'expert', 'contrastive learning', 'InfoNCE', 'hard negatives', 'binary quantization'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Embedding</b>: a vector that stands for a token or text. The embedding layer is a table with one row per token.',
    '<b>Cosine</b> = a &middot; b / (|a| |b|), from &minus;1 to 1. For unit vectors it equals the dot product.',
    '<b>Analogies</b>: king &minus; man + woman &asymp; queen (word2vec 2013). Embeddings also carry training data bias.',
    '<b>Static vs contextual</b>: one vector per word against one per token in context. Sentence models for search.',
    '<b>Semantic search</b>: embed documents once, embed the query with the same model, rank by cosine.',
    '<b>Choosing</b>: MTEB, dimensions (384 to 3,072), max length, price, local or hosted, Matryoshka shortening.'],
    'Foundations 2.1: the transformer, where embeddings meet attention.')}
{files('Two tasks: cosine similarity and top k search over a small set of vectors.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is an embedding?', ['A picture inside a web page', 'A list of numbers that represents meaning', 'A kind of token', 'An API key'], 1, 'Vectors.', 'Similar meanings get similar numbers.')
K.quiz('e', 'Cosine similarity of 1 means the two vectors…', ['Are at right angles', 'Point the same way', 'Point opposite ways', 'Have the same length'], 1, 'Angle zero.', 'Same direction, whatever their lengths.')
K.quiz('e', 'What does an embedding layer do with a token id?', ['Translates it', 'Looks up its row in a table of vectors', 'Counts its letters', 'Deletes it'], 1, 'A table lookup.', 'Each token id selects one row.')
K.quiz('m', 'Why must queries and documents use the same embedding model?', ['It is cheaper', 'Different models make vectors in different spaces that cannot be compared', 'It is the law', 'The vectors would be too long'], 1, 'Same map.', 'Cosine between two models’ vectors is meaningless.')
K.quiz('m', 'What is special about contextual embeddings?', ['They never change', 'The same word gets different vectors in different sentences', 'They have only 2 numbers', 'They are made by hand'], 1, 'River bank, bank loan.', 'Transformer layers mix in the surrounding tokens.')
K.quiz('m', 'If all vectors have length 1, cosine similarity equals…', ['Euclidean distance', 'The dot product', 'Zero', 'The vector length'], 1, 'Divide by 1 &times; 1.', 'So you can use a fast matrix multiply.')
K.quiz('m', 'Which public benchmark compares embedding models?', ['ImageNet', 'MTEB', 'GLUE only', 'MNIST'], 1, 'Massive Text Embedding Benchmark.', 'Muennighoff and colleagues, 2022.')
K.quiz('h', 'Which result does king &minus; man + woman most likely land near?', ['apple', 'queen', 'man', 'king'], 1, 'The gender direction.', 'Leave out the three input words when searching.')
K.quiz('h', 'What do Matryoshka embeddings allow?', ['Training without data', 'Cutting the vector shorter while keeping most of the quality', 'Infinite context', 'No normalisation'], 1, 'Nested dolls.', 'The first numbers carry the most information.')
K.quiz('h', 'Why can embeddings be risky for ranking job candidates?', ['They are slow', 'They can carry stereotypes from training text', 'They need GPUs', 'They are always random'], 1, 'Bias.', 'Test for bias before using them on people.')
K.quiz('x', 'In an interview: search finds “refund policy” for “money back”, but keyword search did not. Why?', ['Keyword search is broken', 'The embeddings of the two phrases point the same way though they share no words', 'The documents were tagged', 'Random luck'], 1, 'Meaning, not spelling.', 'This is the core benefit of semantic search.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'a = (1, 2), b = (3, 4). What is the dot product?', '11', 'Multiply pairs, then add.', ['1 &times; 3 = 3.', '2 &times; 4 = 8.', eq('3 + 8 = 11')], check=11)
K.calc('e', 'What is the length of the vector (3, 4)?', '5', 'Square root of the sum of squares.', ['3<sup>2</sup> + 4<sup>2</sup> = 25.', 'Square root of 25.', eq('5')], check=5)
K.calc('m', 'Cosine similarity of (1, 0) and (1, 1)? Round to 3 decimals.', '0.707', 'Dot over lengths.', ['Dot = 1.', 'Lengths 1 and &radic;2.', eq('1 / 1.414 &asymp; 0.707')], check=round(1 / 2 ** 0.5, 3))
K.calc('m', 'An embedding table has 50,000 tokens and 768 numbers per token. How many numbers is that?', '38400000', 'Rows times columns.', ['Rows: 50,000.', 'Columns: 768.', eq('50,000 &times; 768 = 38,400,000')], check=50000 * 768)
K.calc('m', 'Storing 1 million documents with 1,536 float32 numbers each (4 bytes). How many gigabytes? Use 1 GB = 1e9 bytes, round to 2 decimals.', '6.14', 'Count bytes.', ['1,000,000 &times; 1,536 = 1.536e9 numbers.', '&times; 4 bytes = 6.144e9 bytes.', eq('&asymp; 6.14 GB')], check=round(1e6 * 1536 * 4 / 1e9, 2))
K.calc('h', 'Cosine similarity of (2, 0, 1) and (1, 1, 0)? Round to 3 decimals.', '0.632', 'Dot over lengths.', ['Dot = 2 &times; 1 + 0 + 0 = 2.', 'Lengths &radic;5 &asymp; 2.236 and &radic;2 &asymp; 1.414.', eq('2 / 3.162 &asymp; 0.632')], check=round(2 / (5 ** 0.5 * 2 ** 0.5), 3))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cos_sim', 'e', 'Cosine similarity by hand',
         '<p>Write <code>cos_sim(a, b)</code> for two lists of numbers of the same length, without NumPy. Return the cosine similarity rounded to 3 decimals. If either vector is all zeros, return 0.0.</p>',
         '''
def cos_sim(a, b):
    # your code here
    pass
''', [('cos_sim([1, 0], [1, 1])', 0.707), ('cos_sim([1, 2], [2, 4])', 1.0), ('cos_sim([0, 0], [1, 1])', 0.0), ('cos_sim([1, 0], [-1, 0])', -1.0)],
         '''
def cos_sim(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return round(dot / (na * nb), 3)
''', 'Dot product over the product of the two lengths.', '<p>Every vector database computes this, usually millions of times per second with optimised code.</p>')
K.assign('top_k', 'm', 'Top k semantic search',
         '<p>Write <code>top_k(query, docs, k)</code>. docs is a dict from title to vector. Return the titles of the k documents with the highest cosine similarity to query, best first. Break ties by title in alphabetical order.</p>',
         '''
def top_k(query, docs, k):
    # your code here
    pass
''', [('top_k([1, 0], {"a": [1, 0], "b": [0, 1], "c": [1, 1]}, 2)', ['a', 'c']), ('top_k([0, 1], {"x": [2, 2], "y": [0, 5]}, 1)', ['y']), ('top_k([1, 1], {"p": [1, 1], "q": [2, 2]}, 2)', ['p', 'q'])],
         '''
def top_k(query, docs, k):
    def cos(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        return dot / (na * nb) if na and nb else 0.0
    ranked = sorted(docs, key=lambda t: (-round(cos(query, docs[t]), 9), t))
    return ranked[:k]
''', 'Score every document, sort by score descending then title, slice k.', '<p>This brute force search is exact. Vector databases use approximate indexes such as HNSW to do it fast at scale.</p>')

K.must('Embedding', 'A vector for a token or text. Embedding layer = table, one row per token id. Similar meaning, similar vector.')
K.must('Cosine', 'cos = a &middot; b / (|a| |b|), from &minus;1 to 1, ignores length. Unit vectors: cosine = dot product, same ranking as Euclidean.')
K.must('Analogy and bias', 'king &minus; man + woman &asymp; queen (word2vec, Mikolov 2013). Embeddings also carry stereotypes from training text.')
K.must('Static vs contextual', 'word2vec and GloVe give one vector per word. Transformers give one per token in context. Sentence models (Sentence-BERT 2019) give one per text.')
K.must('Search', 'Embed documents once, embed the query with the same model, rank by cosine. Choose with MTEB, dims, max length, price, local or hosted.')

T = K.topic(
    slug='ga-embed', topic='ga-embed', step=(1, 'What a language model is', 'ga-f1', 'What generative AI is, the tokens a model reads and the vectors that carry meaning.', 'How LLMs work'),
    title='Embeddings: vectors that carry meaning', short='Embeddings', badge='1.3', minutes=55,
    lead='How tokens become vectors, cosine similarity on your own words, the king and queen analogy, static against contextual embeddings, sentence embeddings for semantic search and how to choose an embedding model.',
    desc='embedding, vector, embedding table, cosine similarity, dot product, Euclidean distance, normalise, word2vec, analogy, GloVe, contextual embedding, Sentence-BERT, sentence embedding, semantic search, MTEB, Voyage AI, text-embedding-3, all-MiniLM-L6-v2, Matryoshka, bias',
    summary='Embedding tables, cosine similarity, analogies and bias, contextual and sentence embeddings, semantic search and model choice.',
    keywords=['embedding', 'cosine similarity', 'semantic search', 'word2vec', 'sentence embedding', 'MTEB'],
    recap='<p>Embeddings map text to vectors where direction carries meaning. Compare them with cosine similarity, and use sentence embedding models for search.</p>',
    added='2026-12-02')
