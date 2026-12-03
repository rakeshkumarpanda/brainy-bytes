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
{talk('A new model starts with random numbers and knows nothing. In pretraining it reads an enormous amount of text, web pages, books, code and papers, and plays one game billions of times: guess the next token, see the true token, adjust the weights a tiny bit to make the true token more likely. The score of each guess is the cross entropy loss, the negative log of the chance the model gave the true token. A confident right guess has a loss near zero. A confident wrong guess has a big loss. To predict the next word well across all of that text, the model has to pick up grammar, facts, reasoning patterns and how code works, simply because they help with the guessing. Llama 2 was pretrained on 2 trillion tokens, and Meta said Llama 3 used over 15 trillion.')}
{wwh('Pretraining is the first and largest training stage, where a model learns to predict the next token on trillions of tokens of general text.',
     'Predicting text well forces the model to learn language, world knowledge and reasoning patterns, which later stages build on.',
     'Show the model a chunk of text, compute the cross entropy loss at every position at once (thanks to the causal mask), and update the weights with gradient descent. Repeat for months on thousands of GPUs.')}
{fxs(fx('Cross entropy loss for one token', 'loss = &minus;ln P(true next token)', 'Zero when the model gave the true token probability 1. Large when it gave it a tiny probability.', key=True),
     fx('Perplexity', 'PPL = e<sup>average loss</sup>', 'Roughly how many tokens the model is torn between at each step. Lower is better.'))}
{run('loss')}
{see('nlp', 'perplexity', 'Perplexity in the NLP subject', 'How language models are evaluated with perplexity, worked through with n-gram models.')}
''', kw=['pretraining', 'cross entropy', 'loss', 'perplexity', 'gradient descent', 'trillions of tokens', 'Llama 2', 'Llama 3'])

K.lesson('data', 'The data: where it comes from and how it is cleaned', f'''
{talk('Most pretraining text starts from huge web crawls, especially Common Crawl, a free archive of billions of web pages collected since 2008. Raw web text is messy: spam, duplicates, menus, broken pages and harmful content. So teams build long cleaning pipelines: pull the main text out of the HTML, keep pages in the right languages, remove exact and near duplicates, drop pages that look like spam or are mostly symbols, filter for quality, and remove personal information where they can. Hugging Face’s FineWeb data set from 2024 documents such a pipeline in detail. Data quality matters as much as quantity: training on cleaner, more educational text gives better models for the same compute. Code, books, scientific papers and maths are mixed in because they teach structure and reasoning.')}
{run('dedup')}
{steps('A typical pretraining data pipeline', [
    'Collect: web crawls such as Common Crawl, plus code, books, papers and other licensed sources.',
    'Extract the main text from HTML and detect the language.',
    'Remove exact duplicates (hashes) and near duplicates (MinHash).',
    'Filter by quality: length, symbol ratios, repetition, and classifiers that score educational value.',
    'Remove or mask personal data and filter harmful content.',
    'Mix sources in chosen proportions, tokenize, and shuffle into training batches.'])}
{note('A model only knows what was in its data up to a date, its knowledge cutoff. Ask it about later events and it may guess. Retrieval and tools fix this.', 'warn')}
''', kw=['training data', 'Common Crawl', 'deduplication', 'MinHash', 'quality filtering', 'FineWeb', 'data mix', 'knowledge cutoff', 'PII'])

K.lesson('scale', 'Scaling laws: bigger, but balanced', f'''
{talk('In 2020 Kaplan and colleagues at OpenAI found that loss falls smoothly and predictably as you add parameters, data and compute, following power laws. That made training a giant model less of a gamble. Then in 2022 the Chinchilla paper from DeepMind showed that many big models were too large for the amount of data they saw. For a fixed compute budget, the best results came from training a smaller model on more tokens, about 20 tokens for every parameter. Their 70 billion parameter Chinchilla, trained on 1.4 trillion tokens, beat their own 280 billion parameter Gopher that used the same compute. In the animation, choose a budget and watch the predicted loss dip and rise again as you trade model size for data.')}
{viz('gascale')}
{fxs(fx('Training compute', 'C &asymp; 6 &times; N &times; D', 'N parameters, D training tokens, C floating point operations. About 2ND for the forward pass and 4ND for the backward pass.', key=True),
     fx('Chinchilla loss law', 'L(N, D) = E + A / N<sup>&alpha;</sup> + B / D<sup>&beta;</sup>', 'Hoffmann and colleagues (2022) published E = 1.69, A = 406.4, B = 410.7, &alpha; = 0.34, &beta; = 0.28. Epoch AI re-fitted their data in 2024 and got E = 1.82, A = 482, B = 2085, &alpha; = 0.348, &beta; = 0.366, which matches the 20 tokens per parameter rule. E is the irreducible loss of natural text.'),
     fx('Compute optimal rule of thumb', 'D &asymp; 20 &times; N', 'About 20 training tokens per parameter for the lowest loss at a fixed compute budget.', key=True))}
{run('compute')}
{run('fit')}
{note('Modern open models often train far beyond 20 tokens per parameter, for example Llama 2 7B saw about 286 tokens per parameter. Over training costs more up front but gives a smaller model that is cheaper to run for millions of users.', 'tip')}
''', kw=['scaling laws', 'Kaplan 2020', 'Chinchilla', 'compute optimal', '20 tokens per parameter', 'C = 6ND', 'FLOPs', 'Gopher', 'over training'])

K.lesson('cost', 'What it costs to train', f'''
{talk('Pretraining a frontier model takes thousands of GPUs running for weeks or months. The Llama 2 paper reported 184,320 GPU hours on NVIDIA A100 chips for the 7 billion parameter model and over 1.7 million GPU hours for the 70 billion model. Training is split across many GPUs with data parallelism, where each GPU sees different batches, tensor parallelism, where a single matrix is split across GPUs, and pipeline parallelism, where different layers sit on different GPUs. Mixed precision, storing numbers in 16 bit or 8 bit formats, roughly halves memory and speeds things up. This is why almost all builders start from an existing pretrained model rather than training their own.')}
{table(['Parallelism', 'What is split', 'Why'], [
    ['Data parallel', 'The batches of text', 'More GPUs see more data at once. Each holds a full copy, or a shard with ZeRO or FSDP'],
    ['Tensor parallel', 'Each big weight matrix', 'One layer is too big or too slow for one GPU'],
    ['Pipeline parallel', 'The stack of layers', 'Different GPUs run different blocks in turn'],
    ['Mixed precision', 'Number format (bf16, fp8)', 'Less memory and faster maths']])}
{note('As an AI engineer you will almost never pretrain. You will choose, prompt, retrieve for, fine tune and serve models that others pretrained.', 'tip')}
''', kw=['GPU hours', 'A100', 'data parallelism', 'tensor parallelism', 'pipeline parallelism', 'FSDP', 'ZeRO', 'mixed precision', 'bf16'])

K.lesson('post', 'From base model to assistant: post training', f'''
{talk('A pretrained base model is a brilliant text continuer, not an assistant. Ask it a question and it may continue with more questions, because that is what text on the web often does. Post training turns it into a helpful assistant. First, supervised fine tuning, SFT, trains it on many examples of instructions and good answers. Then preference training, such as reinforcement learning from human feedback, RLHF, or direct preference optimisation, DPO, teaches it which of two answers people prefer, nudging it to be more helpful, honest and harmless. OpenAI’s InstructGPT paper in 2022 showed that a much smaller model after this training was preferred by people over a far larger base model. The Fine tuning section covers these methods in depth.')}
{versus('Base model against assistant model', ['', 'Base (pretrained only)', 'Instruct or chat (post trained)'], [
    ['Trained on', 'Raw text, next token prediction', 'Plus instructions, answers and preferences'],
    ['Given “What is the capital of France?”', 'May continue with more quiz questions', 'Answers: Paris'],
    ['Uses', 'Research, further fine tuning, completion', 'Chat, assistants, agents, most apps'],
    ['Safety behaviour', 'Little', 'Trained to refuse harmful requests and follow policies']],
    'Use instruct or chat models for applications. Base models are raw material.')}
''', kw=['post training', 'base model', 'instruct model', 'supervised fine tuning', 'SFT', 'RLHF', 'DPO', 'InstructGPT', 'alignment'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that models learn by reading huge amounts of text and guessing the next word. A student can compute loss and perplexity and use C equals 6 N D. A professional understands data quality, knowledge cutoffs and why picking a base or instruct model matters. An expert designs data mixtures, runs scaling experiments and plans distributed training runs.')}
{ladder(
    '<p>The model reads a huge library and keeps playing “guess the next word”, getting a little better each time.</p>',
    '<p>Cross entropy loss, perplexity, C &asymp; 6ND, Chinchilla’s 20 tokens per parameter, and the step from base model to assistant with SFT and preference training.</p>',
    '<p>Data pipelines (dedup, quality filters, PII), knowledge cutoff, over training for cheap inference, parallelism and mixed precision, and choosing base against instruct checkpoints.</p>',
    '<p>Data mixture optimisation, synthetic data, scaling law fits and their limits, emergent abilities debates, and compute efficient training at frontier scale.</p>')}
{grow('Explain pretraining and the loss.', 'Use scaling laws to reason about size and data.', 'Plan data and compute for real training runs.')}
''', kw=['beginner', 'expert', 'synthetic data', 'data mixture'])

K.lesson('recap', 'Chapter summary', f'''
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
