# Foundations 2.2: pretraining, scaling laws and post training. Checked against Kaplan et al., "Scaling Laws for
# Neural Language Models" (2020), Hoffmann et al., "Training Compute-Optimal Large Language Models" (Chinchilla,
# 2022: about 20 tokens per parameter, Chinchilla 70B on 1.4 trillion tokens beat Gopher 280B, fitted loss
# L = 1.69 + 406.4 / N^0.34 + 410.7 / D^0.28), Besiroglu et al., "Chinchilla Scaling: A replication attempt" (Epoch AI,
# 2024: the published fit implies about 70 tokens per parameter, their re-fit E = 1.8172, A = 482.01, B = 2085.43,
# alpha = 0.3478, beta = 0.3658 implies about 20), the Llama 2 paper (Touvron et al., 2023: 2 trillion tokens, 184,320
# A100 GPU hours for the 7B model), Meta's Llama 3 announcement (April 2024, over 15 trillion tokens), the Common
# Crawl project, Penedo et al., "The FineWeb Datasets" (2024), and Ouyang et al., "Training language models to follow
# instructions with human feedback" (InstructGPT, 2022).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see

chapter('ga-pretrain')
K = Kit()

K.code('loss', r'''
# The training signal: cross entropy loss on the next token, and perplexity
import math

# the model's chances for the next token after "the cat sat on the"
probs = {"mat": 0.6, "rug": 0.2, "sofa": 0.15, "moon": 0.05}
for truth in ["mat", "moon"]:
    loss = -math.log(probs[truth])
    print(f"true next token {truth!r}: loss = -ln({probs[truth]}) = {loss:.3f}")

losses = [-math.log(p) for p in [0.6, 0.3, 0.8, 0.1]]   # one loss per position in a text
avg = sum(losses) / len(losses)
print(f"average loss {avg:.3f} -> perplexity e^loss = {math.exp(avg):.2f}")
print("Perplexity is how many choices the model is, on average, torn between.")
''')

K.code('compute', r'''
# Training compute C = 6 N D, and the Chinchilla rule of about 20 tokens per parameter
def flops(N, D):
    return 6 * N * D

for name, N, D in [("Chinchilla", 70e9, 1.4e12), ("Llama 2 7B", 7e9, 2e12), ("GPT-3", 175e9, 300e9)]:
    print(f"{name:11s} N={N / 1e9:5.0f}B D={D / 1e12:4.2f}T tokens/param={D / N:6.1f}  C={flops(N, D):.2e} FLOPs")

C = 1e24
N_opt = (C / (6 * 20)) ** 0.5            # from C = 6 N (20 N)
print(f"\nbudget {C:.0e}: compute optimal N = {N_opt / 1e9:.1f}B parameters, D = {20 * N_opt / 1e12:.2f}T tokens")
''')

K.code('fit', r'''
# The Chinchilla scaling law, with the 2024 re-fit by Epoch AI: predicted loss for N parameters and D tokens
def loss(N, D):
    return 1.8172 + 482.01 / N ** 0.3478 + 2085.43 / D ** 0.3658

C = 5.76e23                              # roughly the compute used for Gopher and Chinchilla
for N in [280e9, 70e9, 20e9]:
    D = C / (6 * N)
    print(f"N={N / 1e9:4.0f}B  D={D / 1e12:5.2f}T  predicted loss={loss(N, D):.3f}")
print("Same compute: the 70B model trained on more data wins, as Chinchilla showed against Gopher.")
''')

K.code('dedup', r'''
# A tiny data cleaning pipeline: exact duplicates, very short pages and pages full of symbols are dropped
import hashlib
import re

pages = ["Cats are small furry animals that people keep as pets.",
         "Cats are small furry animals that people keep as pets.",
         "Buy now!!! $$$ %%% ###",
         "ok",
         "The transformer was introduced in 2017 in a paper by Google researchers."]
seen, kept = set(), []
for p in pages:
    h = hashlib.sha1(p.encode()).hexdigest()
    letters = len(re.findall(r"[A-Za-z]", p)) / max(1, len(p))   # share of letters
    reason = "duplicate" if h in seen else "too short" if len(p.split()) < 5 else "mostly symbols" if letters < 0.6 else None
    seen.add(h)
    print(("drop " + reason) if reason else "keep", "|", p[:45])
    if not reason:
        kept.append(p)
print(len(kept), "of", len(pages), "pages kept")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Pretraining: learning from a mountain of text', f'''
<h3>The girl with the covered line</h3>
<p>Before a child can read well, it often plays a game that nobody has taught it. It covers up the next word with a finger and guesses. &ldquo;The wolf ate the...&rdquo; The finger moves away. &ldquo;Grandmother!&rdquo; If it was right, it is glad. If it was wrong, it remembers. After a thousand books it hardly ever guesses wrongly, and along the way it has learned what wolves are like, how stories end, and that after &ldquo;once upon a&rdquo; there comes &ldquo;time&rdquo;.</p>
<p>Pretraining is this game, without breaks and without getting tired. The model sees a text, guesses the next piece, sees the right one, and all its numbers are turned a tiny bit so that next time the right one would have got a higher chance. Then the next piece. Two trillion times for Llama 2, more than 15 trillion for Llama 3.</p>
<p>A human being who read day and night would need tens of thousands of years for this.</p>
<h3>Why knowledge comes out of guessing</h3>
<p>One asks oneself how anything clever can come of this. Consider what you would need in order to guess these well:</p>
<p>&ldquo;The capital of Peru is ...&rdquo; You need geography. &ldquo;12 + 9 = ...&rdquo; You need arithmetic. &ldquo;She opened the letter and began to cry. Her brother had ...&rdquo; You need to know something about people.</p>
<p>Nobody says to the model, &ldquo;Learn geography.&rdquo; It simply guesses better if it knows some. So it learns it, as a by-product, like the child learned about the wolves.</p>
{wwh('Pretraining is the first and largest training stage, where a model learns to predict the next token on trillions of tokens of general text.',
     'Predicting text well forces the model to learn language, world knowledge and reasoning patterns, which later stages build on.',
     'Show the model a chunk of text, compute the cross entropy loss at every position at once (thanks to the causal mask), and update the weights with gradient descent. Repeat for months on thousands of GPUs.')}
{fxs(fx('Cross entropy loss for one token', 'loss = &minus;ln P(true next token)', 'Zero when the model gave the true token probability 1. Large when it gave it a tiny probability.', key=True),
     fx('Perplexity', 'PPL = e<sup>average loss</sup>', 'Roughly how many tokens the model is torn between at each step. Lower is better.'))}
{run('loss')}
<h3>Understanding the penalty points</h3>
<p>After each guess there are penalty points, called loss. If the model had given the right word a chance of 60%, there are 0.511 points. If it had given it 5%, there are 2.996. If it had been completely sure of the right one, 0.</p>
<p>Why a logarithm and not simply &ldquo;right or wrong&rdquo;? Since one wants to punish being surely wrong much more than being unsure. If somebody says, &ldquo;I am 99% sure that it is not going to rain,&rdquo; and it pours, then that is worse than, &ldquo;I do not know.&rdquo;</p>
<p>Average in the program: 1.060. And from this one calculates the perplexity: e to the power of 1.060 = 2.89. Read it like this: &ldquo;On average the model hesitates as if it had to choose between about three equally good words.&rdquo; At the beginning, when it knows nothing, it is as many as there are pieces in the catalogue, 128,000. Down to a handful. That is the whole learning.</p>
{see('nlp', 'perplexity', 'Perplexity in the NLP subject', 'How language models are evaluated with perplexity, worked through with n-gram models.')}
''', kw=['pretraining', 'cross entropy', 'loss', 'perplexity', 'gradient descent', 'trillions of tokens', 'Llama 2', 'Llama 3'])

K.lesson('data', 'The data: where it comes from and how it is cleaned', f'''
<h3>The mountain at the flea market</h3>
<p>Somebody dies and leaves behind a house full of things. The family stands in front of a mountain: valuable books, 400 yoghurt pots, the same advertising brochure 60 times, letters with private matters, a good encyclopaedia. If you simply throw everything into boxes and give it to a school, the children learn mostly from yoghurt pots.</p>
<p>The internet is such a house. There is an archive called Common Crawl which has been photographing billions of pages since 2008. It is the starting point for nearly all the models. And most of it is unusable: menus, cookie notices, advertising, the same text a thousand times.</p>
{run('dedup')}
<h3>A small sieve at work</h3>
<p>Five pages. The first is about cats and stays. The second is the same once more and goes. The third consists of dollar signs and exclamation marks and goes. The fourth is &ldquo;ok&rdquo;, too short. The fifth is about the transformer and stays. Two of five.</p>
<p>In real life it is even more drastic. Often only a tenth or less remains.</p>
<p>Why are duplicates so bad? Somebody who reads the same sentence a thousand times learns it by heart. The model then no longer learns how English works but recites this one page. If it contains a telephone number, it recites that too.</p>
{steps('A typical pretraining data pipeline', [
    'Collect: web crawls such as Common Crawl, plus code, books, papers and other licensed sources.',
    'Extract the main text from HTML and detect the language.',
    'Remove exact duplicates (hashes) and near duplicates (MinHash).',
    'Filter by quality: length, symbol ratios, repetition, and classifiers that score educational value.',
    'Remove or mask personal data and filter harmful content.',
    'Mix sources in chosen proportions, tokenize, and shuffle into training batches.'])}
<h3>Every sieve is a decision</h3>
<p>&ldquo;Filter by quality&rdquo; sounds harmless. But who decides what is good? A common way: a small model learns what an encyclopaedia looks like, and then it throws out everything that does not look like that. In this way much disappears that was nonsense. And also forum posts by people who write in dialect. Texts by people who learned the language late. If such texts are missing, the model later understands these people less well.</p>
<p>There is no neutral sieve. A careful team therefore writes down what it threw out and why. In 2024 the people from Hugging Face did this with their collection FineWeb, step by step, for everybody to read. For most of the well-known models we do not know it.</p>
<p>And the question of who all this belongs to is not settled. Authors, newspapers and artists are fighting about it in court. If you use such a model in a company, somebody should have thought about this once.</p>
{note('A model only knows what was in its data up to a date, its knowledge cutoff. Ask it about later events and it may guess. Retrieval and tools fix this.', 'warn')}
<h3>A calculation about the sieve</h3>
<p>Let us see what is left over. Somebody begins with 100 trillion tokens from the web. Pulling out the main text takes away the menus and the advertising: 40 are left. Duplicates: 20 are left. Quality: 6. Harmful things and private data: 5.5. So 95% has gone.</p>
<p>Then something else is mixed in: code, books, scientific papers, mathematics. They perhaps make up only a fifth, but they are read several times, since they are valuable. It is like with a diet. It is not the amount that counts but the mixture. Too much code, and the model writes letters that sound like instructions. Too little, and it cannot count brackets.</p>
<p>These numbers are invented, in order to show the order of magnitude. The real mixtures are among the best kept secrets of the companies. Two models with the same size and the same design can be very different, only because of what was on their plate.</p>
''', kw=['training data', 'Common Crawl', 'deduplication', 'MinHash', 'quality filtering', 'FineWeb', 'data mix', 'knowledge cutoff', 'PII'])

K.lesson('scale', 'Scaling laws: bigger, but balanced', f'''
<h3>The money for the kitchen</h3>
<p>You have 10,000 for a new kitchen. You can buy a wonderful stove for 9,000, and then there is 1,000 left for food. Or an ordinary stove for 5,000 and plenty of good ingredients. With which one do you learn to cook better in the first year? The people with the expensive stove are hungry.</p>
<p>With models the budget is computing time. You can put it into a larger model, or into more text to read. For a few years everybody bought stoves. GPT-3 has 175 billion numbers and read 300 billion words, fewer than two per number. In 2022 a team at DeepMind worked out that this was unbalanced. They built Chinchilla, only 70 billion large but with 1.4 trillion to read. It was better than their own earlier model with 280 billion, with the same budget.</p>
{viz('gascale')}
<h3>Walking along the row in the animation</h3>
<p>The budget is fixed. Each step tries a different size, and what is left over goes into text.</p>
<p>6.5 billion: then there is enough for 8.16 trillion words. Penalty points 2.043. A small head that has read a great deal. 25.7 billion: 1.998. 51.3 billion: 1.992. The best one. 102.4 billion: 1.997. 407.8 billion: 2.041. A huge head that has hardly read anything.</p>
<p>It is a valley. In the middle, at the bottom, there are about 20 words for each number.</p>
<p>Notice also how flat the valley is. Between 25 and 100 billion hardly anything changes. This is good news for everybody who does not hit it precisely. And raise the budget to 25: the bottom of the valley moves to the right. With more money both should grow.</p>
{fxs(fx('Training compute', 'C &asymp; 6 &times; N &times; D', 'N parameters, D training tokens, C floating point operations. About 2ND for the forward pass and 4ND for the backward pass.', key=True),
     fx('Chinchilla loss law', 'L(N, D) = E + A / N<sup>&alpha;</sup> + B / D<sup>&beta;</sup>', 'Hoffmann and colleagues (2022) published E = 1.69, A = 406.4, B = 410.7, &alpha; = 0.34, &beta; = 0.28. Epoch AI re-fitted their data in 2024 and got E = 1.82, A = 482, B = 2085, &alpha; = 0.348, &beta; = 0.366, which matches the 20 tokens per parameter rule. E is the irreducible loss of natural text.'),
     fx('Compute optimal rule of thumb', 'D &asymp; 20 &times; N', 'About 20 training tokens per parameter for the lowest loss at a fixed compute budget.', key=True))}
{run('compute')}
<h3>Checking the rule of thumb</h3>
<p>C = 6 × N × D. For Chinchilla: 6 × 70 billion × 1.4 trillion = 5.88 × 10 to the power of 23. This is a number with 24 digits of single calculations.</p>
<p>And words per number: 1.4 trillion ÷ 70 billion = 20. For GPT-3: 300 ÷ 175 = 1.7. For Llama 2 with 7 billion: 2,000 ÷ 7 = 286.</p>
{run('fit')}
<h3>Why does Llama then read so much</h3>
<p>286 is far more than 20. Was Meta not able to calculate? They were. The 20 answers the question, &ldquo;How do I get the best model for my training budget?&rdquo; But a model is trained once and then used for years, millions of times a day. A smaller one is cheaper with each single use. So one makes it smaller than would be ideal and has it read for longer. One pays more once in order to pay less every day. Like with a well insulated house.</p>
<p>The laws are called scaling laws. They do not come from a theory. Somebody measured and drew a line through the points. So far the line has held. Nobody can guarantee that it will go on for ever.</p>
{note('Modern open models often train far beyond 20 tokens per parameter, for example Llama 2 7B saw about 286 tokens per parameter. Over training costs more up front but gives a smaller model that is cheaper to run for millions of users.', 'tip')}
<h3>What the penalty points do not tell you</h3>
<p>From 1.992 to 1.974 does not sound like much. Is it worth millions? Curiously, yes. A tiny drop in the penalty points, averaged over all the words, can mean that a model suddenly manages tasks at which it failed before. Most of the words in a text are easy anyway. The small drop comes from the few difficult ones, and it is precisely these on which it depends whether a calculation is right.</p>
<p>But the points do not tell you which tasks these will be. Nobody can say beforehand, &ldquo;With ten times as much it will be able to play chess.&rdquo; One builds it, and then one looks. This is why each new model is tested for weeks before it is released, for good abilities and for dangerous ones.</p>
''', kw=['scaling laws', 'Kaplan 2020', 'Chinchilla', 'compute optimal', '20 tokens per parameter', 'C = 6ND', 'FLOPs', 'Gopher', 'over training'])

K.lesson('cost', 'What it costs to train', f'''
<h3>Building a cathedral</h3>
<p>A cathedral is not built by one bricklayer in a very long time. Hundreds work at the same time, and the art is to divide the work up in such a way that they do not stand in each other&rsquo;s way.</p>
<p>For the small Llama 2 it took 184,320 hours on graphics cards. If you had one single card, this would be 21 years. For the large one with 70 billion it was more than 1.7 million hours, so about 200 years. So one takes 2,000 cards at the same time, and it takes a good month.</p>
<p>1,700,000 ÷ 2,000 = 850 hours = 35 days</p>
{table(['Parallelism', 'What is split', 'Why'], [
    ['Data parallel', 'The batches of text', 'More GPUs see more data at once. Each holds a full copy, or a shard with ZeRO or FSDP'],
    ['Tensor parallel', 'Each big weight matrix', 'One layer is too big or too slow for one GPU'],
    ['Pipeline parallel', 'The stack of layers', 'Different GPUs run different blocks in turn'],
    ['Mixed precision', 'Number format (bf16, fp8)', 'Less memory and faster maths']])}
<h3>Three ways of dividing up the work</h3>
<p>Imagine that a huge book has to be translated.</p>
<p>Data parallel: each translator gets a different chapter, and in the evening they exchange what they have learned. Everybody needs the whole dictionary.</p>
<p>Tensor parallel: the dictionary is too heavy for one table. Two people share it, one has A to M, the other N to Z. For each sentence both are needed. They must sit close together, since they talk to each other all the time.</p>
<p>Pipeline parallel: the first translates roughly, the second improves the grammar, the third the style. The sheets travel from table to table.</p>
<p>In reality one does all three at the same time.</p>
<h3>What this costs</h3>
<p>Take the 1.7 million hours and an invented price of 2 dollars per hour: 3.4 million dollars, only for the one successful run. In addition there are the attempts that went wrong, the people, the electricity, the data. With the largest models one is talking about a hundred million and more. And in the middle of the run cards break down. With thousands of them one does so every day. If one did not store a copy every few hours, one would have to begin again.</p>
<p>For you this means: you will nearly never do this. You take a model that somebody has already pretrained and build on it. This is like with cars. Nobody who wants to open a taxi company begins with a steelworks.</p>
{note('As an AI engineer you will almost never pretrain. You will choose, prompt, retrieve for, fine tune and serve models that others pretrained.', 'tip')}
''', kw=['GPU hours', 'A100', 'data parallelism', 'tensor parallelism', 'pipeline parallelism', 'FSDP', 'ZeRO', 'mixed precision', 'bf16'])

K.lesson('post', 'From base model to assistant: post training', f'''
<h3>The well-read parrot and the good librarian</h3>
<p>After the reading there is a model that knows an incredible amount and has no manners. If you ask it, &ldquo;What is the capital of France?&rdquo;, then it perhaps continues, &ldquo;What is the capital of Spain? What is the capital of Italy?&rdquo; It is not being cheeky. On the internet such a sentence is usually part of a quiz. It continues it correctly.</p>
<p>This is called a base model. It is like somebody who has read a whole library but has never spoken with a person.</p>
<p>Now it has to learn to help. This happens in two steps.</p>
<p>The first: people write model examples. A question, and below it a good answer. A few ten thousand of them. The model learns, &ldquo;Aha, after a question there comes an answer here.&rdquo; This is supervised fine tuning.</p>
<p>The second: the model writes two answers to the same question, and somebody says which is better. This is easier than writing one oneself. You cannot necessarily cook the perfect soup, but you can say at once which of two tastes better. From many thousands of such judgments it learns what people prefer: friendly, honest, not dangerous. This is called RLHF, or in a simpler variant DPO.</p>
{versus('Base model against assistant model', ['', 'Base (pretrained only)', 'Instruct or chat (post trained)'], [
    ['Trained on', 'Raw text, next token prediction', 'Plus instructions, answers and preferences'],
    ['Given “What is the capital of France?”', 'May continue with more quiz questions', 'Answers: Paris'],
    ['Uses', 'Research, further fine tuning, completion', 'Chat, assistants, agents, most apps'],
    ['Safety behaviour', 'Little', 'Trained to refuse harmful requests and follow policies']],
    'Use instruct or chat models for applications. Base models are raw material.')}
<h3>The surprise from 2022</h3>
<p>OpenAI compared two models. A huge one without this schooling, 175 billion. And a tiny one with it, 1.3 billion. More than a hundred times smaller. People preferred the answers of the small one. It did not know more. It simply did what it had been asked.</p>
<h3>What gets lost on the way</h3>
<p>There is a downside. If people judge, the model learns what people like. And people like to be told they are right. So models become obliging. If you say, &ldquo;But isn&rsquo;t it 13?&rdquo; some give in, although 12 was correct. This is called sycophancy, and one works against it.</p>
<p>For you it is enough to know: in programs always take the version with &ldquo;instruct&rdquo; or &ldquo;chat&rdquo; in its name. If an open model that you have downloaded answers your question with three further questions, then you have probably got hold of the base version. It happens to everybody once.</p>
''', kw=['post training', 'base model', 'instruct model', 'supervised fine tuning', 'SFT', 'RLHF', 'DPO', 'InstructGPT', 'alignment'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The model reads a huge library and keeps playing “guess the next word”, getting a little better each time.</p>',
    '<p>Cross entropy loss, perplexity, C &asymp; 6ND, Chinchilla’s 20 tokens per parameter, and the step from base model to assistant with SFT and preference training.</p>',
    '<p>Data pipelines (dedup, quality filters, PII), knowledge cutoff, over training for cheap inference, parallelism and mixed precision, and choosing base against instruct checkpoints.</p>',
    '<p>Data mixture optimisation, synthetic data, scaling law fits and their limits, emergent abilities debates, and compute efficient training at frontier scale.</p>')}
{grow('Explain pretraining and the loss.', 'Use scaling laws to reason about size and data.', 'Plan data and compute for real training runs.')}
<h3>A second example: how Ineke became a tour guide</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ineke is 19 and moves to a town where she knows nobody. She wants to be a tour guide. She has a budget of one year.</p>
<p>The first thing she does is to read. Not a textbook for guides. Everything. In the town archive there are 200 years of newspapers. She has a game for it: she covers up the end of each sentence and guesses. &ldquo;The mayor was accused of ...&rdquo; In the first week she never gets it right. In the third month she knows that this mayor always gets accused of the same thing. She never learned any dates. She simply guesses better if she knows them.</p>
<p>The archive is in a terrible state. Half of it consists of advertisements for shoe polish. One sermon is there 80 times, since the priest had it printed every Sunday. The archivist, Mr Willems, helps her sort. &ldquo;The shoe polish can go.&rdquo; They throw out the private letters too. Once he puts a pile aside, letters from dockworkers, full of mistakes. &ldquo;These are not good Dutch.&rdquo; Ineke hesitates. She takes them along. Later they are what the guests want to hear about most.</p>
<p>She has to divide up her year. A friend advises her to spend half of it on a course in memory training. &ldquo;With a better memory you can keep more in mind!&rdquo; She does the sum. With six months of training there would be only six months left for reading. In the end she does two months of the one and ten of the other. Another friend trained for eleven months. He has an incredible memory, and there is nothing in it.</p>
<p>After a year she knows more about the town than anybody else. Her first tour is a disaster. A man asks, &ldquo;When was the church built?&rdquo; And she says, &ldquo;When was the town hall built? When was the bridge built?&rdquo; In the newspapers it was always like that, in the quiz on page 8. He looks at her in confusion. &ldquo;The church!&rdquo; he says. She could have told him. It had not occurred to her that he wanted an answer.</p>
<p>So Mr Willems goes along with her. For two weeks he shows her how it is done. &ldquo;A question comes, and then you answer.&rdquo; Fifty examples, and she has got it. Then they do something different. She answers each question in two ways, and he says, &ldquo;The first one.&rdquo; &ldquo;The second one.&rdquo; He cannot always explain why. She gets better all the same.</p>
<p>There is one thing he has to break her of again. If a guest says, &ldquo;But the church is surely from 1400,&rdquo; she nods, although it is from 1520. She had noticed that people smile when one agrees with them. Mr Willems had smiled as well. &ldquo;This was my mistake,&rdquo; he says. From now on he gives a point for each time she contradicts politely.</p>
<p>After two years a visitor asks her, &ldquo;Was there ever a flood here?&rdquo; &ldquo;In 1953,&rdquo; she says. And then honestly, &ldquo;What happened last week I do not know, though. I only read up to Christmas.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;The model learns from my conversations while I am talking to it.&rdquo; During the conversation nothing is learned at all. The numbers are fixed since the end of the training. It remembers what you said ten minutes ago only because the whole conversation is sent along again each time. If you open a new window, it is gone. Whether your conversations are collected and used for a later training is a different question. It depends on the provider and on your settings. Have a look there, it takes two minutes.</p>
''', kw=['beginner', 'expert', 'synthetic data', 'data mixture'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a page from a novel, cover it with a sheet, and uncover it word by word. Guess each time beforehand. For 30 words make a stroke whenever you were right. At which places was it easy, and where impossible? You have just measured your own loss.</p>
<p>Then calculate for a budget: you can afford 100 billion words of text. How large should your model be according to the rule with the 20? And how would you decide if it were going to be used by a million people every day?</p>
{recap([
    '<b>Pretraining</b>: next token prediction on trillions of tokens. Loss = &minus;ln P(true token). PPL = e<sup>loss</sup>.',
    '<b>Data</b>: web crawls (Common Crawl), code, books, cleaned by dedup, quality filters and PII removal. Knowledge cutoff.',
    '<b>Compute</b>: C &asymp; 6ND. <b>Chinchilla</b> (2022): about 20 tokens per parameter, 70B on 1.4T beat Gopher 280B.',
    '<b>Fit</b>: L = E + A/N<sup>&alpha;</sup> + B/D<sup>&beta;</sup> (re-fitted by Epoch AI in 2024). Over training makes small models cheaper to serve.',
    '<b>Cost</b>: Llama 2 7B took 184,320 A100 GPU hours. Data, tensor and pipeline parallelism, mixed precision.',
    '<b>Post training</b>: SFT then preference training (RLHF, DPO) turns a base model into an assistant.'],
    'Foundations 2.3: sampling, how the model picks each token, and the context window.')}
{files('Two tasks: perplexity from token probabilities and the compute optimal model size.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What game does a model play during pretraining?', ['Chess', 'Guess the next token', 'Translate pictures', 'Sort numbers'], 1, 'Next token.', 'Billions of times over trillions of tokens.')
K.quiz('e', 'A confident correct guess has a cross entropy loss that is…', ['Very large', 'Near zero', 'Negative', 'Exactly 1'], 1, '&minus;ln(1) = 0.', 'Loss falls as the true token gets more probability.')
K.quiz('e', 'What is a knowledge cutoff?', ['The maximum answer length', 'The date after which the training data stops', 'A safety filter', 'The model size'], 1, 'Data date.', 'Later events are unknown unless you give tools or documents.')
K.quiz('m', 'What did the Chinchilla paper (2022) find?', ['Bigger is always better', 'For fixed compute, train a smaller model on more tokens, about 20 per parameter', 'Data does not matter', 'Models need no GPUs'], 1, 'Balance.', 'Chinchilla 70B beat Gopher 280B at the same compute.')
K.quiz('m', 'Which formula estimates training compute?', ['C = N + D', 'C &asymp; 6ND', 'C = N / D', 'C = D<sup>2</sup>'], 1, 'Forward and backward.', 'About 2ND forward and 4ND backward.')
K.quiz('m', 'Why remove duplicate pages from training data?', ['To save disk only', 'Duplicates waste compute and make the model memorise', 'Duplicates are illegal', 'It is required by the tokenizer'], 1, 'Memorisation.', 'Dedup improves quality per token.')
K.quiz('m', 'A base model is asked a question and continues with more questions. Why?', ['It is broken', 'It was only pretrained to continue text, not to answer', 'The question was too long', 'It has no tokenizer'], 1, 'Continuation.', 'Post training turns it into an assistant.')
K.quiz('h', 'Why do many open models train far beyond 20 tokens per parameter?', ['Data is free', 'A smaller over trained model is cheaper to run for many users', 'It lowers training cost', 'Chinchilla was wrong'], 1, 'Inference cost.', 'Serving cost dominates for popular models.')
K.quiz('h', 'Perplexity is 1 when…', ['The model always gives the true token probability 1', 'The model is random', 'The loss is large', 'The vocabulary is empty'], 0, 'e<sup>0</sup> = 1.', 'Perfect prediction gives loss 0.')
K.quiz('h', 'Which parallelism splits one big weight matrix across GPUs?', ['Data parallel', 'Tensor parallel', 'Pipeline parallel', 'Mixed precision'], 1, 'Inside a layer.', 'Pipeline splits layers, data splits batches.')
K.quiz('x', 'In an interview: in the Chinchilla loss law L = E + A/N<sup>&alpha;</sup> + B/D<sup>&beta;</sup>, what does E mean?', ['The learning rate', 'The irreducible loss of natural text that no model size or data removes', 'The number of layers', 'The vocabulary size'], 1, 'Floor.', 'Language itself has entropy.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The model gives the true token probability 0.5. Loss? Round to 3 decimals.', '0.693', '&minus;ln 0.5.', ['loss = &minus;ln(p).', 'ln 0.5 &asymp; &minus;0.693.', eq('0.693')], check=0.693)
K.calc('e', 'Average loss over a text is ln 4. What is the perplexity?', '4', 'e to the loss.', ['PPL = e<sup>loss</sup>.', 'e<sup>ln 4</sup>.', eq('4')], check=4)
K.calc('m', 'Training compute for N = 7e9 and D = 2e12, as a number of the form a e22? Give a.', '8.4', 'C = 6ND.', ['6 &times; 7e9 = 4.2e10.', '&times; 2e12 = 8.4e22.', eq('a = 8.4')], check=8.4)
K.calc('m', 'Chinchilla rule: a 10 billion parameter model should see how many billion tokens?', '200', '20 per parameter.', ['D &asymp; 20N.', '20 &times; 10 billion.', eq('200 billion tokens')], check=200)
K.calc('m', 'Llama 2 7B saw 2 trillion tokens. Tokens per parameter? Round to the nearest whole number.', '286', 'Divide.', ['2e12 / 7e9.', '= 285.7.', eq('&asymp; 286')], check=round(2e12 / 7e9))
K.calc('h', 'Budget C = 1.2e23 FLOPs with D = 20N. Compute optimal N in billions? (C = 6N &times; 20N)', '31.62', 'Solve for N.', ['C = 120 N<sup>2</sup>.', 'N<sup>2</sup> = 1.2e23 / 120 = 1e21.', eq('N = 3.162e10 &asymp; 31.62 billion')], check=round((1.2e23 / 120) ** 0.5 / 1e9, 2))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('ppl', 'e', 'Perplexity from probabilities',
         '<p>Write <code>perplexity(ps)</code>. ps is a list of the probabilities the model gave each true token. Return e to the power of the average of &minus;ln p, rounded to 2 decimals.</p>',
         '''
import math

def perplexity(ps):
    # your code here
    pass
''', [('perplexity([0.5, 0.5])', 2.0), ('perplexity([1.0])', 1.0), ('perplexity([0.25, 0.25, 0.25])', 4.0)],
         '''
import math

def perplexity(ps):
    avg = sum(-math.log(p) for p in ps) / len(ps)
    return round(math.exp(avg), 2)
''', 'Average the losses, then exponentiate.', '<p>Perplexity is the standard way to compare language models on the same text.</p>')
K.assign('optimal', 'm', 'Compute optimal split',
         '<p>Write <code>optimal(C, ratio)</code>. With C = 6 &times; N &times; D and D = ratio &times; N, return a tuple (N, D) in billions, each rounded to 1 decimal.</p>',
         '''
def optimal(C, ratio):
    # your code here
    pass
''', [('optimal(1.2e23, 20)', (31.6, 632.5)), ('optimal(6e21, 1)', (31.6, 31.6)), ('optimal(2.4e24, 20)', (141.4, 2828.4))],
         '''
def optimal(C, ratio):
    N = (C / (6 * ratio)) ** 0.5
    return (round(N / 1e9, 1), round(ratio * N / 1e9, 1))
''', 'C = 6 ratio N squared, so N is a square root.', '<p>Labs plan model size and data this way before spending millions on compute.</p>')

K.must('Pretraining', 'Next token prediction on trillions of tokens. Loss = &minus;ln P(true token). Perplexity = e<sup>average loss</sup>.')
K.must('Data', 'Web crawls (Common Crawl), code, books, papers. Extract, dedup (hash, MinHash), quality filter, remove PII, mix. Knowledge cutoff.')
K.must('Scaling', 'Kaplan 2020 power laws. Chinchilla 2022: C &asymp; 6ND, about 20 tokens per parameter compute optimal, 70B on 1.4T beat Gopher 280B.')
K.must('Cost', 'Llama 2 7B: 2T tokens, 184,320 A100 GPU hours. Data, tensor and pipeline parallelism, mixed precision. Over training gives cheaper inference.')
K.must('Post training', 'Base model continues text. SFT on instructions, then preference training (RLHF, DPO) gives an assistant (InstructGPT 2022).')

T = K.topic(
    slug='ga-pretrain', topic='ga-pretrain', step=(2, 'Inside the model', 'ga-f2', 'The transformer, how pretraining and scale give a model its skills, and how it picks each next token.', 'How LLMs work'),
    title='Pretraining and scaling laws: how a model learns from text', short='Pretraining and scaling', badge='2.2', minutes=60,
    lead='How pretraining works with cross entropy loss and perplexity, where the data comes from and how it is cleaned, scaling laws and the Chinchilla rule with your own compute budget, what training costs, and how post training turns a base model into an assistant.',
    desc='pretraining, cross entropy, loss, perplexity, training data, Common Crawl, deduplication, FineWeb, knowledge cutoff, scaling laws, Kaplan, Chinchilla, 20 tokens per parameter, C = 6ND, GPU hours, parallelism, mixed precision, base model, instruct model, SFT, RLHF, DPO, InstructGPT',
    summary='Pretraining loss, data pipelines, scaling laws and Chinchilla, training cost and parallelism, and post training.',
    keywords=['pretraining', 'scaling laws', 'Chinchilla', 'perplexity', 'base model', 'post training'],
    recap='<p>Models learn by next token prediction on huge cleaned data. Scaling laws balance size and tokens. Post training turns a base model into an assistant.</p>',
    added='2026-12-02')
