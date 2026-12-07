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
docs = rng.normal(size=(500, 256))
docs[:, :32] *= 4                            # like a Matryoshka model, the first numbers carry the most meaning
docs /= np.linalg.norm(docs, axis=1, keepdims=True)
query = docs[42] + 0.3 * rng.normal(size=256)

def top10(dim):
    d = docs[:, :dim] / np.linalg.norm(docs[:, :dim], axis=1, keepdims=True)
    q = query[:dim] / np.linalg.norm(query[:dim])
    return set(np.argsort(-(d @ q))[:10])

full = top10(256)
for dim in [256, 128, 64, 32, 16]:
    print(f"{dim:3d} dims: overlap with full top 10 = {len(top10(dim) & full)}/10, storage {dim * 4} bytes")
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
{talk('An embedding is a list of numbers that stands for the meaning of a piece of text. Think of describing a fruit with three numbers: how sweet, how sour, how crunchy. An apple might be 0.7, 0.3, 0.9 and a lemon 0.1, 0.9, 0.2. Two fruits with similar numbers taste alike. An embedding model does the same for text, but with hundreds or thousands of numbers that it learned by itself from huge amounts of text. Sentences with similar meaning get similar numbers, even when they share no words. That is how a search for “money back” can find a page called “refund policy”.')}
{wwh('An embedding is a vector, a fixed length list of numbers, produced by a model so that texts with similar meaning are close together.',
     'It lets computers compare meaning, not just words, which fixes the vocabulary mismatch problem of keyword search.',
     'Feed text into an embedding model and read out its vector. Embed every chunk once, embed each question at search time, and compare them with cosine similarity.')}
{scene('describing fruits with numbers', '<p>Give every fruit three scores: sweet, sour, crunchy. Apple is 0.7, 0.3, 0.9. Pear is 0.8, 0.2, 0.7. Lemon is 0.1, 0.9, 0.2. Without tasting, you can tell that apple and pear are close and lemon is far away. Embedding models score text on hundreds of such hidden qualities.</p>')}
{run('toy')}
{run('match')}
''', kw=['embedding', 'vector', 'meaning', 'semantic', 'dimensions', 'cosine'])

K.lesson('history', 'From word vectors to sentence embeddings', f'''
{talk('In 2013 Tomas Mikolov and colleagues at Google released word2vec. It learned a vector for every word by predicting nearby words, and famously king minus man plus woman landed close to queen. But one vector per word cannot tell a river bank from a money bank, and averaging word vectors loses word order. Transformer models fixed this by reading the whole sentence at once. In 2019 Nils Reimers and Iryna Gurevych showed with Sentence-BERT how to train a transformer so that a whole sentence maps to one vector that works well with cosine similarity. In 2020 Dense Passage Retrieval from Facebook AI showed that such vectors could beat BM25 on open question answering. Every modern embedding model follows that path.')}
{table(['Year', 'Idea', 'Why it mattered'], [
    ['2013', 'word2vec (Mikolov et al., Google)', 'One vector per word learned from context'],
    ['2014', 'GloVe (Stanford)', 'Word vectors from co-occurrence counts'],
    ['2018', 'BERT (Google)', 'Context aware vectors from a transformer'],
    ['2019', 'Sentence-BERT (Reimers and Gurevych)', 'One good vector per sentence for fast search'],
    ['2020', 'Dense Passage Retrieval (Karpukhin et al.)', 'Dense vectors beat BM25 on open domain QA'],
    ['2022', 'E5, GTE, MTEB benchmark', 'General purpose embedders and a common leaderboard'],
    ['2024 to 2026', 'LLM based embedders (Qwen3 Embedding, Gemini Embedding, NV-Embed and others)', 'Long inputs, many languages, flexible sizes']])}
{see('genai', 'ga-embed', 'Embeddings in Generative AI', 'How token embeddings work inside a transformer.')}
''', kw=['word2vec', 'GloVe', 'BERT', 'Sentence-BERT', 'Dense Passage Retrieval', 'transformer', 'history'])

K.lesson('train', 'How embedding models are trained', f'''
{talk('Embedding models are trained with pairs: a question and the passage that answers it, a title and its article, a search query and the page people clicked. In each training step the model sees a batch of pairs. For every question, its own passage is the positive, and all the other passages in the batch are negatives. The loss, called InfoNCE or contrastive loss, rewards the model when the question is closer to its positive than to every negative. Over millions of pairs the model learns which meanings belong together. Hard negatives, passages that look similar but do not answer the question, make the model much sharper. Play the animation to watch pairs move together.')}
{viz('rgcontrast')}
{fx('Contrastive (InfoNCE) loss for one question q', 'L = &minus; log ( e<sup>sim(q, p<sup>+</sup>) / &tau;</sup> / &Sigma;<sub>j</sub> e<sup>sim(q, p<sub>j</sub>) / &tau;</sup> )', 'p<sup>+</sup> is the right passage, the sum runs over the right passage and all negatives, &tau; is the temperature.', key=True)}
{run('infonce')}
{deep('Bi-encoders and cross-encoders', '<p>An embedding model is a <b>bi-encoder</b>: the question and each passage are encoded separately into vectors, so passages can be encoded once and stored. A <b>cross-encoder</b> reads the question and a passage together and outputs one relevance score. It is more accurate but must run for every pair at question time, so it is too slow to search millions of passages. Systems use the bi-encoder to find candidates and a cross-encoder to rerank the best few, which you build in the Hybrid search section.</p>')}
''', kw=['contrastive learning', 'InfoNCE', 'temperature', 'positives', 'negatives', 'hard negatives', 'in-batch negatives', 'bi-encoder', 'cross-encoder'])

K.lesson('models', 'Choosing an embedding model', f'''
{talk('There are dozens of embedding models, and picking one is a real engineering decision. Look at five things. Quality on retrieval tasks like yours, which the MTEB leaderboard measures across many datasets and languages. The number of dimensions, which sets storage and search cost. The maximum input length, from a few hundred tokens for small models to tens of thousands for new ones. Languages, if your users write in Hindi, Tamil or Spanish. And where it runs: an open model on your own machine keeps data private and has no per call cost, while an API model needs no hardware. Leaderboards are a starting point only. Always test the top few on a small set of your own real questions.')}
{stack([
    ['all-MiniLM-L6-v2 (sentence-transformers)', '384 dimensions, inputs up to 256 word pieces, very fast on a laptop', 'Learning, prototypes, English'],
    ['BGE-M3 (BAAI)', 'Open, 100 plus languages, 8,192 tokens, dense plus sparse plus multi-vector output', 'Multilingual and hybrid search'],
    ['Qwen3 Embedding (Alibaba)', 'Open weights in several sizes, long inputs, strong on MTEB', 'Self hosted high quality'],
    ['text-embedding-3-small and -large (OpenAI)', '1,536 and 3,072 dimensions, a dimensions parameter to shorten them', 'Simple hosted option'],
    ['Gemini Embedding (Google)', '3,072 dimensions, many languages', 'Google Cloud users'],
    ['Voyage 4 family (Voyage AI)', 'Released January 2026, sizes from lite to large, flexible dimensions', 'Suggested in Anthropic’s docs, since Claude has no embedding model'],
    ['Cohere embed-v4', 'Selectable 256 to 1,536 dimensions, text and images', 'Enterprise and multimodal search']])}
{steps('How to pick one in an afternoon', [
    'Write 30 to 50 real questions and mark the passage that answers each.',
    'Shortlist three models from MTEB that fit your languages, length and budget.',
    'Embed your chunks with each model and measure recall at 5 (later chapters show how).',
    'Pick the best quality per rupee or dollar, and write the model name and version next to every stored vector.'])}
{api('embed_local.py', ST, {3: 'Downloads about 90 MB the first time.', 7: 'Normalised vectors make the dot product equal to cosine.', 9: 'One matrix product scores all documents.'})}
{note('Some models expect a prefix. E5 models want “query: ” before questions and “passage: ” before documents. Read the model card, because a missing prefix silently lowers quality.', 'warn')}
''', kw=['MTEB', 'MMTEB', 'all-MiniLM-L6-v2', 'BGE-M3', 'Qwen3 Embedding', 'text-embedding-3', 'Gemini Embedding', 'Voyage', 'Cohere embed', 'prefixes', 'choosing a model'])

K.lesson('dims', 'Dimensions, Matryoshka and cost', f'''
{talk('More dimensions can hold more meaning, but every number costs storage and search time. A million vectors of 3,072 float numbers take about 12 gigabytes, while 384 numbers take about 1.5. Matryoshka Representation Learning, named after the Russian nesting dolls, trains a model so that the first numbers carry the most important meaning. You can then cut a long vector down to its first 256 or 512 numbers, normalise it again, and keep most of the quality. OpenAI’s text-embedding-3 models and several open models support this, and OpenAI exposes it as a dimensions parameter. The program below shows ranking surviving the cut.')}
{fx('Storage for float32 vectors', 'bytes = number of vectors &times; dimensions &times; 4', 'Halve the dimensions and you halve memory and the work per comparison.', key=True)}
{run('mrl')}
{api('embed_openai.ts', OAI_TS, {3: 'The official OpenAI SDK for TypeScript.', 7: 'Ask for 512 numbers instead of the full 1,536.', 10: 'Vectors come normalised, so the dot product is the cosine.'}, lang='typescript')}
''', kw=['dimensions', 'Matryoshka', 'MRL', 'truncation', 'storage', 'float32', 'cost'])

K.lesson('practice', 'Embeddings in practice', f'''
{talk('A few habits separate good embedding pipelines from bad ones. Use exactly one model and version for both documents and questions, and store the model name next to every vector so you know when to re-embed. Normalise vectors once. Keep chunks within the model’s input limit, because extra text is silently cut off. Embed in batches to save time and money. Cache the embeddings of repeated questions. Watch for language: a model trained mostly on English will place Hindi text badly. And remember that embeddings can leak meaning: research has shown that text can often be rebuilt from its embedding, so protect vector stores like the original documents.')}
{table(['Habit', 'Why'], [
    ['One model and version for documents and questions', 'Vectors from different models cannot be compared'],
    ['Store the model name with each vector', 'You will know what to re-embed after an upgrade'],
    ['Respect the input limit', 'Longer text is truncated without an error'],
    ['Batch and cache', 'Fewer calls, lower cost, faster indexing'],
    ['Check languages and domain', 'Medical, legal and code text may need a specialised model'],
    ['Protect the vectors', 'Embedding inversion can recover much of the original text']])}
{ts('average_vectors.ts', AVG_TS, {8: 'Look up each known word and average the vectors.', 13: 'Cosine: dot product over the two lengths.', 19: 'money back is closest to refund policy.'})}
{see('ai-security', 'as-output', 'RAG security in AI Security', 'Why vector stores need the same protection as the original documents.')}
''', kw=['best practices', 'versioning', 'batching', 'caching', 'multilingual', 'embedding inversion', 'privacy'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that an embedding is a list of numbers for meaning. An intermediate engineer chooses a model with MTEB, normalises vectors and stores the model version. A professional evaluates models on their own questions, uses Matryoshka sizes to save money and plans re-embedding. An expert fine tunes embedders on their own pairs with hard negatives and tracks drift in production.')}
{ladder(
    '<p>Text becomes a list of numbers. Similar meaning, similar numbers.</p>',
    '<p>Sentence embeddings, cosine similarity, choosing a model from MTEB, normalising, prefixes.</p>',
    '<p>Contrastive training, hard negatives, Matryoshka truncation, multilingual models, cost planning.</p>',
    '<p>Fine tuning embedders on domain pairs, distillation from cross-encoders, multi-vector models, embedding drift.</p>')}
{grow('Explain embeddings with fruit scores.', 'Pick and test a model on your data.', 'Train and run embedders for a product.')}
{setup('Run an embedding model on your laptop', [
    ['Python', 'Install Python 3.12 or newer, then create a virtual environment: <code>python -m venv .venv</code>.'],
    ['Install', '<code>pip install sentence-transformers</code> (it brings PyTorch).'],
    ['Run', 'Save embed_local.py from lesson 4 and run it. The first run downloads the model.'],
    ['Try more', 'Change the questions and see which document wins. Then swap in <code>BAAI/bge-small-en-v1.5</code> and compare.']])}
{lab('Embeddings against BM25', 'Take the 15 paragraphs from the BM25 lab of the last chapter. Embed them with all-MiniLM-L6-v2. Ask the same five questions and the synonym question. Write down where embeddings beat BM25 and where BM25 still wins, for example on a product code.')}
''', kw=['beginner', 'expert', 'fine tuning embeddings', 'setup', 'sentence-transformers'])

K.lesson('recap', 'Chapter summary', f'''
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
