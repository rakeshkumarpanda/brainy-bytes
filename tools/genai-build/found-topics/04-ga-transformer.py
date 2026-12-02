# Foundations 2.1: the transformer inside an LLM. Checked against Vaswani et al., "Attention Is All You Need"
# (2017, scaled dot product attention and multi head attention), Radford et al. (GPT-2, 2019, decoder only with
# pre layer norm), Su et al., "RoFormer" (2021, rotary position embeddings), Ainslie et al., "GQA" (2023, grouped
# query attention), Dao et al., "FlashAttention" (2022), Touvron et al., "Llama 2" (2023: the 7B model has 32
# layers, model width 4,096 and 32 heads) and Brown et al. (GPT-3, 2020: 96 layers, width 12,288, 96 heads).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene, frac, sqrt
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see

chapter('ga-transformer')
K = Kit()

K.code('attention', r'''
# Scaled dot product attention with a causal mask, for 4 tokens and vectors of size 3
import numpy as np

np.random.seed(1)
X = np.random.randn(4, 3).round(2)            # 4 token vectors (after the embedding layer)
Wq, Wk, Wv = (np.random.randn(3, 3).round(2) for _ in range(3))
Q, K_, V = X @ Wq, X @ Wk, X @ Wv             # queries, keys, values

scores = Q @ K_.T / np.sqrt(3)                # how well each query matches each key
mask = np.triu(np.ones((4, 4)), k=1) == 1     # True above the diagonal: the future
scores[mask] = -np.inf                        # the future gets weight 0 after softmax
weights = np.exp(scores - scores.max(axis=1, keepdims=True))
weights = weights / weights.sum(axis=1, keepdims=True)
print("attention weights (each row sums to 1):\n", weights.round(2))
out = weights @ V                             # each token becomes a weighted mix of values
print("output shape:", out.shape)
''')

K.code('block', r'''
# One decoder block: attention, then a feed forward network, each with a residual connection and layer norm
import numpy as np

def layer_norm(x, eps=1e-5):
    return (x - x.mean(-1, keepdims=True)) / np.sqrt(x.var(-1, keepdims=True) + eps)

def attention(x):                       # stand in: average over the current and earlier tokens
    n = len(x)
    w = np.tril(np.ones((n, n))) / np.arange(1, n + 1)[:, None]
    return w @ x

def feed_forward(x, W1, W2):
    return np.maximum(0, x @ W1) @ W2   # widen, ReLU, narrow back

rng = np.random.default_rng(0)
d = 4
x = rng.normal(size=(3, d))
W1, W2 = rng.normal(size=(d, 4 * d)) * 0.5, rng.normal(size=(4 * d, d)) * 0.5
h = x + attention(layer_norm(x))        # residual: add the result to the input
y = h + feed_forward(layer_norm(h), W1, W2)
print("input shape", x.shape, "-> output shape", y.shape, "(same shape, so blocks can be stacked)")
''')

K.code('count', r'''
# Rough parameter count of a decoder only transformer: about 12 * layers * d^2, plus the embedding table
def params(layers, d, vocab):
    per_block = 4 * d * d + 8 * d * d          # attention (Q, K, V, output) + feed forward (d -> 4d -> d)
    return layers * per_block + vocab * d

for name, L, d, V in [("GPT-2 small", 12, 768, 50257), ("Llama 2 7B like", 32, 4096, 32000), ("GPT-3", 96, 12288, 50257)]:
    print(f"{name:16s} layers={L:3d} d={d:6d} -> about {params(L, d, V) / 1e9:7.2f} billion parameters")
''')

K.code('kvcache', r'''
# The KV cache: keys and values of earlier tokens are kept so each new token needs only one new row
def kv_bytes(layers, d, tokens, bytes_per=2):
    return 2 * layers * d * tokens * bytes_per     # 2 = one key and one value per layer

for tokens in (1_000, 8_000, 32_000):
    gb = kv_bytes(32, 4096, tokens) / 1e9
    print(f"{tokens:6d} tokens -> {gb:6.2f} GB of KV cache for a 32 layer, width 4096 model (16 bit)")
print("Grouped query attention shares keys and values across heads and cuts this several times.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('big', 'The big picture: a stack of blocks', f'''
{talk('Almost every large language model is a decoder only transformer. Text goes in as token ids. Each id is turned into a vector by the embedding table, and some position information is added so the model knows the order. Then the vectors pass through a tall stack of identical blocks, often 32, 80 or more. Each block has two parts: attention, where every token gathers information from earlier tokens, and a feed forward network, where each token’s vector is processed on its own. At the top, a final layer turns the last token’s vector into a score for every token in the vocabulary, and softmax turns the scores into chances for the next token. That is the whole machine. Everything else is size and training.')}
{wwh('A transformer is a neural network made of repeated blocks of attention and feed forward layers. LLMs use the decoder only kind, which predicts the next token from earlier ones.',
     'Attention lets every token use information from any earlier token directly, and the whole sequence is processed in parallel during training, which made training on huge data possible.',
     'Embed the tokens, add position information, pass through N blocks (attention, then feed forward, each with a residual connection and normalisation), then project to vocabulary scores and apply softmax.')}
{steps('One forward pass, from text to the next token', [
    'Tokenize the text into ids, for example 12 ids.',
    'Look up each id in the embedding table: 12 vectors of width d (for example 4,096).',
    'Add position information (most new models rotate the vectors with RoPE inside attention).',
    'Block 1: masked self attention mixes earlier tokens into each vector, then a feed forward network refines each vector.',
    'Repeat for every block in the stack, such as 32 blocks.',
    'Take the last token’s final vector and multiply by the output matrix: one score (logit) per vocabulary token.',
    'Softmax turns logits into probabilities. Pick the next token, append it and go again.'])}
{see('deep-learning', 'dl-transformers', 'Attention and transformers in Deep Learning', 'The full encoder and decoder design, positional encoding maths and training, built from scratch.')}
''', kw=['transformer', 'decoder only', 'block', 'embedding', 'positional information', 'logits', 'softmax', 'forward pass'])

K.lesson('attn', 'Self attention, step by step', f'''
{talk('Attention is how a token gathers context. Each token makes three vectors from its embedding: a query, which is what it is looking for, a key, which is what it offers, and a value, which is what it will share. The token compares its query with the keys of all earlier tokens using dot products. Big dot products mean a good match. The scores are divided by the square root of the vector size, so they do not grow too large, and softmax turns them into weights that add up to one. The new vector for the token is the weighted mix of the values. In the animation, type a sentence and watch the row for the word it put most of its weight on the noun it refers to. The grey cells are the causal mask: no token may look at the future, otherwise the model could cheat during training by peeking at the next word.')}
{viz('gaattn')}
{fx('Scaled dot product attention', f'Attention(Q, K, V) = softmax({frac("Q K<sup>T</sup>", sqrt("d<sub>k</sub>"))} + M) V', 'Q, K, V are the queries, keys and values. d<sub>k</sub> is the key size. M is the causal mask: 0 on and below the diagonal, minus infinity above it.', key=True)}
{run('attention')}
{see('nlp', 'nn-attention', 'Attention in the NLP subject', 'How attention started in encoder decoder translation models, before transformers.')}
''', kw=['self attention', 'query', 'key', 'value', 'scaled dot product attention', 'causal mask', 'softmax', 'square root of d_k'])

K.lesson('heads', 'Many heads, many layers, and the feed forward part', f'''
{talk('One attention pattern is not enough, because language has many kinds of links at once: grammar, who did what, which word a pronoun means, what topic we are on. So each layer runs several attention heads in parallel, each with its own query, key and value weights, and their results are joined back together. This is multi head attention. Llama 2 7B uses 32 heads in each of its 32 layers. After attention, every token passes through a feed forward network on its own, usually widening the vector about four times and narrowing it again. Researchers think much of a model’s factual knowledge is stored in these feed forward weights. Residual connections add each part’s result to its input, and layer normalisation keeps the numbers in a steady range, which together let very deep stacks train well.')}
{run('block')}
{table(['Model', 'Layers', 'Width d', 'Heads'], [
    ['GPT-2 small (2019)', '12', '768', '12'],
    ['Llama 2 7B (2023)', '32', '4,096', '32'],
    ['GPT-3 175B (2020)', '96', '12,288', '96']])}
{run('count')}
{fx('Rule of thumb for size', 'parameters &asymp; 12 &times; layers &times; d<sup>2</sup> + vocabulary &times; d', 'Attention has about 4d<sup>2</sup> weights per layer and the feed forward network about 8d<sup>2</sup> (widening to 4d and back).')}
''', kw=['multi head attention', 'heads', 'feed forward network', 'MLP', 'residual connection', 'layer normalisation', 'parameter count', 'Llama 2 7B', 'GPT-3'])

K.lesson('pos', 'Word order: position information', f'''
{talk('Attention on its own does not know word order. Dog bites man and man bites dog contain the same tokens. So the model needs position information. The original transformer added fixed sine and cosine patterns to each embedding. GPT-2 learned one position vector per slot. Most modern open models, such as Llama, use rotary position embedding, RoPE, introduced by Su and colleagues in 2021. RoPE rotates each query and key by an angle that depends on its position, so the dot product between two tokens depends on how far apart they are. This design also makes it easier to stretch a model to longer contexts later.')}
{versus('Ways to give the model word order', ['', 'Sinusoidal (2017)', 'Learned (GPT-2)', 'RoPE (Llama and most new models)'], [
    ['How', 'Add fixed sine and cosine waves', 'Add a learned vector per position', 'Rotate queries and keys by a position angle'],
    ['Longer texts than trained on', 'Works poorly', 'Impossible beyond the table', 'Can be stretched with scaling tricks'],
    ['Captures', 'Absolute position', 'Absolute position', 'Relative distance inside attention']],
    'RoPE is the common choice today because attention scores then depend on relative distance.')}
''', kw=['positional encoding', 'sinusoidal', 'learned position embedding', 'RoPE', 'rotary position embedding', 'relative position', 'context extension'])

K.lesson('cost', 'Why long context is expensive: n squared and the KV cache', f'''
{talk('Attention compares every token with every earlier token, so the work grows with the square of the text length. Double the text and attention costs about four times as much. Engineers have many tricks. FlashAttention, from Dao and colleagues in 2022, computes exactly the same result but arranges the work to fit fast GPU memory, which made long contexts practical. While writing an answer, the model reuses the keys and values of all earlier tokens instead of recomputing them. They are stored in the KV cache, and that cache can use more memory than the model itself for long texts. Grouped query attention, used by Llama 2 70B and many later models, shares keys and values across several heads to shrink the cache.')}
{run('kvcache')}
{fxs(fx('Attention work', 'cost &prop; n<sup>2</sup> &times; d', 'n is the number of tokens. Doubling n roughly quadruples attention work.', key=True),
     fx('KV cache size', 'bytes = 2 &times; layers &times; d &times; tokens &times; bytes per number', 'Without grouped query attention. With GQA, divide by the number of query heads per key value head.'))}
{note('Long context is never free. Each extra token adds memory and time for every later token, so send what the model needs, not everything you have.', 'warn')}
''', kw=['quadratic attention', 'n squared', 'FlashAttention', 'KV cache', 'grouped query attention', 'GQA', 'long context', 'memory'])

K.lesson('kinds', 'Encoder, decoder and encoder decoder models', f'''
{talk('The 2017 transformer had two halves. The encoder reads the whole input in both directions. The decoder writes output left to right. Later models kept one half or both. BERT, from 2018, is encoder only: it sees the whole sentence at once and is great for understanding tasks such as classification and search, but it does not write text. GPT and almost every chat model are decoder only: they predict the next token and can write anything. T5 is encoder decoder, a design still used for translation and some summarisation. For building chat assistants and agents today, you will almost always use decoder only models, while encoder models still power many embedding and reranking systems.')}
{table(['Type', 'Sees', 'Good at', 'Examples'], [
    ['Encoder only', 'Whole input, both directions', 'Classification, embeddings, reranking', 'BERT, RoBERTa, many embedding models'],
    ['Decoder only', 'Only earlier tokens (causal mask)', 'Writing, chat, code, agents', 'GPT, Claude, Llama, Mistral, Gemma'],
    ['Encoder decoder', 'Encoder all, decoder earlier outputs', 'Translation, summarisation', 'T5, BART, the original transformer']])}
''', kw=['encoder only', 'decoder only', 'encoder decoder', 'BERT', 'T5', 'GPT', 'bidirectional', 'causal'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a transformer reads all the words and lets each word look at the others. A student can write attention with NumPy and explain the mask. A professional reasons about context length, KV cache memory and model size when choosing and serving models. An expert works on efficient attention, mixture of experts, long context methods and interpretability of attention heads and feed forward neurons.')}
{ladder(
    '<p>The model reads all the words so far. Each word looks back at the words that matter to it, then the model guesses the next word.</p>',
    '<p>softmax(QK<sup>T</sup> / &radic;d<sub>k</sub> + mask)V, multi head attention, feed forward layers, residual connections, layer norm and RoPE, stacked N times.</p>',
    '<p>Cost grows with n<sup>2</sup>, the KV cache grows with layers &times; width &times; tokens, and GQA and FlashAttention make long context practical. These drive latency and price.</p>',
    '<p>Mixture of experts, state space and linear attention alternatives, sparse attention, long context extrapolation, and mechanistic interpretability of heads and circuits.</p>')}
{grow('Explain attention in plain words.', 'Implement attention and a decoder block.', 'Reason about memory, speed and architecture trade offs.')}
''', kw=['beginner', 'expert', 'mixture of experts', 'interpretability', 'state space models'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Decoder only transformer</b>: embed, add position, N blocks of attention plus feed forward, logits, softmax.',
    '<b>Attention</b> = softmax(QK<sup>T</sup> / &radic;d<sub>k</sub> + M)V. The causal mask stops looking ahead.',
    '<b>Multi head</b>: several patterns per layer. Feed forward widens about 4 times. Residuals and layer norm.',
    '<b>Size</b> &asymp; 12 &times; L &times; d<sup>2</sup> + V &times; d. Llama 2 7B: 32 layers, d 4,096, 32 heads.',
    '<b>Position</b>: sinusoidal, learned, or RoPE (relative, rotates queries and keys).',
    '<b>Cost</b>: attention &prop; n<sup>2</sup>. KV cache = 2 &times; L &times; d &times; tokens &times; bytes. FlashAttention, GQA.'],
    'Foundations 2.2: how these weights are learned in pretraining, and why scale matters.')}
{files('Two tasks: causal softmax weights for one row, and a KV cache size calculator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which kind of transformer do most chat models use?', ['Encoder only', 'Decoder only', 'No transformer', 'Convolutional'], 1, 'They write left to right.', 'GPT, Claude and Llama are decoder only.')
K.quiz('e', 'What does the causal mask stop?', ['Long words', 'A token looking at future tokens', 'Spaces', 'Training'], 1, 'No peeking.', 'Otherwise the model could copy the next word in training.')
K.quiz('e', 'After softmax, each attention row…', ['Adds up to 1', 'Adds up to 0', 'Is all zeros', 'Is negative'], 0, 'Weights.', 'They are the mixing proportions.')
K.quiz('m', 'Why divide the scores by the square root of d<sub>k</sub>?', ['To save memory', 'To keep scores in a range where softmax is not too sharp', 'To make them negative', 'It is required by law'], 1, 'Big vectors give big dot products.', 'Very large scores make softmax almost one hot and gradients tiny.')
K.quiz('m', 'What do the query, key and value vectors do?', ['All the same job', 'Query asks, key offers, value is what gets shared', 'They store the vocabulary', 'They are position numbers'], 1, 'Search analogy.', 'Weights come from query and key, content from values.')
K.quiz('m', 'Why use several attention heads?', ['To use more memory', 'Each head can learn a different kind of link between tokens', 'To slow training', 'To sort the vocabulary'], 1, 'Many relations at once.', 'Grammar, references and topic can be tracked in parallel.')
K.quiz('m', 'What is RoPE?', ['A loss function', 'Rotary position embedding that rotates queries and keys by position', 'A tokenizer', 'A dataset'], 1, 'Rotation.', 'Su and colleagues, 2021, used by Llama and others.')
K.quiz('h', 'If the text length doubles, attention work grows about…', ['2 times', '4 times', '8 times', 'Not at all'], 1, 'n squared.', '(2n)<sup>2</sup> = 4n<sup>2</sup>.')
K.quiz('h', 'What does the KV cache store?', ['The vocabulary', 'Keys and values of earlier tokens so they are not recomputed', 'User passwords', 'The final answer'], 1, 'Reuse.', 'Each new token adds one row per layer.')
K.quiz('h', 'Which technique shares keys and values across heads to shrink the KV cache?', ['Dropout', 'Grouped query attention', 'Beam search', 'BPE'], 1, 'GQA.', 'Ainslie and colleagues, 2023.')
K.quiz('x', 'In an interview: why could BERT not simply be used as a chatbot?', ['It is too small', 'It is encoder only and sees the whole input both ways, so it is not trained to write the next token', 'It has no attention', 'It cannot be fine tuned'], 1, 'Bidirectional.', 'It is built for understanding, not generation.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Scores for one row are 2 and 0. What weight does softmax give the first one? Round to 3 decimals.', '0.881', 'e<sup>2</sup> over the sum.', ['e<sup>2</sup> &asymp; 7.389, e<sup>0</sup> = 1.', 'Sum &asymp; 8.389.', eq('7.389 / 8.389 &asymp; 0.881')], check=round(2.718281828 ** 2 / (2.718281828 ** 2 + 1), 3))
K.calc('e', 'd<sub>k</sub> = 64. What number do you divide the scores by?', '8', 'Square root.', ['Scaling uses &radic;d<sub>k</sub>.', '&radic;64.', eq('8')], check=8)
K.calc('m', 'A model has 32 layers and width 4,096. Estimate its block parameters with 12 &times; L &times; d<sup>2</sup>, in billions. Round to 2 decimals.', '6.44', 'Plug in.', ['d<sup>2</sup> = 16,777,216.', '12 &times; 32 &times; 16,777,216 = 6,442,450,944.', eq('&asymp; 6.44 billion')], check=round(12 * 32 * 4096 ** 2 / 1e9, 2))
K.calc('m', 'A causal attention table for 6 tokens. How many cells may be non zero (on and below the diagonal)?', '21', 'Triangle number.', ['Row i has i allowed cells.', '1 + 2 + 3 + 4 + 5 + 6.', eq('21')], check=21)
K.calc('m', 'Text grows from 4,000 to 12,000 tokens. How many times more attention work? (n squared)', '9', 'Ratio squared.', ['Ratio: 12,000 / 4,000 = 3.', 'Square it.', eq('3<sup>2</sup> = 9')], check=9)
K.calc('h', 'KV cache for 32 layers, width 4,096, 8,000 tokens, 2 bytes per number. Gigabytes (1e9 bytes)? Round to 2 decimals.', '4.19', '2 &times; L &times; d &times; tokens &times; bytes.', ['2 &times; 32 &times; 4,096 = 262,144 numbers per token.', '&times; 8,000 tokens &times; 2 bytes = 4,194,304,000 bytes.', eq('&asymp; 4.19 GB')], check=round(2 * 32 * 4096 * 8000 * 2 / 1e9, 2))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('causal_row', 'm', 'Softmax for one causal row',
         '<p>Write <code>causal_row(scores, i)</code>. scores is a list of n numbers for row i. Positions after i are masked. Return a list of n weights rounded to 3 decimals: softmax over positions 0 to i, and 0.0 for later positions.</p>',
         '''
import math

def causal_row(scores, i):
    # your code here
    pass
''', [('causal_row([1, 1, 5], 1)', [0.5, 0.5, 0.0]), ('causal_row([0, 0, 0], 0)', [1.0, 0.0, 0.0]), ('causal_row([2, 0], 1)', [0.881, 0.119])],
         '''
import math

def causal_row(scores, i):
    allowed = scores[:i + 1]
    m = max(allowed)
    e = [math.exp(s - m) for s in allowed]
    total = sum(e)
    return [round(v / total, 3) for v in e] + [0.0] * (len(scores) - i - 1)
''', 'Softmax only the first i + 1 scores, subtracting the max for stability.', '<p>This is exactly one row of the attention table in the animation.</p>')
K.assign('kv_gb', 'e', 'KV cache calculator',
         '<p>Write <code>kv_gb(layers, d, tokens, bytes_per)</code> that returns the KV cache size in gigabytes (1e9 bytes) rounded to 2 decimals, using 2 &times; layers &times; d &times; tokens &times; bytes_per.</p>',
         '''
def kv_gb(layers, d, tokens, bytes_per):
    # your code here
    pass
''', [('kv_gb(32, 4096, 8000, 2)', 4.19), ('kv_gb(1, 1000, 1000, 1)', 0.0), ('kv_gb(80, 8192, 1000, 2)', 2.62)],
         '''
def kv_gb(layers, d, tokens, bytes_per):
    return round(2 * layers * d * tokens * bytes_per / 1e9, 2)
''', 'One key and one value per layer per token.', '<p>Serving engineers use this to decide how many users fit on one GPU.</p>')

K.must('Decoder only transformer', 'Embed tokens, add position, N blocks (masked self attention then feed forward, residual and layer norm each), logits for every vocab token, softmax.')
K.must('Attention', 'softmax(QK<sup>T</sup> / &radic;d<sub>k</sub> + M)V. Query asks, key offers, value is shared. Causal mask M blocks the future. Rows sum to 1.')
K.must('Heads and size', 'Multi head attention learns several link types. Feed forward widens about 4x. Parameters &asymp; 12 L d<sup>2</sup> + V d.')
K.must('Position', 'Sinusoidal (2017), learned (GPT-2), RoPE (rotates Q and K, relative distance, Llama and most new models).')
K.must('Cost', 'Attention work &prop; n<sup>2</sup>. KV cache = 2 L d tokens bytes. FlashAttention and grouped query attention make long context practical.')

T = K.topic(
    slug='ga-transformer', topic='ga-transformer', step=(2, 'Inside the model', 'ga-f2', 'The transformer, how pretraining and scale give a model its skills, and how it picks each next token.', 'How LLMs work'),
    title='The transformer inside an LLM: attention, blocks and the KV cache', short='The transformer inside an LLM', badge='2.1', minutes=65,
    lead='The decoder only transformer from tokens to the next token, self attention with queries, keys, values and the causal mask on your own sentence, multi head attention and feed forward layers, position information, why long context costs n squared and the KV cache.',
    desc='transformer, decoder only, self attention, query, key, value, causal mask, scaled dot product attention, multi head attention, feed forward, residual, layer norm, RoPE, positional encoding, parameter count, KV cache, FlashAttention, grouped query attention, encoder only, BERT, T5',
    summary='The transformer block by block, attention step by step, heads and size, position, the cost of long context and model types.',
    keywords=['transformer', 'self attention', 'causal mask', 'multi head attention', 'RoPE', 'KV cache'],
    recap='<p>An LLM is a stack of attention and feed forward blocks. Attention mixes earlier tokens with weights from queries and keys. Long context costs n squared, and the KV cache trades memory for speed.</p>',
    added='2026-12-02')
