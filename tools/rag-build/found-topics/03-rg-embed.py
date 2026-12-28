# Foundations 1.3: embeddings. Checked against Mikolov et al. 2013 (word2vec), Reimers and Gurevych 2019 (Sentence-BERT),
# Karpukhin et al. 2020 (Dense Passage Retrieval, in-batch negatives), van den Oord et al. 2018 (InfoNCE), Wang et al.
# 2022 (E5, "query: " and "passage: " prefixes), Kusupati et al. 2022 (Matryoshka Representation Learning), Muennighoff
# et al. 2022 (MTEB) and Enevoldsen et al. 2025 (MMTEB), OpenAI's embeddings guide (text-embedding-3-small 1,536 and
# -large 3,072 dimensions, the dimensions parameter), the sentence-transformers model card of all-MiniLM-L6-v2 (384
# dimensions, 256 word pieces), the BGE-M3 model card (8,192 tokens, dense, sparse and multi-vector output), the
# Qwen3 Embedding report (June 2025), Voyage AI's voyage-4 announcement (January 2026) and Google's Gemini Embedding
# report (3,072 dimensions).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, api, lab, stack, setup

chapter('rg-embed')
K = Kit()

K.code('toy', r'''
# A toy embedding: average small hand made word vectors. Dimensions mean [money, delivery, damage]
WORD = {
    "refund": [0.9, 0.0, 0.1], "money": [0.9, 0.0, 0.0], "back": [0.3, 0.1, 0.0], "pay": [0.8, 0.0, 0.0],
    "shipping": [0.0, 0.9, 0.0], "arrive": [0.0, 0.8, 0.0], "delivery": [0.0, 0.9, 0.1],
    "broken": [0.1, 0.0, 0.9], "damaged": [0.1, 0.1, 0.9], "policy": [0.2, 0.2, 0.2],
}

def embed(text):
    vecs = [WORD[w] for w in text.lower().split() if w in WORD]
    return [round(sum(v[i] for v in vecs) / len(vecs), 3) for i in range(3)] if vecs else [0, 0, 0]

for t in ["refund policy", "money back", "when will delivery arrive", "item arrived broken"]:
    print(f"{t:26s} -> {embed(t)}")
''')

K.code('match', r'''
# "money back" shares no word with "refund policy", yet their vectors point the same way
import math

def cosine(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))

pages = {"refund policy": [0.55, 0.1, 0.15], "shipping times": [0.0, 0.9, 0.05], "damaged items": [0.1, 0.05, 0.9]}
query = [0.6, 0.05, 0.0]            # the toy embedding of "money back"
for title, vec in sorted(pages.items(), key=lambda kv: -cosine(query, kv[1])):
    print(f"{cosine(query, vec):.3f}  {title}")
''')

K.code('infonce', r'''
# The contrastive (InfoNCE) loss used to train embedding models, for one question and a batch of 4 pages
import numpy as np

sims = np.array([0.82, 0.30, 0.25, 0.10])   # cosine of the question with page 0 (correct) and 3 wrong pages
for tau in [1.0, 0.1, 0.05]:
    logits = sims / tau                      # a small temperature makes differences sharper
    p = np.exp(logits) / np.exp(logits).sum()
    print(f"temperature {tau:4}: P(correct page) = {p[0]:.3f}   loss = {-np.log(p[0]):.3f}")
''')

K.code('mrl', r'''
# Matryoshka embeddings: keep only the first d numbers, renormalise, and ranking mostly survives
import numpy as np

rng = np.random.default_rng(7)
weight = 1 / (1 + np.arange(256) / 16)       # like a Matryoshka model: the first numbers carry the most meaning
docs = rng.normal(size=(500, 256)) * weight
docs /= np.linalg.norm(docs, axis=1, keepdims=True)
noise = rng.normal(size=256) * weight
query = docs[42] + 0.5 * noise / np.linalg.norm(noise)     # a question close to document 42

def top10(dim):
    d = docs[:, :dim] / np.linalg.norm(docs[:, :dim], axis=1, keepdims=True)
    q = query[:dim] / np.linalg.norm(query[:dim])
    return [int(i) for i in np.argsort(-(d @ q))[:10]]

full = top10(256)
for dim in [256, 128, 64, 32, 16, 8]:
    got = top10(dim)
    print(f"{dim:3d} dims, {dim * 4:4d} bytes: best = document {got[0]}, {len(set(got) & set(full))} of the full top 10 found")
''')

ST = '''from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")              # 384 dimensions, runs on a laptop CPU
docs = ["Refunds reach your bank in 5 working days.",
        "Delivery takes 3 to 5 days in India.",
        "Send us a photo of the damaged item."]
doc_vecs = model.encode(docs, normalize_embeddings=True)       # shape (3, 384)
q_vec = model.encode("How do I get my money back?", normalize_embeddings=True)
scores = doc_vecs @ q_vec                                      # cosine, because vectors have length 1
for s, d in sorted(zip(scores, docs), reverse=True):
    print(f"{s:.3f}  {d}")'''

OAI_TS = '''import OpenAI from "openai";

const client = new OpenAI();                       // reads OPENAI_API_KEY from the environment
const res = await client.embeddings.create({
  model: "text-embedding-3-small",
  input: ["Refunds reach your bank in 5 working days.", "How do I get my money back?"],
  dimensions: 512,                                 // Matryoshka: ask for a shorter vector
});
const [doc, query] = res.data.map((d) => d.embedding);
const dot = doc.reduce((s, x, i) => s + x * query[i], 0);
console.log(doc.length, dot.toFixed(3));           // 512 and the cosine (vectors come normalised)'''

AVG_TS = '''// Average word vectors to embed a sentence, then compare with cosine similarity
const WORD: Record<string, number[]> = {
  refund: [0.9, 0.0, 0.1], money: [0.9, 0.0, 0.0], back: [0.3, 0.1, 0.0],
  shipping: [0.0, 0.9, 0.0], delivery: [0.0, 0.9, 0.1], broken: [0.1, 0.0, 0.9], policy: [0.2, 0.2, 0.2],
};

function embed(text: string): number[] {
  const vecs = text.toLowerCase().split(" ").filter((w) => w in WORD).map((w) => WORD[w]);
  return [0, 1, 2].map((i) => vecs.reduce((s, v) => s + v[i], 0) / Math.max(1, vecs.length));
}

function cosine(a: number[], b: number[]): number {
  const dot = a.reduce((s, x, i) => s + x * b[i], 0);
  return dot / (Math.hypot(...a) * Math.hypot(...b));
}

const q = embed("money back");
for (const page of ["refund policy", "shipping delivery", "broken"]) {
  console.log(page.padEnd(18), cosine(q, embed(page)).toFixed(3));
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Meaning as a list of numbers', f'''
<h3>Describing fruit to somebody who cannot taste it</h3>
<p>You want to explain to a computer which fruits are similar. A computer cannot taste, so you give every fruit three marks between 0 and 1: how sweet it is, how sour, and how crunchy. An apple gets 0.7, 0.3 and 0.9. A pear gets 0.8, 0.2 and 0.7. A lemon gets 0.1, 0.9 and 0.2.</p>
<p>Now the computer can compare without tasting anything. Between apple and pear the marks differ by 0.1, 0.1 and 0.2, which is very little. Between apple and lemon they differ by 0.6, 0.6 and 0.7. So apple and pear belong together, and the lemon stands apart. The letters of the words did not play any role. Apple and pear share hardly a letter, and they still ended up next to each other.</p>
<p>An embedding does the same for text. It is a list of numbers that describes what a text means. A list of numbers of a fixed length is called a vector, and the length of the list is called its dimension. Our fruits have vectors with 3 dimensions. Text needs more, usually between 384 and 3,072.</p>
{scene('describing fruits with numbers', '<p>Give every fruit three scores: sweet, sour, crunchy. Apple is 0.7, 0.3, 0.9. Pear is 0.8, 0.2, 0.7. Lemon is 0.1, 0.9, 0.2. Without tasting, you can tell that apple and pear are close and lemon is far away. Embedding models score text on hundreds of such hidden qualities.</p>')}
<h3>Who decides what the numbers mean</h3>
<p>For the fruits, we chose the three qualities ourselves. For language nobody could write such a list. Think of the word cold. It can be about weather, about an illness, about a drink or about a person who does not greet. How many qualities would you need, and who should give marks to every word in every sentence.</p>
<p>So the qualities are not chosen at all. A neural network reads millions of texts and finds its own numbers, in such a way that texts with a similar meaning end up close together. How that works is the subject of the third lesson. The consequence is that you cannot say what number 217 of a real embedding stands for. A single number says nothing. Only the whole list says something, and only in comparison with another list from the same model.</p>
{wwh('An embedding is a vector, a fixed length list of numbers, produced by a model so that texts with similar meaning are close together.',
     'It lets computers compare meaning, not just words, which fixes the vocabulary mismatch problem of keyword search.',
     'Feed text into an embedding model and read out its vector. Embed every chunk once, embed each question at search time, and compare them with cosine similarity.')}
<h3>A tiny version that you can see through</h3>
<p>To understand what happens with sentences, we build a small model by hand. We choose three qualities that matter in a shop: money, delivery and damage. Each word gets three marks. The word refund gets 0.9 for money, 0 for delivery and 0.1 for damage. The word arrive gets 0.8 for delivery and nothing else.</p>
<p>A sentence consists of several words, so we need one list for all of them. The simplest way is the average. &ldquo;Refund policy&rdquo; contains refund with 0.9, 0.0, 0.1 and policy with 0.2, 0.2, 0.2. The average is 0.55, 0.1 and 0.15. This is the vector of the whole phrase, and it says that the text is mostly about money.</p>
<p>The program does this for four short texts. Words that it does not know, such as when and will, are skipped.</p>
{run('toy')}
<p>Look at the first two lines. &ldquo;Refund policy&rdquo; and &ldquo;money back&rdquo; have no word in common. Their vectors, 0.55, 0.1, 0.15 and 0.6, 0.05, 0.0, are nearly the same. The third text is high in the second number, delivery, and the last one is high in the third number, damage. The program knows nothing about shops, and still it has sorted the four texts by subject.</p>
<p>Look at the last line once more. The text was &ldquo;item arrived broken&rdquo;, and the word arrived did not count, because our small dictionary knows only arrive. Real models do not have this gap. They cut words into pieces and know something about every piece.</p>
<h3>Finding a page without a shared word</h3>
<p>Now we search. The customer types &ldquo;money back&rdquo;, and there are three pages. In the last chapter the keyword search gave the refund page 0 points for this question. We compare the vectors instead. As the measure we take the cosine similarity. It is 1 if two vectors point in the same direction and 0 if they have nothing to do with each other. The next chapter explains how it is calculated.</p>
{run('match')}
<p>The refund policy wins with 0.961, and the other two are far behind with about 0.1. The page that was invisible to the word search is now on top, with a clear distance. This is the point of the entire chapter. We no longer ask which letters two texts share. We ask where they lie in a space of meanings.</p>
<h3>What a vector cannot tell you</h3>
<p>An embedding is a summary, and every summary leaves things out. A text of 300 words becomes one list of numbers. The general subject survives. Details such as an exact date, a product code or a small word like &ldquo;not&rdquo; often do not. &ldquo;The warranty covers water damage&rdquo; and &ldquo;The warranty does not cover water damage&rdquo; get very similar vectors, because both are about the same subject. For the customer the difference is everything.</p>
<p>So a high similarity means &ldquo;this text is about the same thing&rdquo;. It does not mean &ldquo;this text answers the question&rdquo;, and it does not mean &ldquo;this text agrees&rdquo;. Finding the subject is the task of the embedding. Reading the exact statement is the task of the language model afterwards.</p>
''', kw=['embedding', 'vector', 'meaning', 'semantic', 'dimensions', 'cosine'])

K.lesson('history', 'From word vectors to sentence embeddings', f'''
<h3>You know a word by its company</h3>
<p>Suppose you read these sentences in a book: &ldquo;She poured some dax into her cup. The dax was still hot. Without milk he does not like his dax.&rdquo; You have never seen the word dax. After three sentences you know that it is something like tea or coffee. Nobody gave you a definition. The words around it were enough.</p>
<p>This observation is older than computers that can use it. The British linguist John Rupert Firth wrote in 1957 that you shall know a word by the company it keeps. All embeddings are built on this sentence. Words that appear in similar surroundings have similar meanings, so they should get similar numbers.</p>
<h3>2013: one vector for each word</h3>
<p>Tomas Mikolov and his colleagues at Google turned this into a fast method called word2vec. A small network reads billions of words and has to solve one simple task again and again: guess the neighbours of a word. It begins with random numbers for each word. When it guesses badly, the numbers are changed a little. Tea and coffee have the same kind of neighbours, so their numbers are pushed in the same direction, until they lie close together.</p>
<p>The result surprised everybody. If you take the vector of king, subtract the vector of man and add the vector of woman, you arrive near the vector of queen. The direction from man to woman is about the same as the direction from king to queen. No one had taught this to the program.</p>
<h3>The bank by the river</h3>
<p>Word vectors have a weakness that you see in one example. &ldquo;I sat on the bank and watched the river.&rdquo; &ldquo;I went to the bank to get some money.&rdquo; The word bank has two completely different meanings, but word2vec has exactly one vector for it. That vector ends up somewhere in the middle between water and money, where it is right for neither.</p>
<p>Averages over whole sentences bring a second problem. The sentences &ldquo;the dog bites the man&rdquo; and &ldquo;the man bites the dog&rdquo; contain the same words, so they have the same average. The order is lost.</p>
<h3>2018 and 2019: reading the whole sentence</h3>
<p>The transformer solved both. It is the type of network that all large language models are built on. It reads all words of a sentence at the same time, and lets every word look at every other one. When it processes bank, it also sees river, and the vector for bank becomes a different one than in the sentence about money. BERT, published by Google in 2018, made such vectors available to everybody.</p>
<p>BERT gives a vector for each word in its context. For a search we need one vector for the whole sentence. The obvious idea, averaging the word vectors of BERT, works surprisingly badly, because BERT was never trained for that. In 2019 Nils Reimers and Iryna Gurevych from Darmstadt showed how to repair it. They continued the training with pairs of sentences until the vectors of similar sentences lay close together. The method is called Sentence-BERT, and it gave its name to the library sentence-transformers, which you will use at the end of this chapter.</p>
<p>They also reported how much time it saves. To find the most similar pair among 10,000 sentences, BERT alone had to read every possible pair, about 50 million, which took around 65 hours. With one vector per sentence it took about 5 seconds.</p>
<h3>2020: better than counting words</h3>
<p>The keyword formula BM25 had been hard to beat for twenty years. In 2020 a group at Facebook AI around Vladimir Karpukhin published Dense Passage Retrieval. They trained one network for questions and one for passages, with pairs of real questions and their answers, and found the right passages in Wikipedia clearly more often than BM25 on most of their tests. In the same year the paper that gave RAG its name was published, and it used exactly this retriever.</p>
{table(['Year', 'Idea', 'Why it mattered'], [
    ['2013', 'word2vec (Mikolov et al., Google)', 'One vector per word learned from context'],
    ['2014', 'GloVe (Stanford)', 'Word vectors from co-occurrence counts'],
    ['2018', 'BERT (Google)', 'Context aware vectors from a transformer'],
    ['2019', 'Sentence-BERT (Reimers and Gurevych)', 'One good vector per sentence for fast search'],
    ['2020', 'Dense Passage Retrieval (Karpukhin et al.)', 'Dense vectors beat BM25 on open domain QA'],
    ['2022', 'E5, GTE, MTEB benchmark', 'General purpose embedders and a common leaderboard'],
    ['2024 to 2026', 'LLM based embedders (Qwen3 Embedding, Gemini Embedding, NV-Embed and others)', 'Long inputs, many languages, flexible sizes']])}
<p>The table shows the way since then. The models can read longer texts, know more languages and are often made from large language models. The basic idea has not changed since the invented word dax.</p>
{see('genai', 'ga-embed', 'Embeddings in Generative AI', 'How token embeddings work inside a transformer.')}
''', kw=['word2vec', 'GloVe', 'BERT', 'Sentence-BERT', 'Dense Passage Retrieval', 'transformer', 'history'])

K.lesson('train', 'How embedding models are trained', f'''
<h3>Learning by comparing</h3>
<p>A child sorts photographs of a family party. Two pictures show the same aunt, once with glasses and once without. The parent says &ldquo;these two belong together, and those three are other people&rdquo;. After some hundred pictures the child recognises the aunt in any photograph, although nobody ever described her nose.</p>
<p>Embedding models learn in the same way. Nobody tells them which numbers are right. They only see which texts belong together and which do not. This is called contrastive learning, because the model learns from the contrast between the right and the wrong partner.</p>
<h3>Where the pairs come from</h3>
<p>We need very many pairs of texts that belong together. Luckily the world is full of them: a question and its accepted answer in a forum, the title of an article and its text, a search and the page that people clicked, a sentence and its translation. Such a pair is called a positive pair.</p>
<p>We also need examples that do not belong together, the negatives. Here a clever trick saves nearly all the work. We put many pairs together into one group, called a batch. For the first question its own passage is the right one, and the passages of all other questions in the batch serve as wrong ones. With 1,000 pairs in a batch each question has one right partner and 999 wrong ones, and nobody had to write them.</p>
<h3>Watch four pairs find each other</h3>
<p>In the animation there are four questions and four pages, each as a point on a circle. At the start they are scattered at random. In each round every question moves a little towards its own page and away from the others. Watch how many questions are already closest to the right page.</p>
{viz('rgcontrast')}
<p>At the beginning none of the four questions was next to its own page. After the first round it was one, and the average matching score was 0.49. After the second round all four were right, with 0.90. The remaining rounds changed only little, from 0.98 to 1.00. You see two typical things here. Most of the learning happens early. And after some time the easy examples teach nothing any more, because they are already right.</p>
<h3>Turning &ldquo;closer&rdquo; into a number</h3>
<p>A computer needs a number that says how badly it is doing, so that it can make this number smaller. That number is called the loss. The idea is to treat the similarities as a small election. The question gives a share of its attention to every passage, and the shares add up to 1. The loss is small if nearly the whole share goes to the right passage.</p>
{fx('Contrastive (InfoNCE) loss for one question q', 'L = &minus; log ( e<sup>sim(q, p<sup>+</sup>) / &tau;</sup> / &Sigma;<sub>j</sub> e<sup>sim(q, p<sub>j</sub>) / &tau;</sup> )', 'p<sup>+</sup> is the right passage, the sum runs over the right passage and all negatives, &tau; is the temperature.', key=True)}
<p>In words: take the similarity to the right passage, divide it by the temperature, and raise e to that power. Do the same for all passages and add them up. The first number divided by the sum is the share of the right passage. The logarithm with the minus sign turns a share of 1 into a loss of 0 and a small share into a large loss. The formula is known as InfoNCE.</p>
<p>The temperature, written as the Greek letter tau, controls how strict the election is. The program shows its effect with one question, one right passage with similarity 0.82, and three wrong ones with 0.30, 0.25 and 0.10.</p>
{run('infonce')}
<p>With a temperature of 1 the right passage gets only 0.378 of the share, although it is clearly the most similar. The model would be told that it is doing badly and would continue to push. With 0.1 the same similarities give 0.990. Let us check it. Divided by 0.1, the numbers are 8.2, 3.0, 2.5 and 1.0. The distance to the second is 5.2, and e to the power of −5.2 is 0.0055. So the three wrong passages together have only about one percent of the weight of the right one.</p>
<p>A low temperature therefore makes small differences large. The model then concentrates on the wrong passages that come close to the right one, and ignores those that are far away anyway. Typical values in practice lie between 0.01 and 0.1.</p>
<h3>Hard negatives, the useful mistakes</h3>
<p>If the wrong passages come from a random batch, they are mostly about something quite different. &ldquo;How do I get my money back&rdquo; against a page about gardening is easy, and an easy example teaches little. So the best models are trained with hard negatives. These are passages that look right and are not, for example &ldquo;How do I pay the money for my order&rdquo;. Such passages are often found with BM25: take the best results for the question that do not contain the answer.</p>
<p>There is a danger in this. Sometimes such a passage is in fact a correct answer that nobody has marked. Then the model is punished for being right. Careful teams let a stronger model check the hard negatives before the training.</p>
{deep('Bi-encoders and cross-encoders', '<p>An embedding model is a <b>bi-encoder</b>: the question and each passage are encoded separately into vectors, so passages can be encoded once and stored. A <b>cross-encoder</b> reads the question and a passage together and outputs one relevance score. It is more accurate but must run for every pair at question time, so it is too slow to search millions of passages. Systems use the bi-encoder to find candidates and a cross-encoder to rerank the best few, which you build in the Hybrid search section.</p>')}
<p>The last box describes a decision that you will meet again several times. An embedding model reads the question and the passage separately. This is why all passages can be calculated in advance, and why the search is fast. It is also the reason for its limit, because the model never sees both texts next to each other.</p>
''', kw=['contrastive learning', 'InfoNCE', 'temperature', 'positives', 'negatives', 'hard negatives', 'in-batch negatives', 'bi-encoder', 'cross-encoder'])

K.lesson('models', 'Choosing an embedding model', f'''
<h3>Choosing a dictionary for a journey</h3>
<p>You travel to Spain and want to take one dictionary. The best one in the shop has 3,000 pages and weighs two kilograms. A small one fits into your pocket and misses some words. And the most famous one is for French. Nobody can tell you which one is best without knowing where you are going and how much you can carry.</p>
<p>With embedding models it is the same. There are dozens of them, and each has a table that shows it in first place. Five questions lead to a good choice.</p>
<h3>The five questions</h3>
<p>The first is quality on your kind of task. Embeddings can be used for searching, for grouping texts or for recognising duplicates, and a model can be strong in one and weak in another. The MTEB leaderboard, a public comparison on many data sets, has separate columns for this. For RAG the column with the name retrieval counts.</p>
<p>The second is the dimension. A vector with 3,072 numbers takes eight times as much memory as one with 384, and each comparison takes longer. The next lesson calculates what that means in gigabytes.</p>
<p>The third is the input length. Every model reads only a certain number of tokens. The small model in our example stops after 256, roughly 190 English words. What comes after that is cut off, and there is no error message. If your chunks have 400 words, the second half of each is simply not in the vector, and nobody will find it.</p>
<p>The fourth is language. If your users write in Hindi and the documents are in English, you need a model that was trained to place both languages in the same space. Then the Hindi question lies close to the English answer. An English model places a Hindi sentence somewhere without any sense.</p>
<p>The fifth is where it runs. An open model runs on your own machine. The texts stay in your house, and there is no price per call, but you need the hardware and someone who looks after it. A model behind an API needs one line of code and a contract, and all your texts travel to another company.</p>
{stack([
    ['all-MiniLM-L6-v2 (sentence-transformers)', '384 dimensions, inputs up to 256 word pieces, very fast on a laptop', 'Learning, prototypes, English'],
    ['BGE-M3 (BAAI)', 'Open, 100 plus languages, 8,192 tokens, dense plus sparse plus multi-vector output', 'Multilingual and hybrid search'],
    ['Qwen3 Embedding (Alibaba)', 'Open weights in several sizes, long inputs, strong on MTEB', 'Self hosted high quality'],
    ['text-embedding-3-small and -large (OpenAI)', '1,536 and 3,072 dimensions, a dimensions parameter to shorten them', 'Simple hosted option'],
    ['Gemini Embedding (Google)', '3,072 dimensions, many languages', 'Google Cloud users'],
    ['Voyage 4 family (Voyage AI)', 'Released January 2026, sizes from lite to large, flexible dimensions', 'Suggested in Anthropic’s docs, since Claude has no embedding model'],
    ['Cohere embed-v4', 'Selectable 256 to 1,536 dimensions, text and images', 'Enterprise and multimodal search']])}
<p>Take the names in this table as a picture of the moment. New models appear every few months, and the order changes. The five questions stay.</p>
<h3>Why the leaderboard is only the start</h3>
<p>A leaderboard measures with Wikipedia articles, scientific papers and questions from the internet. Your documents may be repair manuals with abbreviations that exist only in your company. It also happens that models have seen parts of the public tests during training, and then the good marks say little.</p>
<p>The solution is cheap. You write down 30 to 50 real questions and mark the passage that contains the answer. This small list is the most valuable thing in the whole project. You will use it again when you choose the chunk size, the index and the reranker.</p>
{steps('How to pick one in an afternoon', [
    'Write 30 to 50 real questions and mark the passage that answers each.',
    'Shortlist three models from MTEB that fit your languages, length and budget.',
    'Embed your chunks with each model and measure recall at 5 (later chapters show how).',
    'Pick the best quality per rupee or dollar, and write the model name and version next to every stored vector.'])}
<h3>The first real model</h3>
<p>The next program is not run on this page, because it has to download a model of about 90 megabytes. On your own laptop it takes a minute, and the end of this chapter shows each step. It embeds three sentences and one question and sorts the sentences by similarity.</p>
{api('embed_local.py', ST, {3: 'Downloads about 90 MB the first time.', 7: 'Normalised vectors make the dot product equal to cosine.', 9: 'One matrix product scores all documents.'})}
<p>The structure is the same as in our small program with the hand made marks. <code>encode</code> turns texts into vectors. The option <code>normalize_embeddings=True</code> brings every vector to the length 1. After that the product of a vector with another one is already the cosine, and the sign <code>@</code> calculates it for all three sentences at the same time. The question about getting the money back should bring the sentence about refunds to the top, although the two have no important word in common.</p>
<h3>A small word with a large effect</h3>
<p>Some models want to know whether a text is a question or a document. The E5 models, for example, expect the word &ldquo;query:&rdquo; in front of each question and &ldquo;passage:&rdquo; in front of each document, because they were trained that way. If you leave it out, nothing breaks. You get vectors, the search works, and the results are a little worse. Nobody will notice until someone measures. So read the model card, the page on which the makers describe their model, before the first run and not after the tenth.</p>
{note('Some models expect a prefix. E5 models want “query: ” before questions and “passage: ” before documents. Read the model card, because a missing prefix silently lowers quality.', 'warn')}
''', kw=['MTEB', 'MMTEB', 'all-MiniLM-L6-v2', 'BGE-M3', 'Qwen3 Embedding', 'text-embedding-3', 'Gemini Embedding', 'Voyage', 'Cohere embed', 'prefixes', 'choosing a model'])

K.lesson('dims', 'Dimensions, Matryoshka and cost', f'''
<h3>A photograph in three sizes</h3>
<p>You send a holiday photograph to a friend. The original has 12 megabytes. The version for the messenger has 300 kilobytes. On the screen of a phone your friend sees no difference. Only if they wanted to print it as a poster would the small version not be enough.</p>
<p>With embeddings we have the same choice. More numbers can hold finer differences, but each number needs space, and each has to be multiplied in every comparison.</p>
<h3>The calculation</h3>
<p>A number is normally stored in the format float32, which takes 4 bytes. One vector with 3,072 dimensions therefore needs 3,072 × 4 = 12,288 bytes. A million of them need about 12.3 gigabytes. With 384 dimensions it is 1,536 bytes each and about 1.5 gigabytes for a million.</p>
{fx('Storage for float32 vectors', 'bytes = number of vectors &times; dimensions &times; 4', 'Halve the dimensions and you halve memory and the work per comparison.', key=True)}
<p>For a million chunks both are possible. For 100 million the difference is between 1,230 gigabytes and 154 gigabytes, and because vector indexes work best in main memory, that is the difference between several expensive machines and one.</p>
<p>It would be sensible to calculate the long vector once and to decide later how much of it you need. With an ordinary model you cannot do that. The meaning is spread evenly over all numbers, and if you cut off the back half, you lose half of everything.</p>
<h3>Dolls inside dolls</h3>
<p>The Russian wooden dolls called matryoshka stand one inside the other. If you open the largest, you find a complete smaller doll and not half a doll. In 2022 a group around Aditya Kusupati used this picture for a training method, Matryoshka Representation Learning. During training the loss is not only calculated for the full vector. It is calculated for the first 512 numbers too, for the first 256, the first 128 and so on. So the model is forced to put the most important things at the front. The first 256 numbers become a complete, smaller embedding.</p>
<p>To shorten such a vector you do two things. You keep the first numbers and throw the rest away. Then you bring the shortened vector back to the length 1, because without its tail it has become shorter, and comparisons would be wrong.</p>
<h3>How much is lost</h3>
<p>The program imitates such a model. It makes 500 random documents with 256 numbers in which the first numbers are the strongest and the later ones become weaker and weaker. The question is a slightly changed copy of document 42. Then the vectors are cut at different lengths, and we look at two things: whether document 42 is still in first place, and how many of the original ten best results are found again.</p>
{run('mrl')}
<p>With 64 of 256 numbers, a quarter of the memory, 9 of the 10 best results are still there. With 16 numbers it is 6. With 8 numbers the list is nearly completely different, with only 1 of the 10. The best document, however, is in first place in every line, because it lies much closer to the question than all others.</p>
<p>This is typical. The clear winner survives strong shortening. What suffers are the places behind it, where many documents are almost equally far away and a small error changes the order. From this follows a method that large systems use: search with the short vectors to get 100 candidates quickly, then compare these 100 with the full vectors. You keep the speed of the short ones and nearly the quality of the long ones.</p>
<p>With our invented numbers you can see the principle and not the exact loss of a real model. For that you need your own questions. The makers of the OpenAI models reported when they appeared in 2024 that their large model, shortened to 256 numbers, still did better on MTEB than their older model with 1,536.</p>
{api('embed_openai.ts', OAI_TS, {3: 'The official OpenAI SDK for TypeScript.', 7: 'Ask for 512 numbers instead of the full 1,536.', 10: 'Vectors come normalised, so the dot product is the cosine.'}, lang='typescript')}
<p>In this TypeScript example the shortening is ordered directly with the parameter <code>dimensions</code>. The server cuts the vector and normalises it, so the product at the end is the cosine again.</p>
<h3>When you should not save</h3>
<p>If you have 50,000 chunks, the full vectors take 0.6 gigabytes, even with 3,072 numbers. There is nothing to gain by cutting. Begin with the full size, measure, and shorten only when memory or speed really becomes a problem. And never shorten a model that was not trained for it. The program will not complain, and the results will quietly be bad.</p>
''', kw=['dimensions', 'Matryoshka', 'MRL', 'truncation', 'storage', 'float32', 'cost'])

K.lesson('practice', 'Embeddings in practice', f'''
<h3>Six months later</h3>
<p>A small team builds a search over its documents, and everybody is satisfied. Half a year later a better model appears. Someone changes one line in the settings, the new documents get vectors from the new model, and the questions too. From that day on the old documents are never found any more. There is no error message. Both models produce lists of 1,024 numbers, and the database compares them without complaint. The comparison just means nothing, because each model has its own map.</p>
<p>This story happens often, and the remedy costs one column. Store the name and the version of the model next to every vector. Then a query can check that both sides belong together, and you can always tell which documents still have to be calculated again. A change of the model always means embedding everything again. Plan it like a move into a new house: build up the new vectors next to the old ones, test them, and then switch over in one step.</p>
<h3>The silent failures</h3>
<p>With embeddings, mistakes rarely lead to a crash. They lead to slightly worse results, and that is why good habits matter more than elsewhere.</p>
<p>Texts that are too long are cut off without a message. So measure the length in tokens before you embed, and let the program stop if a chunk is too long. Vectors that were not normalised give a wrong order as soon as you use the plain product instead of the cosine. A document in a language that the model hardly knows gets a vector like every other, only in the wrong place.</p>
<p>A simple test catches most of this. Take ten questions whose right passage you know, run them every night, and check that the passage is among the first five. If the number suddenly falls, you know on the next morning that something has changed.</p>
<h3>Saving time and money</h3>
<p>Models work much faster with many texts at once than with one text at a time, because a graphics card can process them side by side. So collect the chunks in groups of 32, 64 or more. This is called batching. For questions there is another saving: many of them come again and again. If you keep the vectors of the last few thousand questions in a cache, the most frequent ones need no model at all.</p>
<p>Also remember to embed only what has changed. If you store a fingerprint of the text, a hash, next to each vector, the nightly job can skip all chunks whose text is still the same. In most collections this is more than 95 percent of them.</p>
{table(['Habit', 'Why'], [
    ['One model and version for documents and questions', 'Vectors from different models cannot be compared'],
    ['Store the model name with each vector', 'You will know what to re-embed after an upgrade'],
    ['Respect the input limit', 'Longer text is truncated without an error'],
    ['Batch and cache', 'Fewer calls, lower cost, faster indexing'],
    ['Check languages and domain', 'Medical, legal and code text may need a specialised model'],
    ['Protect the vectors', 'Embedding inversion can recover much of the original text']])}
<h3>The same thing in TypeScript</h3>
<p>The following program repeats the idea of the first lesson in another language: marks for words, an average for each text, and the cosine as the comparison.</p>
{ts('average_vectors.ts', AVG_TS, {8: 'Look up each known word and average the vectors.', 13: 'Cosine: dot product over the two lengths.', 19: 'money back is closest to refund policy.'})}
<p>The refund policy gets 0.961 again, exactly as in Python. The other two pages get 0.083 and 0.110. The word cosine appears here with its complete calculation: the products are added up and divided by the two lengths. In the next chapter we take this line apart.</p>
<h3>Vectors are not anonymous</h3>
<p>Many people think that a list of numbers is safe to give away, because nobody can read it. That is a mistake. In 2023 John Morris and colleagues showed that a network can be trained to turn embeddings back into text. For short texts of 32 tokens it recovered 92 percent of them exactly. So a vector of a medical note is a medical note. Protect the vector store with the same access rights, the same encryption and the same rules for deletion as the documents themselves.</p>
{see('ai-security', 'as-output', 'RAG security in AI Security', 'Why vector stores need the same protection as the original documents.')}
''', kw=['best practices', 'versioning', 'batching', 'caching', 'multilingual', 'embedding inversion', 'privacy'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From using to shaping</h3>
<p>With one line of code you can use an embedding model, and for a first version that is quite enough. The next step is to choose it with reasons: you have your own list of questions, you have compared three models, and you can say what the better one costs.</p>
<p>After that comes the wish to change the model itself. If your field has its own language, for example the abbreviations of a hospital, you can continue the training of an open model with a few thousand pairs from your own data. This often brings more than moving to a larger general model. The hard part is not the training. It is collecting good pairs, and above all good hard negatives.</p>
{ladder(
    '<p>Text becomes a list of numbers. Similar meaning, similar numbers.</p>',
    '<p>Sentence embeddings, cosine similarity, choosing a model from MTEB, normalising, prefixes.</p>',
    '<p>Contrastive training, hard negatives, Matryoshka truncation, multilingual models, cost planning.</p>',
    '<p>Fine tuning embedders on domain pairs, distillation from cross-encoders, multi-vector models, embedding drift.</p>')}
{grow('Explain embeddings with fruit scores.', 'Pick and test a model on your data.', 'Train and run embedders for a product.')}
<h3>The first model on your own machine</h3>
<p>Now it becomes real. You need Python and about fifteen minutes, most of which is waiting for the download.</p>
{setup('Run an embedding model on your laptop', [
    ['Python', 'Install Python 3.12 or newer, then create a virtual environment: <code>python -m venv .venv</code>.'],
    ['Install', '<code>pip install sentence-transformers</code> (it brings PyTorch).'],
    ['Run', 'Save embed_local.py from lesson 4 and run it. The first run downloads the model.'],
    ['Try more', 'Change the questions and see which document wins. Then swap in <code>BAAI/bge-small-en-v1.5</code> and compare.']])}
<p>If the first run ends with an error about memory, close other programs and try again. The small model needs less than one gigabyte. If your computer has no graphics card, that is no problem. For three sentences you will notice no difference.</p>
<h3>Which search wins</h3>
<p>You already have a list of notes from the last chapter and a keyword search for it. Let both methods compete. Before you start, write down for each question which of the two you expect to win. Your wrong guesses will teach you more than the right ones.</p>
{lab('Embeddings against BM25', 'Take the 15 paragraphs from the BM25 lab of the last chapter. Embed them with all-MiniLM-L6-v2. Ask the same five questions and the synonym question. Write down where embeddings beat BM25 and where BM25 still wins, for example on a product code.')}
''', kw=['beginner', 'expert', 'fine tuning embeddings', 'setup', 'sentence-transformers'])

K.lesson('recap', 'Chapter summary', f'''
<p>An embedding turns a text into a point, and texts about the same thing become neighbours. The model learned this from millions of pairs that belong together. When you choose one, look at quality for searching, dimension, input length, languages and the place where it runs, and test it with your own questions. And whatever you choose, use the same model for the documents and the questions.</p>
{recap([
    '<b>Embedding</b>: a fixed length vector for meaning. Similar meaning, nearby vectors.',
    '<b>History</b>: word2vec 2013, Sentence-BERT 2019, DPR 2020, LLM based embedders since 2024.',
    '<b>Training</b>: contrastive InfoNCE loss with positives, in-batch and hard negatives, temperature.',
    '<b>Choosing</b>: MTEB plus your own test set, dimensions, input length, languages, where it runs.',
    '<b>Practice</b>: one model and version, normalise, Matryoshka to save space, protect vectors.'],
    'Foundations 1.4: similarity and distance, the maths of “close”.')}
{files('Two tasks: average word vectors into a sentence embedding, and the InfoNCE loss.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An embedding is', ['An image', 'A fixed length list of numbers that stands for meaning', 'A password', 'A database table'], 1, 'Numbers.', 'Similar meanings get nearby vectors.')
K.quiz('e', 'Why can embeddings match “money back” with “refund policy”?', ['They share words', 'Their vectors are close because their meanings are similar', 'Luck', 'Spelling'], 1, 'Meaning.', 'This fixes vocabulary mismatch.')
K.quiz('e', 'all-MiniLM-L6-v2 produces vectors of how many dimensions?', ['3', '384', '1,536', '3,072'], 1, 'Small model.', '1,536 is text-embedding-3-small.')
K.quiz('m', 'In contrastive training, a negative is', ['A wrong passage the question should be far from', 'A number below zero', 'A deleted document', 'A bad user'], 0, 'Push apart.', 'Other passages in the batch serve as negatives.')
K.quiz('m', 'A hard negative is', ['Any random passage', 'A passage that looks related but does not answer the question', 'A corrupted file', 'The correct answer'], 1, 'Tricky.', 'Hard negatives teach fine distinctions.')
K.quiz('m', 'What does the MTEB benchmark compare?', ['GPUs', 'Embedding models across many tasks and datasets', 'Databases', 'Prompts'], 1, 'Massive Text Embedding Benchmark.', 'Muennighoff et al. 2022.')
K.quiz('m', 'Matryoshka embeddings let you', ['Encrypt vectors', 'Cut a vector to its first numbers and keep most quality', 'Translate text', 'Skip normalising'], 1, 'Nesting dolls.', 'Kusupati et al. 2022.')
K.quiz('h', 'You switch from model A to model B. What must you do?', ['Nothing', 'Re-embed every document with model B', 'Only embed new documents with B', 'Average the two'], 1, 'Same map.', 'Mixed vectors give meaningless distances.')
K.quiz('h', 'A chunk has 600 word pieces and the model limit is 256. What happens?', ['An error', 'The extra text is usually truncated silently', 'It is split automatically and averaged always', 'The model grows'], 1, 'Silent cut.', 'Chunk to fit the model.')
K.quiz('h', 'Why is a bi-encoder used for the first search and not a cross-encoder?', ['Cross-encoders are older', 'Bi-encoders embed documents once ahead of time, so search is fast', 'Bi-encoders are always more accurate', 'Cross-encoders need SQL'], 1, 'Precompute.', 'Cross-encoders score each pair at query time.')
K.quiz('x', 'Interview: you have 2 million support tickets in English and Hindi, a tight budget and privacy rules. Which embedding plan?', ['Any API model at full size', 'Shortlist multilingual open models that run in house, test recall on a labelled set of real questions in both languages, use Matryoshka or a smaller size if recall holds, and store the model version with every vector', 'Keyword search only', 'Train a model from scratch'], 1, 'Test, privacy, cost.', 'Evaluate on your own data, not just the leaderboard.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'One float32 number takes 4 bytes. How many bytes is one 384 dimension vector?', '1536', 'Multiply.', ['384 numbers.', '4 bytes each.', eq('384 &times; 4 = 1,536 bytes')], check=1536)
K.calc('e', 'Average the word vectors (2, 4) and (4, 0). What is the first number of the average?', '3', 'Average each position.', ['First numbers: 2 and 4.', '(2 + 4) / 2.', eq('3, and the full average is (3, 2)')], check=3)
K.calc('m', 'One million vectors of 3,072 float32 numbers. Gigabytes (10<sup>9</sup> bytes)? Give 3 decimals.', '12.288', 'n &times; d &times; 4.', ['1,000,000 &times; 3,072 = 3,072,000,000 numbers.', '&times; 4 bytes = 12,288,000,000 bytes.', eq('12.288 GB')], check=12.288)
K.calc('m', 'Cutting 1,536 dimensions down to 256 with Matryoshka. How many times smaller?', '6', 'Divide.', ['1,536 / 256.', '= 6.', eq('6 times less memory')], check=6)
K.calc('h', 'InfoNCE with temperature 1: sims are 2 for the right page and 0 for two wrong pages. P(right) = e<sup>2</sup> / (e<sup>2</sup> + 1 + 1). Give 3 decimals.', '0.787', 'e squared is about 7.389.', ['Top: e<sup>2</sup> = 7.389.', 'Bottom: 7.389 + 2 = 9.389.', eq('7.389 / 9.389 = 0.787')], check=round(7.389056 / 9.389056, 3), tol=0.001)
K.calc('h', 'Then the loss is &minus;ln(0.787). Give 3 decimals.', '0.239', 'Natural log.', ['ln(0.787) = &minus;0.2395.', 'Minus that.', eq('loss &asymp; 0.239')], check=0.239, tol=0.002)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('avg', 'e', 'Average word vectors',
         '<p>Write <code>sentence_vector(words, table)</code>. table maps a word to a list of numbers, all the same length. Return the average vector of the words found in table, each number rounded to 3 decimals. Ignore unknown words. If no word is known, return None.</p>',
         '''
def sentence_vector(words, table):
    # your code here
    pass
''', [('sentence_vector(["a", "b"], {"a": [1, 0], "b": [0, 1]})', [0.5, 0.5]), ('sentence_vector(["x"], {"a": [1, 2]})', None), ('sentence_vector(["a", "zz", "a"], {"a": [0.3, 0.6]})', [0.3, 0.6])],
         '''
def sentence_vector(words, table):
    vecs = [table[w] for w in words if w in table]
    if not vecs:
        return None
    return [round(sum(v[i] for v in vecs) / len(vecs), 3) for i in range(len(vecs[0]))]
''', 'Collect the known vectors first, then average position by position.', '<p>Averaging was the first way to embed sentences, before Sentence-BERT.</p>')
K.assign('nce', 'm', 'The InfoNCE loss',
         '<p>Write <code>info_nce(sims, tau)</code>. sims is a list where sims[0] is the similarity to the right passage and the rest are negatives. Return &minus;ln( e<sup>sims[0]/tau</sup> / sum of e<sup>s/tau</sup> over all s ), rounded to 4 decimals.</p>',
         '''
import math

def info_nce(sims, tau):
    # your code here
    pass
''', [('info_nce([2, 0, 0], 1)', 0.2395), ('info_nce([1, 1], 1)', 0.6931), ('info_nce([0.8, 0.2], 0.1)', 0.0025)],
         '''
import math

def info_nce(sims, tau):
    exps = [math.exp(s / tau) for s in sims]
    return round(-math.log(exps[0] / sum(exps)), 4)
''', 'Compute every exponent, then the share of the first one.', '<p>Lower temperature makes the loss punish close negatives much harder.</p>')

K.must('Embedding', 'Fixed length vector for meaning from a model. Similar meaning, close vectors. Fixes vocabulary mismatch.')
K.must('Lineage', 'word2vec 2013, BERT 2018, Sentence-BERT 2019, DPR 2020, MTEB 2022, LLM based embedders 2024 to 2026.')
K.must('Training', 'Pairs, InfoNCE loss with temperature, in-batch and hard negatives. Bi-encoder for search, cross-encoder for rerank.')
K.must('Models', 'MiniLM 384, OpenAI 3-small 1,536 and 3-large 3,072, Gemini 3,072, BGE-M3, Qwen3 Embedding, Voyage 4, Cohere embed-v4. Test on your data.')
K.must('Practice', 'One model and version, input limits, prefixes, batching, Matryoshka to cut cost, protect vectors like text.')

T = K.topic(
    slug='rg-embed', topic='rg-embed', step=(2, 'Meaning as numbers', 'rg-f2', 'Embeddings, how they are trained and chosen, and how to measure closeness.', 'Foundations'),
    title='Embeddings: turning meaning into numbers', short='Embeddings', badge='2.1', minutes=55,
    lead='What an embedding is, how word2vec led to sentence embeddings, how contrastive training works in an animation, how to choose a model, Matryoshka dimensions and cost, and the habits of good embedding pipelines.',
    desc='embeddings, vectors, word2vec, Sentence-BERT, Dense Passage Retrieval, contrastive learning, InfoNCE, hard negatives, bi-encoder, cross-encoder, MTEB, all-MiniLM-L6-v2, BGE-M3, Qwen3 Embedding, text-embedding-3, Voyage, Matryoshka, dimensions',
    summary='What embeddings are, how contrastive training makes them, how to choose a model, and Matryoshka dimensions.',
    keywords=['embeddings', 'contrastive learning', 'MTEB', 'Matryoshka', 'embedding model'],
    recap='<p>One model turns every text into a vector so that meaning becomes distance. Pick it on your own data and keep it consistent.</p>',
    added='2026-12-07')
