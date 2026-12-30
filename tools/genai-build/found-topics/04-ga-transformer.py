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
<h3>The assembly line for a sentence</h3>
<p>In a factory for toy trains there is a long belt. At the beginning a bare piece of wood lies on it. At the first station somebody looks at what is lying next to it and marks where the couplings go. At the second somebody grinds it. Then the same again, station by station, 32 times. Each station changes only a little. At the end a finished locomotive comes off the belt.</p>
<p>A large language model is such a belt. At the front words go in. They travel through many equal stations, and at the back there comes a single thing: a list that says how well each possible next word fits.</p>
<p>The stations are called blocks, and each block has two workers. The first looks to the side, &ldquo;What is standing around me, and what does it have to do with me?&rdquo; This is attention. The second looks at nobody. She takes each word on its own and thinks about it, &ldquo;What do I know about this?&rdquo; This is the feed forward network.</p>
<p>That is all. It is astonishing, but there is no third thing. No grammar, no dictionary, no lists of facts. Two workers, one behind the other, 32 or 80 or more times.</p>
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
<h3>Following a sentence once</h3>
<p>Take &ldquo;The capital of France is&rdquo;. That is five pieces.</p>
<p>Each piece becomes a row with, let us say, 4,096 numbers. This is the embedding from the last chapter. Five rows.</p>
<p>Then they go on to the belt. In the first blocks simple things happen: &ldquo;of&rdquo; connects &ldquo;capital&rdquo; with &ldquo;France&rdquo;. In the middle ones it gets more interesting. The row of the last word, &ldquo;is&rdquo;, collects what it needs: there is talk of a capital, and of France. Somewhere in the feed forward networks the knowledge is stored that belongs to this. In the last blocks the row of &ldquo;is&rdquo; turns into something that points in the direction of &ldquo;Paris&rdquo;.</p>
<p>At the end one looks only at this last row. It is compared with each of the 128,256 pieces in the catalogue. &ldquo;Paris&rdquo; gets the highest number.</p>
<p>Then &ldquo; Paris&rdquo; is appended, and now six pieces go on to the belt from the beginning. For each single word of an answer the whole factory runs once.</p>
{see('deep-learning', 'dl-transformers', 'Attention and transformers in Deep Learning', 'The full encoder and decoder design, positional encoding maths and training, built from scratch.')}
''', kw=['transformer', 'decoder only', 'block', 'embedding', 'positional information', 'logits', 'softmax', 'forward pass'])

K.lesson('attn', 'Self attention, step by step', f'''
<h3>The question at the family dinner</h3>
<p>At a large table somebody says, &ldquo;And then he simply drove off with it.&rdquo; Three people look up. Who is &ldquo;he&rdquo;? What is &ldquo;it&rdquo;? Each looks back over what has been said before. &ldquo;Uncle Tomé&rdquo; was mentioned two minutes ago. &ldquo;The caravan&rdquo; as well. The weather too, but that does not fit. In your head you connect &ldquo;he&rdquo; with Tomé and &ldquo;it&rdquo; with the caravan. You do this so fast that you do not notice it.</p>
<p>Attention is precisely this looking back. Each word asks all the earlier ones, &ldquo;Do you have something to do with me?&rdquo; Some answer loudly, most of them hardly at all. And then the word takes something from those who answered, much from the loud ones and little from the quiet ones.</p>
<h3>Three slips of paper per word</h3>
<p>So that this can be calculated, each word writes three slips of paper.</p>
<p>The query: &ldquo;I am looking for a man who was mentioned earlier.&rdquo; The key: &ldquo;I am a man, a relative.&rdquo; The value: &ldquo;And this is what I know: Tomé, 60, caravan.&rdquo;</p>
<p>The word &ldquo;he&rdquo; compares its query with the keys of all the earlier ones. It uses the dot product, as with the arrows in the last chapter. If they point in the same direction, it is a high number. Then all the numbers are turned into shares that together make 1. And then the values are mixed in these shares.</p>
<p>It is like in an office with pigeonholes. The query is what you are looking for. The key is the label on the pigeonhole. The value is what is inside.</p>
{viz('gaattn')}
<h3>Reading the table in the animation</h3>
<p>&ldquo;the animal didnt cross the street because it was tired&rdquo;. Each row belongs to one word. In each row there is how much it looks at whom.</p>
<p>Go to row 8, &ldquo;it&rdquo;. 51% goes to &ldquo;animal&rdquo;. The rest is spread over the others. So the model has found out that &ldquo;it&rdquo; is the animal and not the street. When you read the sentence, you know this because of &ldquo;tired&rdquo;. Streets do not get tired.</p>
<p>The fields at the top right are grey. A word may only look back and never forward. Why? When it is learning, the model is supposed to guess the next word. If it were allowed to look ahead, it could simply copy it. It is like in school, where one covers up the solution.</p>
<p>Set the sharpness to 1. The shares become nearly equal, and each word listens to everybody a bit. At 8 it only listens to one. And type &ldquo;the girl threw her ball&rdquo;. Look at what &ldquo;her&rdquo; is looking at.</p>
{fx('Scaled dot product attention', f'Attention(Q, K, V) = softmax({frac("Q K<sup>T</sup>", sqrt("d<sub>k</sub>"))} + M) V', 'Q, K, V are the queries, keys and values. d<sub>k</sub> is the key size. M is the causal mask: 0 on and below the diagonal, minus infinity above it.', key=True)}
<h3>The formula, piece by piece</h3>
<p>Q K with the small T: all the queries with all the keys. A table of numbers comes out.</p>
<p>Divided by the root of d: with long arrows the numbers get large by themselves. If there are 64 entries, one divides by 8. Otherwise the loudest one would always get everything, and the model could not learn any more.</p>
<p>M is the grey corner. There one adds minus infinity, so that nothing is left over after the softmax.</p>
<p>softmax turns it into shares.</p>
<p>Times V: mix the values.</p>
{run('attention')}
<h3>A small table with real numbers</h3>
<p>Four words. The first row is 1, 0, 0, 0. The first word can only look at itself.</p>
<p>The second: 0.26 and 0.74. A quarter to the first, three quarters to itself.</p>
<p>The fourth: 0.11, 0.45, 0.30, 0.14. It looks mostly at the second.</p>
<p>Add up any row: 0.11 + 0.45 + 0.30 + 0.14 = 1.00. This is always so. Attention can only be distributed, just as you have only one pair of ears. Whoever listens more to one person listens less to the others.</p>
{see('nlp', 'nn-attention', 'Attention in the NLP subject', 'How attention started in encoder decoder translation models, before transformers.')}
''', kw=['self attention', 'query', 'key', 'value', 'scaled dot product attention', 'causal mask', 'softmax', 'square root of d_k'])

K.lesson('heads', 'Many heads, many layers, and the feed forward part', f'''
<h3>Several people read the same contract</h3>
<p>A company gets a contract. The lawyer reads it and pays attention to who is liable. The accountant looks for numbers and dates. The technician checks the measurements. All of them read the same text, but each connects different passages with one another. Afterwards they sit down together, and everybody puts their notes on the table.</p>
<p>A single attention could only watch one kind of connection. So one takes several at the same time, called heads. One perhaps connects pronouns with names. Another verbs with their subject. A third opening brackets with closing ones. Nobody assigns these tasks to them. They come about during the training, and with most heads we do not know precisely what they are doing.</p>
{run('block')}
<h3>Why the shape stays the same</h3>
<p>Three words with four numbers each go in, and three words with four numbers each come out. (3, 4) in, (3, 4) out. It looks boring, and it is the secret of the whole design. As what comes out has the same shape as what goes in, one can put as many blocks one behind the other as one likes. Like Lego.</p>
{table(['Model', 'Layers', 'Width d', 'Heads'], [
    ['GPT-2 small (2019)', '12', '768', '12'],
    ['Llama 2 7B (2023)', '32', '4,096', '32'],
    ['GPT-3 175B (2020)', '96', '12,288', '96']])}
<h3>The second worker</h3>
<p>After the looking round comes the feed forward network. Each word goes in on its own. Its list is stretched to four times the width, something is done with it, and it is pressed together again. Many researchers suspect that most of the knowledge is stored here: that Paris is in France, that water boils at 100 degrees.</p>
<p>And there are two aids without which such a high stack would not stand. The first: each station adds its result to what was there already, instead of replacing it. So nothing gets lost on the way. It is like with a document in which each person writes comments in the margin but nobody erases the original. The second: after each station the numbers are brought to a sensible size again, so that they do not get larger and larger.</p>
{run('count')}
<h3>Calculating the size yourself</h3>
{fx('Rule of thumb for size', 'parameters &asymp; 12 &times; layers &times; d<sup>2</sup> + vocabulary &times; d', 'Attention has about 4d<sup>2</sup> weights per layer and the feed forward network about 8d<sup>2</sup> (widening to 4d and back).')}
<p>Let us check it for GPT-2 small: 12 layers, width 768, catalogue 50,257.</p>
<p>12 × 12 × 768 × 768 = about 85 million 50,257 × 768 = about 39 million Together: about 124 million, so 0.12 billion</p>
<p>For GPT-3: 12 × 96 × 12,288 × 12,288 = about 174 billion. The published number is 175. From two numbers in a data sheet you can calculate the size of a model on the back of an envelope.</p>
<p>And you can see something else. The width is squared. If you make a model twice as wide, it gets four times as large. If you make it twice as deep, only twice.</p>
''', kw=['multi head attention', 'heads', 'feed forward network', 'MLP', 'residual connection', 'layer normalisation', 'parameter count', 'Llama 2 7B', 'GPT-3'])

K.lesson('pos', 'Word order: position information', f'''
<h3>The washing line of photographs</h3>
<p>You have ten photographs of a journey. If they are lying in a pile on the table, you know that there was a beach, a flat tyre and a wedding. But did you have the flat tyre on the way to the wedding or on the way back? Only when they hang on a line one after another is it a story.</p>
<p>Attention sees a pile. It asks everybody, &ldquo;Do you fit with me?&rdquo; and does not notice where somebody stands. &ldquo;Dog bites man&rdquo; and &ldquo;man bites dog&rdquo; would be the same for it. So each word has to be given its place.</p>
{versus('Ways to give the model word order', ['', 'Sinusoidal (2017)', 'Learned (GPT-2)', 'RoPE (Llama and most new models)'], [
    ['How', 'Add fixed sine and cosine waves', 'Add a learned vector per position', 'Rotate queries and keys by a position angle'],
    ['Longer texts than trained on', 'Works poorly', 'Impossible beyond the table', 'Can be stretched with scaling tricks'],
    ['Captures', 'Absolute position', 'Absolute position', 'Relative distance inside attention']],
    'RoPE is the common choice today because attention scores then depend on relative distance.')}
<h3>Three ways of writing down the place</h3>
<p>The first way, from 2017: one adds a fixed pattern of waves to each word. A different pattern at place 1 than at place 2. It is as if each photograph had a different coloured border.</p>
<p>The second: the model learns one pattern of its own for each place. GPT-2 had 1,024 of these. For place 1,025 there was none. Longer texts were simply not possible.</p>
<p>The third is called RoPE and is what nearly everybody uses today. The arrows are turned. The word at place 1 by a small angle, at place 2 by twice as much, at place 3 by three times. If you then compare two words, only the difference of the angles counts, so the distance. &ldquo;Five words before me&rdquo; is the same everywhere, whether at the beginning of the text or on page 200.</p>
<p>Imagine two people on a merry-go-round. It turns all the time, but the one on the horse is always two places in front of the one on the elephant. It is precisely this that matters.</p>
<h3>What it is good for in practice</h3>
<p>If you read that a model has been &ldquo;extended to a million tokens&rdquo;, then something was usually done with these angles. One turns more slowly, so that more places fit into one round. It works, up to a point. But a model that has mostly seen short texts during its training does not automatically become good at long ones just because it can now count them. So if you have long documents, test whether it really finds something on page 300.</p>
''', kw=['positional encoding', 'sinusoidal', 'learned position embedding', 'RoPE', 'rotary position embedding', 'relative position', 'context extension'])

K.lesson('cost', 'Why long context is expensive: n squared and the KV cache', f'''
<h3>Handshakes at a party</h3>
<p>With 3 guests there are 3 handshakes if everybody greets everybody. With 10 guests 45. With 100 guests 4,950. Ten times as many guests, a hundred times as many handshakes.</p>
<p>With attention each word greets each earlier one. So twice as many words, four times the work. This is what is meant by &ldquo;n squared&rdquo;. A page is no problem. A whole book is a very long party.</p>
<h3>Not greeting twice</h3>
<p>When the model writes an answer, it appends one word at a time. In a naive way one would have to have all the words greet each other again each time. This would be silly. The old ones already know each other. So one keeps the slips of paper, the keys and values of all the words so far. Only the new one goes round and greets. This store is called the KV cache.</p>
<p>It saves an enormous amount of time. But it needs space.</p>
{run('kvcache')}
<h3>Calculating the space</h3>
<p>For a model with 32 layers and width 4,096: two slips (key and value), for each layer, with 4,096 numbers, 2 bytes each.</p>
<p>2 × 32 × 4,096 × 2 = 524,288 bytes per word, so half a megabyte. For each single word!</p>
<p>1,000 words: 0.52 GB. 8,000: 4.19 GB. 32,000: 16.78 GB.</p>
<p>The model itself needs 14 GB. So with a long text the notes are larger than the brain. And this is for one single user. If ten people are asking at the same time, you need ten such stores.</p>
{fxs(fx('Attention work', 'cost &prop; n<sup>2</sup> &times; d', 'n is the number of tokens. Doubling n roughly quadruples attention work.', key=True),
     fx('KV cache size', 'bytes = 2 &times; layers &times; d &times; tokens &times; bytes per number', 'Without grouped query attention. With GQA, divide by the number of query heads per key value head.'))}
<h3>How people get by</h3>
<p>Several heads share one slip. If four heads use the same keys, the store shrinks to a quarter. This is called grouped query attention, and nearly all the new models have it.</p>
<p>And there is a method, FlashAttention, that does the same calculation in a cleverer order, so that the graphics card has to walk to the cellar less often. The result is the same to the last digit, only faster.</p>
<p>For you as a user there is one lesson in it. Long texts are not free, even if they fit in. They cost money, time, and memory, and in most cases the model only needs three of the 200 pages. So think about which ones before you throw all of them in.</p>
{note('Long context is never free. Each extra token adds memory and time for every later token, so send what the model needs, not everything you have.', 'warn')}
''', kw=['quadratic attention', 'n squared', 'FlashAttention', 'KV cache', 'grouped query attention', 'GQA', 'long context', 'memory'])

K.lesson('kinds', 'Encoder, decoder and encoder decoder models', f'''
<h3>The reader, the storyteller and the interpreter</h3>
<p>Three people work in a radio station. The first reads texts that come in and sorts them: politics, sport, complaint. She reads the whole sheet, front and back, before she decides. She does not write anything herself.</p>
<p>The second tells stories, live. He says one word after another and only knows what he has already said.</p>
<p>The third is an interpreter. She first listens to the whole sentence in one language, and then she says it, word by word, in another.</p>
{table(['Type', 'Sees', 'Good at', 'Examples'], [
    ['Encoder only', 'Whole input, both directions', 'Classification, embeddings, reranking', 'BERT, RoBERTa, many embedding models'],
    ['Decoder only', 'Only earlier tokens (causal mask)', 'Writing, chat, code, agents', 'GPT, Claude, Llama, Mistral, Gemma'],
    ['Encoder decoder', 'Encoder all, decoder earlier outputs', 'Translation, summarisation', 'T5, BART, the original transformer']])}
<h3>Which is which</h3>
<p>The reader is an encoder, such as BERT. Each word may look in both directions, also ahead. This is good for understanding. It is fast and small. Whoever needs embeddings for a search or wants to sort letters often uses one of these without knowing it.</p>
<p>The storyteller is a decoder. Only looking back is allowed. Practically all the chat models are of this kind: GPT, Claude, Llama, Mistral, Gemma.</p>
<p>The interpreter is both, one behind the other. This is what the original from 2017 looked like, since it was meant for translating. T5 is of this kind.</p>
<h3>Why the storyteller won</h3>
<p>One might think that somebody who can look in both directions understands more. This is true. But the storyteller has an advantage that nobody had expected: you can put any task into the form of a story. &ldquo;Translate into French: Good morning. Answer:&rdquo; and he continues. &ldquo;Is this review positive? Answer:&rdquo; and he continues. One single kind of model, one single kind of training, and it can do everything. For this one accepts that he sometimes needs more effort than a specialist.</p>
<p>If you have a clearly limited task that comes a million times, take the reader all the same. It costs a hundredth.</p>
''', kw=['encoder only', 'decoder only', 'encoder decoder', 'BERT', 'T5', 'GPT', 'bidirectional', 'causal'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The model reads all the words so far. Each word looks back at the words that matter to it, then the model guesses the next word.</p>',
    '<p>softmax(QK<sup>T</sup> / &radic;d<sub>k</sub> + mask)V, multi head attention, feed forward layers, residual connections, layer norm and RoPE, stacked N times.</p>',
    '<p>Cost grows with n<sup>2</sup>, the KV cache grows with layers &times; width &times; tokens, and GQA and FlashAttention make long context practical. These drive latency and price.</p>',
    '<p>Mixture of experts, state space and linear attention alternatives, sparse attention, long context extrapolation, and mechanistic interpretability of heads and circuits.</p>')}
{grow('Explain attention in plain words.', 'Implement attention and a decoder block.', 'Reason about memory, speed and architecture trade offs.')}
<h3>A second example: the village newspaper of Santa Clara</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Santa Clara eleven people sit round a long table every Thursday and produce a page for the notice board. They do it in a peculiar way. In the middle there is a sentence which is not finished. Each of the eleven is responsible for one word of it and has a sheet in front of them on which there is everything that they know about their word.</p>
<p>There are several rounds. In each round there are two parts. In the first part people may look round. Each asks those on their left, only on the left, &ldquo;Do you have something for me?&rdquo; Lucía has the word &ldquo;she&rdquo;. She asks along the row. &ldquo;I am a bench,&rdquo; says the first. &ldquo;I am the mayor,&rdquo; says the third. Lucía takes a lot from the third and copies it on to her sheet. In the second part nobody talks. Each looks at their own sheet and adds what they know from their own memory. With &ldquo;the mayor&rdquo; it occurs to somebody: &ldquo;Her name is Dolores, she has a dog.&rdquo;</p>
<p>Then the next round. Now others can ask Lucía, and on her sheet there is already &ldquo;Dolores, dog&rdquo;. The news travels. Somebody who sits right at the end and never talked to the mayor knows about the dog after three rounds.</p>
<p>Why only to the left? The teacher had insisted on it. &ldquo;On the right is what comes next. We are supposed to guess that. If you peep, you will not learn anything.&rdquo;</p>
<p>In the beginning only one person had asked, about people. Then the baker said, &ldquo;I need times and prices.&rdquo; The bus driver wanted places. Since then each goes round with several questions at the same time, each with a coloured pencil of its own.</p>
<p>One evening the draught mixes up the sheets, and &ldquo;The dog bit the mayor&rdquo; becomes &ldquo;The mayor bit the dog&rdquo;. It hung on the board for a whole morning. After that each sheet got a number, and later they became more precise: what counts is not the number but who sits how many places next to whom.</p>
<p>At the end of the last round everybody looks at the sheet of the person on the far right. From this sheet alone they decide what the next word is. It is written down, a twelfth person sits down, and it begins again. The sheets of the others are kept. &ldquo;We do not have to ask all over again,&rdquo; says Lucía. But the cupboard with the sheets gets fuller and fuller. For the annual report with 3,000 words they needed the whole gymnasium.</p>
<p>A visitor asks, &ldquo;And who of you decides what is written?&rdquo; They look at one another. Nobody. &ldquo;Where does it say that the mayor has a dog?&rdquo; Somebody thinks they know: &ldquo;With me, in my memory.&rdquo; Somebody else says the same. In the end it is on eleven sheets, a little on each.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Attention shows us what the model is thinking.&rdquo; The coloured tables are beautiful, and one reads a lot into them. &ldquo;Look, it connects &rsquo;it&rsquo; with &rsquo;animal&rsquo;, so it has understood the sentence.&rdquo; It may be. But there are dozens of heads in dozens of layers, and in many of them you see things that make no sense to anybody. Somebody picks out the one that looks good and shows it in a presentation. It is one piece of evidence, not a window into the mind.</p>
''', kw=['beginner', 'expert', 'mixture of experts', 'interpretability', 'state space models'])

K.lesson('recap', 'Chapter summary', f'''
<p>Read out this sentence to somebody: &ldquo;The trophy did not fit into the suitcase because it was too large.&rdquo; What was too large? Then replace &ldquo;large&rdquo; with &ldquo;small&rdquo;. One single word, and &ldquo;it&rdquo; suddenly means something different. Draw an arrow on paper from &ldquo;it&rdquo; to the word it belongs to, once for each version. You have just drawn attention.</p>
<p>Then calculate how large a model with 24 layers, width 2,048 and 50,000 pieces is. You should get about 1.3 billion.</p>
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
