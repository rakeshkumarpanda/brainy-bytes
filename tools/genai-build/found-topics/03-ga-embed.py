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
<h3>The seating plan</h3>
<p>For a wedding with 80 guests somebody has to make a seating plan. The aunt who does this knows everybody. She puts the cousins who are all crazy about football next to one another. The two doctors at one table. The neighbour who only talks about her garden next to the uncle with the bees. In the end she has a sheet with a place for each person. And if you had never seen any of the guests, you could learn a lot from this sheet alone. Whoever sits close together has something in common.</p>
<p>A computer needs such a sheet for words. It cannot do anything with &ldquo;cat&rdquo;. It can only calculate. So each word gets a place, and a place is nothing but a few numbers. Two steps to the right, three to the front. If the plan is well made, then &ldquo;cat&rdquo; sits next to &ldquo;dog&rdquo;, and &ldquo;car&rdquo; sits at the other end of the hall.</p>
<p>This place, so the list of numbers, is called an embedding. The word means that something is embedded into a space.</p>
<h3>Who makes the plan</h3>
<p>Nobody. At the beginning all the guests are put anywhere, at random. Then the model reads. Whenever two words are used in similar sentences, &ldquo;I feed the ...&rdquo;, &ldquo;The ... is asleep on the sofa&rdquo;, they are moved a tiny bit closer to each other. After billions of such small pushes the cat sits next to the dog. Nobody has told the machine what an animal is.</p>
<p>A linguist put it like this in 1957: you know a word by the company it keeps.</p>
{wwh('An embedding is a list of numbers (a vector) that represents a token, a sentence or a whole document, so that similar meanings get similar vectors.',
     'Computers cannot compare meanings of words directly, but they can compare vectors very fast. Embeddings power search, recommendations, clustering and the first layer of every LLM.',
     'A model learns the vectors from huge amounts of text by predicting words from their neighbours, so words that appear in similar places get similar vectors.')}
{run('lookup')}
<h3>Looking at the small table</h3>
<p>There are four words and four numbers for each. In the computer this is a table with four rows. &ldquo;cat&rdquo; is number 0, so row 0: 0.13, −0.13, 0.64, 0.10. To look up a word means nothing more than to read out a row.</p>
<p>4 × 4 = 16 numbers that can be learned. In a real model there are 128,256 rows with 4,096 numbers each. The principle is precisely the same.</p>
<p>Do not look for a meaning in a single number. 0.64 does not mean &ldquo;furry&rdquo;. In a seating plan &ldquo;seat 4&rdquo; does not mean anything by itself either. Only when compared with the others does it say something.</p>
{scene('a supermarket map', '<p>In a supermarket, apples sit near bananas and far from washing powder. If you only knew the shelf position of each item, you could still guess which items are related. Embeddings are a shelf map for meanings, except the shop has hundreds of aisles in different directions at once.</p>')}
<h3>Why it takes so many numbers</h3>
<p>In a hall there are two directions, length and width. With this, one can put cats next to dogs. But where does &ldquo;lion&rdquo; go? It is an animal like the cat, but it is dangerous like &ldquo;thunderstorm&rdquo;, and it belongs to Africa like &ldquo;savannah&rdquo;. In two directions it cannot be close to all of them at the same time. With hundreds of directions it can. It is close to the cat in one respect, close to the thunderstorm in another. We cannot imagine such a space. The computer does not have to imagine it. It only does sums with longer lists.</p>
''', kw=['embedding', 'vector', 'embedding table', 'embedding layer', 'dimensions', 'distributional hypothesis'])

K.lesson('cos', 'Measuring closeness: dot product and cosine similarity', f'''
<h3>Two people pointing at a mountain</h3>
<p>Two hikers are standing side by side. &ldquo;Which mountain do you mean?&rdquo; Both stretch out an arm. If the arms point in the same direction, they mean the same one. It does not matter that one of them has long arms and the other short ones. Only the direction counts.</p>
<p>This is how one compares two embeddings. One regards each as an arrow and asks how large the angle between them is. For this there is a number, the cosine. 1 means the same direction. 0 means at a right angle, so nothing to do with each other. −1 means the opposite direction.</p>
{viz('gaembed')}
<h3>Calculating along with the animation</h3>
<p>Each word has only two numbers here, so that it can be drawn. The query is &ldquo;puppy&rdquo; at (0.8, 0.5). Compare it with &ldquo;dog&rdquo; at (0.85, 0.4).</p>
<p>First step: multiply the first numbers with each other, the second numbers with each other, and add.</p>
<p>0.8 × 0.85 + 0.5 × 0.4 = 0.68 + 0.20 = 0.88</p>
<p>This is called the dot product.</p>
<p>Second step: how long are the two arrows? With Pythagoras. For puppy the root of 0.64 + 0.25, that is 0.94. For dog the root of 0.7225 + 0.16, also 0.94.</p>
<p>Third step: divide.</p>
<p>0.88 ÷ (0.94 × 0.94) = 0.993 with the exact values</p>
<p>Nearly 1. With the cat it is 0.972, with the bus 0.853, with the car 0.616. And with the banana −0.312. It points away.</p>
<p>The ranking is right: dog, cat, bus, car, banana, apple. Now type &ldquo;car&rdquo; as the query. The bus moves to the top, and the animals slide down. And try the third suggestion. A kitten at (1.8, 0.6) is precisely twice as long as the cat at (0.9, 0.3). The cosine is 1.</p>
{fxs(fx('Dot product', 'a &middot; b = a<sub>1</sub>b<sub>1</sub> + a<sub>2</sub>b<sub>2</sub> + ... + a<sub>n</sub>b<sub>n</sub>', 'Large when the vectors are long and point the same way.'),
     fx('Cosine similarity', f'cos(a, b) = {frac("a &middot; b", "|a| |b|")}', 'Between &minus;1 and 1. Only the direction matters, not the length.', key=True),
     fx('Euclidean distance', f'd(a, b) = {sqrt("&sum; (a<sub>i</sub> &minus; b<sub>i</sub>)<sup>2</sup>")}', 'Straight line distance. For unit length vectors it ranks results the same way as cosine.'))}
<h3>Three ways of measuring and when each one is right</h3>
<p>The dot product becomes larger if the arrows point in the same direction, and also if they are long. In the program below cat and kitten have 1.82, more than cat with itself.</p>
<p>The cosine takes the length out.</p>
<p>The distance is the line from one arrowhead to the other, like with a ruler.</p>
<p>In practice people like to make all the arrows the same length beforehand, precisely 1. Then the division is no longer needed, and all three give the same ranking. This saves a lot of time if you have to compare with ten million others.</p>
{run('cosine')}
<h3>What is a high value</h3>
<p>This is a question everybody asks, and the answer is disappointing: it depends on the model. With one model two unrelated texts have 0.1, with another 0.7, simply because in that one all the arrows point roughly in the same direction. So a fixed limit such as &ldquo;above 0.8 is similar&rdquo; cannot be copied from an article. Take 50 pairs of which you know whether they belong together, and look at which value separates them with your model.</p>
{note('For vectors of length one, cosine similarity and dot product are the same number, and Euclidean distance gives the same ranking. Normalise once and use the fast dot product.', 'tip')}
''', kw=['cosine similarity', 'dot product', 'Euclidean distance', 'normalise', 'unit vector', 'angle'])

K.lesson('analogy', 'Directions with meaning: the king and queen analogy', f'''
<h3>The way to the same shop</h3>
<p>You live in Lisbon and explain to a visitor: &ldquo;From my door 200 metres to the north and 50 to the east, there is the bakery.&rdquo; In your cousin&rsquo;s town there is, by chance, also a bakery 200 metres to the north and 50 to the east. The same way leads to the same kind of thing, although one starts in a different place.</p>
<p>In 2013 a group at Google noticed that something like this happens with words. The way from &ldquo;man&rdquo; to &ldquo;woman&rdquo; was nearly the same as the way from &ldquo;king&rdquo; to &ldquo;queen&rdquo;. And the way from &ldquo;France&rdquo; to &ldquo;Paris&rdquo; the same as the one from &ldquo;Italy&rdquo; to &ldquo;Rome&rdquo;. Nobody had planned this. It had come about from reading alone.</p>
{run('analogy')}
<h3>Following the calculation</h3>
<p>The program takes the numbers of &ldquo;king&rdquo;, subtracts those of &ldquo;man&rdquo;, and adds those of &ldquo;woman&rdquo;. A new point comes out at which no word is sitting. Then it looks for the nearest one. &ldquo;queen&rdquo; with 0.995. For comparison: &ldquo;apple&rdquo; 0.615.</p>
<p>These numbers were made up for the example, so that it works out nicely. With real models it is less tidy.</p>
{fx('Analogy by vector arithmetic', 'king &minus; man + woman &asymp; queen', 'Find the word whose vector has the highest cosine with the result, leaving out the three input words.')}
<h3>Two honest remarks</h3>
<p>The first. In the search the three words from the question are left out. If you leave them in, the winner is often simply &ldquo;king&rdquo; itself, because the way from man to woman is short. In many presentations this is not mentioned.</p>
<p>The second one weighs more. If you calculate &ldquo;doctor − man + woman&rdquo;, then with old models the answer was often &ldquo;nurse&rdquo;. The model has not thought this up. It stood like this in the texts, thousands of times, and the machine has drawn the way neatly. Researchers showed this in 2016, and it frightened a lot of people. If you use embeddings to sort applications, then such a way is in them, and nobody sees it. It is like a seating plan that a prejudiced aunt has made. It looks tidy. One has to test on purpose what happens if in an application one only changes the first name.</p>
{see('nlp', 'nn-word2vec', 'Word2vec in the NLP subject', 'Skip-gram, the softmax and how the vectors are actually learned, step by step.')}
{note('Word vectors learn the biases of their training text, such as stereotypes about jobs and gender. Test for them before using embeddings to rank people.', 'warn')}
''', kw=['word2vec', 'analogy', 'king queen', 'Mikolov 2013', 'GloVe', 'bias in embeddings'])

K.lesson('context', 'Static versus contextual embeddings', f'''
<h3>The word with two lives</h3>
<p>&ldquo;I will just go to the bank.&rdquo; If it is an angler speaking, he means the river. If it is a woman with an envelope, she means money. The word is the same. You understand it at once, because you look at the rest of the sentence.</p>
<p>The first embeddings could not do this. For each word there was one row, once and for all. &ldquo;bank&rdquo; sat somewhere in the middle, halfway between the river and the money, and suited neither of the two.</p>
<p>Inside a transformer it is different. There each word begins with its fixed row. Then it looks round: who else is in the sentence? &ldquo;fishing&rdquo;, &ldquo;water&rdquo;, &ldquo;wet&rdquo;. Layer by layer it moves in the direction of the river. In another sentence, with &ldquo;loan&rdquo; and &ldquo;interest&rdquo;, it moves in the direction of the money. In the end &ldquo;bank&rdquo; has two completely different places in the two sentences. These are called contextual embeddings.</p>
<p>It is like with a person at two parties. The same Robert. At the choir party he is &ldquo;the second bass&rdquo;, at the class reunion &ldquo;the one with the moped&rdquo;.</p>
{versus('Kinds of embeddings', ['', 'Static word', 'Contextual token', 'Sentence or document'], [
    ['One vector per', 'Word type, always the same', 'Token in this exact sentence', 'Whole text'],
    ['Example models', 'word2vec, GloVe, fastText', 'Hidden states inside any transformer', 'Sentence-Transformers, Voyage, OpenAI text-embedding-3'],
    ['“bank” in two sentences', 'Same vector', 'Different vectors', 'Each whole sentence gets its own vector'],
    ['Main use', 'Older NLP, analysis', 'Inside LLMs', 'Search, RAG, clustering, deduplication']],
    'For search and retrieval you want a sentence or document embedding model.')}
<h3>Three kinds that should not be mixed up</h3>
<p>One row per word, fixed: word2vec, GloVe. Small and fast, today mostly for studies.</p>
<p>One per word in this sentence: this is what goes on inside every chat model. You normally never get to see it.</p>
<p>One for a whole text: this is what you need for searching. A whole paragraph becomes one single arrow. Models for this are trained in a special way. They are shown pairs, &ldquo;these two mean the same&rdquo;, &ldquo;these two do not&rdquo;, until &ldquo;How do I get my money back?&rdquo; and &ldquo;Refund policy&rdquo; lie close together, although not a single word is the same.</p>
<h3>What gets lost with this</h3>
<p>A paragraph of 300 words is squeezed into, let us say, 1,024 numbers. It is a summary, and a summary leaves things out. &ldquo;The machine may be used under water&rdquo; and &ldquo;The machine may not be used under water&rdquo; often lie very close together, since they are about the same thing. For a search this is fine, both come up. For the answer it would be a disaster if one did not read on. So always remember: embeddings find what is about the same subject. They do not find out what is right.</p>
''', kw=['static embedding', 'contextual embedding', 'polysemy', 'Sentence-BERT', 'sentence embedding', 'mean pooling'])

K.lesson('search', 'Embeddings for search, and choosing a model', f'''
<h3>The librarian who listens</h3>
<p>In one library there is a catalogue with keywords. You type &ldquo;forgot login&rdquo;, and nothing comes, since the brochure is called &ldquo;Changing your password&rdquo;. In another one there is Mrs Bergström. You say, &ldquo;I cannot get into my account any more,&rdquo; and she puts the right brochure down in front of you. She has not compared words. She has understood what you want.</p>
<p>Searching with embeddings is Mrs Bergström as a program. Beforehand you turn each document into an arrow, once, and store them all. When a question comes, you turn it into an arrow as well, with the same model. Then you look for the arrows that point in the same direction.</p>
{run('search')}
<h3>The four results</h3>
<p>The question is about forgotten access. 0.998 for &ldquo;How do I reset my password?&rdquo; and 0.997 for &ldquo;Steps to change your login password&rdquo;. Then a deep gap: 0.184 for the opening hours, 0.169 for the refunds.</p>
<p>It is this gap that matters. In real data it is not so wide. There you get 0.71, 0.69, 0.66, 0.64, and you have to decide where to stop. People usually take the best five and let a language model read them. This is called retrieval augmented generation, and a whole section of this subject is about it.</p>
{show('embed_local.py (open model on your own computer)', ST_CODE, {1: 'pip install sentence-transformers. It downloads the model the first time.', 3: 'all-MiniLM-L6-v2 is small and fast, with 384 dimensions.', 5: 'normalize_embeddings makes every vector length one.', 8: 'With unit vectors the dot product is the cosine similarity.'})}
<h3>The same on your own computer</h3>
<p>Eight lines. The model all-MiniLM-L6-v2 is small, about 90 MB, and it runs on any laptop, without a key and without a bill. It turns each text into 384 numbers. The first time it is downloaded, after that it also works in an aeroplane.</p>
<p>normalize_embeddings makes all the arrows the same length. After that the simple product is enough.</p>
{stack([
    ['Sentence-Transformers (open)', 'Free models you run locally, such as all-MiniLM-L6-v2 (384 dims)', 'Learning, privacy, no per call cost'],
    ['Voyage AI', 'Hosted embedding models, also for code and finance', 'Used with Claude, strong retrieval quality'],
    ['OpenAI text-embedding-3', 'Hosted, 1,536 (small) or 3,072 (large) dims, can be shortened', 'Teams already on OpenAI'],
    ['Cohere Embed', 'Hosted, many languages', 'Multilingual search'],
    ['MTEB leaderboard', 'A public benchmark of embedding models', 'Comparing quality before you choose']])}
<h3>How to choose</h3>
<p>Look first at the language. Many models can do English excellently and everything else only in passing.</p>
<p>Then the length. Some only read the first 256 pieces and silently cut off the rest. If your documents are longer, half of it is missing in the arrow, and there is no error message.</p>
<p>Then the number of numbers. Do the sum: a million texts with 1,024 numbers of 4 bytes each are about 4 GB. With 3,072 numbers it is 12 GB. Some new models allow you to cut off the back part of the arrow and still find well. They have been trained like the Russian dolls that fit inside one another, so that the most important things are in front. This is called Matryoshka.</p>
<p>And there is one rule that has no exception. Question and documents must come from the same model. If you change the model, you have to calculate all the documents afresh. Two models are two seating plans for two different weddings. &ldquo;Table 4, seat 2&rdquo; means something different in each.</p>
{note('Always embed the documents and the questions with the same model. Vectors from two different models live in different spaces and cannot be compared.', 'warn')}
<h3>A small test before you decide</h3>
<p>Do not choose a model from a table. Make a test of your own, it takes one evening. Write down 30 questions as real people would ask them, with typing mistakes and in everyday words. For each, note which document is the right one. Then let two or three models search, and count how often the right one is among the first five.</p>
<p>With one of them it is perhaps 24 out of 30, with another 28. This number is worth more than any place in a ranking list, since it comes from your texts and your people. Look closely at the ones that were missed. Often it is abbreviations that only your company uses, or part numbers such as &ldquo;KX-450&rdquo;. Embeddings are bad at such things, because these signs have no meaning that could be learned. For them one combines the search with an ordinary one that compares letters. In the section on retrieval you will build precisely this.</p>
''', kw=['semantic search', 'embedding model', 'MTEB', 'Voyage AI', 'text-embedding-3', 'all-MiniLM-L6-v2', 'Matryoshka embeddings', 'dimensions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Every word or sentence becomes a list of numbers, like an address on a meaning map. Close addresses mean similar meanings.</p>',
    '<p>Embedding tables map token ids to vectors. Cosine similarity compares directions. Static (word2vec) and contextual (transformer) embeddings differ.</p>',
    '<p>Pick a sentence embedding model from MTEB, normalise, store in a vector database, use the same model for queries and documents, and evaluate retrieval with real questions.</p>',
    '<p>Contrastive training (InfoNCE with hard negatives), Matryoshka representations, quantised and binary vectors, anisotropy of embedding spaces, and bias measurement.</p>')}
{grow('Explain embeddings and cosine similarity.', 'Build semantic search with an embedding model.', 'Choose, tune and evaluate embeddings for production retrieval.')}
<h3>A second example: Mr Fofana sorts the spices</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Fofana takes over a spice shop with 340 jars. They stand in alphabetical order. This is tidy and no help at all. A customer says, &ldquo;I would like something like cumin, but a bit fresher,&rdquo; and he runs along the shelves: cumin stands between cress and curry.</p>
<p>He empties the whole shop and starts again. On the floor he lays the jars out, at first anywhere. Then he smells. Two that smell alike he pushes a bit closer together. Caraway to cumin. Fennel to aniseed. After three evenings there is an order that nobody has ever written down. In one corner everything that is warm: cinnamon, cloves, nutmeg. In another everything green. The chillies far away at the back.</p>
<p>Now he can help. &ldquo;Like cumin, but fresher?&rdquo; He goes to the cumin and from there three steps in the direction of the green ones. There is coriander seed. The customer smells it and is amazed.</p>
<p>He discovers something strange. From the fresh ginger to the dried one it is about two steps in the direction of the window. From fresh basil to dried basil also two steps in the direction of the window. &ldquo;Dried&rdquo; is a direction in his shop. He did not plan this.</p>
<p>Some jars cause him trouble. Paprika is sweet, or smoked, or hot. Where should it go? On the floor there is not enough room for all the similarities. &ldquo;One would need more directions,&rdquo; he sighs. In the end he makes three jars out of one. And with &ldquo;pepper&rdquo; he asks back: &ldquo;For a steak or for strawberries?&rdquo; The same word, and he goes to two different corners.</p>
<p>Once a cook comes with a sample in a small bag. She does not know what it is called. Mr Fofana does not need a name. He smells it, holds it over the shelves, and walks until it smells the same. &ldquo;Here,&rdquo; he says. &ldquo;Fenugreek.&rdquo; On the shelf next to it there is another jar which smells nearly the same. &ldquo;This one is close too. But if you are allergic, then please read the label. My nose only knows what is similar. It does not know what is harmless.&rdquo;</p>
<p>His sister opens a second shop. She smells and pushes as well, and in the end she also has a good order. One day she rings up. &ldquo;What do you have on shelf 7, at the front on the left?&rdquo; &ldquo;Cardamom.&rdquo; &ldquo;With me it is mustard.&rdquo; They both laugh. Each order is right, and each only for itself. When she wants to take over his list with the places, he says, &ldquo;Then you will have to smell everything again from the beginning.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Similar means right.&rdquo; Somebody asks the search in a company, &ldquo;Are we allowed to work from abroad?&rdquo; and gets three texts with 0.89, 0.88 and 0.87. The first is a rule from 2019 that is no longer valid. The second is about Austria only. The third is a joke from the Christmas newspaper. All three are extremely similar to the question. Not a single one is the answer. The number says, &ldquo;This is about the same subject.&rdquo; Whether it is current, whether it applies to you, and whether it is true, somebody has to check afterwards.</p>
''', kw=['beginner', 'expert', 'contrastive learning', 'InfoNCE', 'hard negatives', 'binary quantization'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take ten things from your kitchen and lay them on the table in such a way that similar things lie close to one another. Then ask somebody else to do the same with the same ten things without seeing yours. Compare. Which two were next to each other for both of you? Where did you argue? There you have understood why two models have two different maps.</p>
<p>After that do one calculation on paper: the cosine of (1, 0) and (1, 1). You should get about 0.71. This is an angle of 45 degrees.</p>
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
