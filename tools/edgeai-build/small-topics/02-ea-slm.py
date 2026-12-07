# Small models 1.2: small language models. Checked against Hoffmann et al., "Training Compute-Optimal Large Language
# Models" (Chinchilla, 2022, about 20 tokens per parameter), Gunasekar et al., "Textbooks Are All You Need" (phi-1,
# 2023), the Phi-3 technical report (April 2024: phi-3-mini 3.8B, 3.3T tokens, about 12 tokens per second at 4 bits on
# an iPhone 14), Meta's Llama 3.2 post (25 September 2024: 1B and 3B, pruned and distilled from Llama 3.1 8B and 70B,
# up to 9T tokens, 128K context), Hugging Face's SmolLM2 release (November 2024: 135M, 360M, 1.7B, the largest trained on
# 11T tokens), Google's Gemma 3 (March 2025: 1B, 4B, 12B, 27B, vocabulary of 262K), Gemma 3n (June 2025: E2B and E4B
# with per layer embeddings and MatFormer) and Gemma 4 (2 April 2026: E2B and E4B for phones with 128K context, 26B MoE
# and 31B dense, Apache 2.0), Qwen3 (April 2025, from 0.6B), Microsoft's Phi-4-mini (February 2025, 3.8B), and Apple's
# 2025 foundation model report (about 3B on device, 2 bit quantisation aware training).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-slm')
K = Kit()

K.code('params', r'''
# Where do the parameters of a small transformer go? Embeddings versus the layers
def count(vocab, d, layers, ffn_mult=4, kv_share=1.0, tied=True):
    emb = vocab * d * (1 if tied else 2)                  # the input table (and the output table if not shared)
    attn = d * d * 2 + 2 * d * d * kv_share                # query and output, plus key and value (smaller with GQA)
    ffn = 3 * d * (ffn_mult * d)                           # a gated feed forward block has three matrices
    body = layers * (attn + ffn)
    return emb, body

for name, cfg in {"tiny (135M style)": (49152, 576, 30, 2.67, 1/3),
                  "1B style": (128256, 2048, 16, 4, 0.25),
                  "4B style": (262144, 2560, 34, 4, 0.5)}.items():
    emb, body = count(cfg[0], cfg[1], cfg[2], cfg[3], cfg[4])
    total = emb + body
    print(f"{name:18s} total {total/1e9:5.2f} B   embeddings {emb/total:5.1%}   layers {body/total:5.1%}")
''')

K.code('tokens', r'''
# Chinchilla says about 20 training tokens per parameter is compute optimal. Small models go far beyond it.
models = {"Chinchilla 70B (2022)": (70e9, 1.4e12), "Llama 3.2 1B (2024)": (1.24e9, 9e12),
          "SmolLM2 1.7B (2024)": (1.7e9, 11e12), "phi-3-mini 3.8B (2024)": (3.8e9, 3.3e12)}
for name, (params, tokens) in models.items():
    ratio = tokens / params
    print(f"{name:24s} {ratio:8.0f} tokens per parameter  ({ratio / 20:6.1f} x Chinchilla)")
print("Training longer costs more once, but every later inference is cheaper. For phones that trade is worth it.")
''')

K.code('pick', r'''
# Pick the biggest small language model that fits a memory budget at 4 bits, with room for the KV cache
catalog = [("SmolLM2 360M", 0.36), ("Qwen3 0.6B", 0.6), ("Gemma 3 1B", 1.0), ("Llama 3.2 1B", 1.24),
           ("Qwen3 1.7B", 1.7), ("Llama 3.2 3B", 3.2), ("Phi-4-mini 3.8B", 3.8)]

def pick(budget_mb, bits=4, extra_mb=400):
    best = None
    for name, b in catalog:
        need = b * 1e9 * bits / 8 / 1e6 + extra_mb
        if need <= budget_mb:
            best = (name, round(need))
    return best

for budget in (800, 1500, 2500, 4000):
    print(f"budget {budget} MB ->", pick(budget))
''')

K.lesson('what', 'What a small language model is', f'''
{talk('Big chatbots in the cloud use models with hundreds of billions of parameters. A small language model, often called an SLM, has from about a hundred million to a few billion parameters, small enough to run on a phone or laptop. For years people thought small meant useless. Then three things changed. Researchers trained small models on far more and far better text. They distilled knowledge from big models into small ones. And they used smarter designs that save memory. In 2024 Microsoft reported that its 3.8 billion parameter phi-3-mini, quantised to 4 bits, ran at about 12 tokens per second on an iPhone 14, fully offline. Today every phone maker ships one.')}
{wwh('A small language model is a transformer language model with roughly 0.1 to 8 billion parameters, built to run on a device.',
     'It gives private, offline, instant text features such as summaries, smart replies, rewriting and simple assistants, with no cloud bill.',
     'Train long on high quality data, distil from bigger teachers, share weights, use grouped query attention, then quantise to 4 bits.')}
{table(['Model (release)', 'Sizes', 'Notes'], [
    ['Llama 3.2 (Sep 2024)', '1B, 3B', 'Pruned and distilled from Llama 3.1 8B and 70B, 128K context'],
    ['SmolLM2 (Nov 2024)', '135M, 360M, 1.7B', 'Fully open data and recipe, 1.7B trained on 11T tokens'],
    ['Gemma 3 (Mar 2025)', '1B (and larger)', 'Vocabulary of 262K tokens'],
    ['Phi-4-mini (Feb 2025)', '3.8B', 'Strong at maths and reasoning for its size'],
    ['Qwen3 (Apr 2025)', '0.6B, 1.7B, 4B (and larger)', 'Thinking and non thinking modes'],
    ['Gemma 3n (Jun 2025)', 'E2B, E4B', 'Per layer embeddings so only part sits in fast memory'],
    ['Gemma 4 (Apr 2026)', 'E2B, E4B for phones', '128K context, audio input, Apache 2.0 licence'],
    ['Apple on device model (2025)', 'about 3B', 'Trained to work at 2 bits per weight']])}
''', kw=['small language model', 'SLM', 'Llama 3.2', 'SmolLM2', 'Gemma', 'Phi', 'Qwen3', 'on-device LLM'])

K.lesson('data', 'Training longer on better data', f'''
{talk('In 2022 DeepMind’s Chinchilla paper said that for a fixed training budget, a model should see about 20 tokens of text per parameter. That is the cheapest way to reach a given quality during training. But for edge AI, training happens once and inference happens billions of times on phones. So it pays to train a small model far beyond 20 tokens per parameter. Meta trained the 1 billion parameter Llama 3.2 on up to 9 trillion tokens, about seven thousand per parameter. Quality of data matters too. Microsoft’s phi-1 paper in 2023, called Textbooks Are All You Need, showed a small model trained on clean, textbook like data can beat much bigger models on coding.')}
{fx('Tokens per parameter', 'ratio = ' + frac('training tokens', 'parameters'), 'Chinchilla optimal is about 20. Small models often use thousands.', key=True)}
{run('tokens')}
{note('Over training a small model is a trade: spend more compute once, get a model that is cheaper for every user, every day.', 'tip')}
''', kw=['Chinchilla', 'tokens per parameter', 'over training', 'data quality', 'phi-1', 'textbooks'])

K.lesson('design', 'Design tricks that save memory', f'''
{talk('Small language models use several design tricks. Grouped query attention, GQA, lets many query heads share a few key and value heads, which shrinks the KV cache. Tied embeddings use the same table for reading tokens in and writing them out. That matters because in a small model the embedding table can be a fifth or more of all the parameters. Gemma 3n added per layer embeddings, parts of the model that can stay in slower storage and be streamed in, so a model with about 5 billion raw parameters uses the fast memory of a 2 billion one, which Google calls E2B, effective 2 billion. And some models are built to be sliced: one trained model contains smaller working sub models inside it.')}
{viz('easlm')}
{run('params')}
{table(['Trick', 'What it saves', 'Used in'], [
    ['Grouped query attention (GQA)', 'KV cache memory, by sharing key and value heads', 'Llama 3.2, Gemma, Qwen3, SmolLM2'],
    ['Tied input and output embeddings', 'One vocab sized matrix instead of two', 'Most small models'],
    ['Per layer embeddings', 'Fast memory, by streaming some weights from storage', 'Gemma 3n, Gemma 4 E2B and E4B'],
    ['Nested sub models (MatFormer)', 'One download that can run at several sizes', 'Gemma 3n'],
    ['Pruning and distillation from a bigger model', 'Training cost and quality at small size', 'Llama 3.2 1B and 3B']])}
''', kw=['grouped query attention', 'GQA', 'tied embeddings', 'per layer embeddings', 'effective parameters', 'MatFormer', 'vocabulary'])

K.lesson('choose', 'Choosing and running an SLM', f'''
{talk('To pick a small language model, start from the memory budget, as in the budgets chapter. At 4 bits each billion parameters needs about half a gigabyte, plus room for the KV cache and the runtime. Then test it on your own task, not just public leaderboards. A 1 billion parameter model can be great at rewriting a message or pulling out a date, and poor at open questions about the world. For those, a hybrid design sends the hard questions to a cloud model. To try one today, install Ollama and run ollama run llama3.2:1b, or use LM Studio, or llama.cpp directly.')}
{run('pick')}
{scene('Smart replies in a messaging app', '<p>A team wants three short reply suggestions for every incoming message, offline. They pick a 1 billion parameter model at 4 bits, about 0.6 GB, and fine tune it on anonymised example replies with LoRA. Replies are short, so even 15 tokens per second feels instant. For anything that needs facts or long answers, the app offers a button that asks the cloud assistant instead.</p>')}
{see('genai', 'ga-local', 'Open models and running LLMs locally', 'The Generative AI subject shows Ollama, LM Studio and llama.cpp step by step. This subject explains what makes them fit and run fast.')}
{gotcha('Trusting a leaderboard score for your use case. Small models vary a lot between tasks. Build a small test set of your own prompts and score candidates on it.')}
''', kw=['model choice', 'Ollama', 'LM Studio', 'llama.cpp', 'evaluation', 'hybrid', 'LoRA'])

K.lesson('limits', 'What small models cannot do well', f'''
{talk('Small models are not magic. They know fewer facts, because facts take parameters to store. They make more mistakes on long multi step reasoning. They follow complex instructions less reliably. And they invent things, which is called hallucination, at least as often as big models. Good products work with these limits: they give the small model a narrow job, feed it the facts it needs in the prompt, check its output with simple rules, and keep a person or a bigger model in the loop for important decisions.')}
{tradeoff([
    ['Small model on the device', 'Private, offline, instant, free per call', 'Fewer facts, weaker reasoning, more hallucination on open questions'],
    ['Big model in the cloud', 'Knowledge and reasoning', 'Latency, cost, needs a network, data leaves the device'],
    ['Small model plus retrieval', 'Facts from your own documents, still on the device', 'More engineering, a local index to keep fresh']])}
{see('genai', 'ga-rag', 'RAG end to end', 'Retrieval gives a small model the facts it lacks. The Generative AI subject builds it end to end.')}
''', kw=['limitations', 'hallucination', 'reasoning', 'narrow task', 'retrieval', 'guardrails'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a small model with Ollama. A student sizes models with params times bits over eight. A professional picks, fine tunes and evaluates an SLM for one job and ships it quantised. An expert trains SLMs: data mixtures, distillation from teachers and designs such as per layer embeddings.')}
{ladder(
    '<p>Small chat models can now run on your phone and keep your words private.</p>',
    '<p>Tokens per parameter, GQA, tied embeddings, memory at 4 bits.</p>',
    '<p>Choosing by your own test set, LoRA fine tuning, hybrid routing, shipping with llama.cpp or LiteRT-LM.</p>',
    '<p>Data mixtures, logit distillation, pruning large models into small ones, effective parameter designs.</p>')}
{grow('Run an SLM.', 'Choose and fine tune one.', 'Train one.')}
{deep('pruning plus distillation', '<p>NVIDIA’s Minitron work (2024) and Llama 3.2 both made small models by cutting a bigger trained model, removing layers, heads or neurons that matter least, then training the smaller model to copy the bigger one. This reached good quality with a small fraction of the training tokens of starting from scratch.</p>')}
''', kw=['beginner', 'expert', 'Minitron', 'pruning', 'distillation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>SLM</b>: about 0.1 to 8 billion parameters, runs on phones and laptops. Llama 3.2, SmolLM2, Gemma 3 and 4, Phi-4-mini, Qwen3.',
    '<b>Training</b>: far beyond Chinchilla’s 20 tokens per parameter, on high quality data, often distilled.',
    '<b>Design</b>: GQA, tied embeddings (embeddings can be 20 to 30 percent of a small model), per layer embeddings.',
    '<b>Choosing</b>: memory budget first (0.5 GB per billion at 4 bits), then your own test set.',
    '<b>Limits</b>: fewer facts, weaker reasoning. Narrow jobs, retrieval and hybrid routing.'],
    'Small models 2.1: knowledge distillation.')}
{files('Two tasks: count parameters and compute tokens per parameter.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A small language model has roughly', ['1 trillion parameters', '0.1 to 8 billion parameters', '10 parameters', '500 billion parameters'], 1, 'Phone sized.', 'Small enough for a device.')
K.quiz('e', 'Why run an SLM on the phone?', ['It knows more facts', 'Private, offline and fast with no cloud bill', 'It is always smarter', 'Phones have no CPU'], 1, 'BLERP.', 'Edge benefits.')
K.quiz('e', 'Chinchilla optimal training uses about how many tokens per parameter?', ['2', '20', '2,000', '200,000'], 1, 'Twenty.', 'Small models go far beyond.')
K.quiz('m', 'GQA saves memory by', ['Using fewer layers', 'Sharing key and value heads across query heads', 'Removing the vocabulary', 'Using float64'], 1, 'Grouped.', 'A smaller KV cache.')
K.quiz('m', 'Tied embeddings means', ['No embeddings', 'The same table is used for input tokens and output scores', 'Two separate tables', 'Embeddings on the GPU only'], 1, 'Shared.', 'Saves a vocab by hidden matrix.')
K.quiz('m', 'Llama 3.2 1B was made smaller from a bigger model by', ['Random guessing', 'Pruning and distillation from Llama 3.1 8B and 70B', 'Deleting the tokenizer', 'Training on less data'], 1, 'Cut and teach.', 'September 2024.')
K.quiz('m', 'E2B in Gemma 3n and Gemma 4 means', ['Exactly 2 billion parameters', 'Effective 2 billion: it uses the fast memory of a 2B model', 'Error 2B', 'Edge 2 bits'], 1, 'Effective.', 'Per layer embeddings stream from storage.')
K.quiz('h', 'Why over train a small model far beyond Chinchilla?', ['It is cheaper to train', 'Training is paid once, while cheaper inference is paid back on every device, every day', 'Chinchilla is wrong', 'Phones require it'], 1, 'Inference volume.', 'A deliberate trade.')
K.quiz('h', 'A 1B model has a 128K vocabulary and hidden size 2,048 with tied embeddings. The embedding share is about', ['2 percent', '21 percent', '80 percent', '0 percent'], 1, '262M of 1.24B.', 'Big vocabularies weigh a lot in small models.')
K.quiz('h', 'Your SLM invents facts about products. Best fix?', ['A bigger screen', 'Give it the facts with retrieval, narrow the task, validate outputs, route open questions to a bigger model', 'Raise the temperature', 'Remove the system prompt'], 1, 'Retrieval and narrowing.', 'Small models store fewer facts.')
K.quiz('x', 'Interview: choose an LLM for an offline note summariser on phones with 6 GB RAM. Plan?', ['The largest open model', 'Set an app memory budget (about 1.5 GB), shortlist 1B to 3B models at 4 bits, build a test set of real notes with reference summaries, measure quality, tokens per second and battery on two target phones, fine tune with LoRA if needed', 'Use the cloud', 'Train from scratch'], 1, 'Budget, shortlist, measure.', 'Your data, your phones.')

K.calc('e', 'A 3 billion parameter model at 4 bits. How many GB of weights?', '1.5', '0.5 bytes each.', ['4 bits = 0.5 bytes.', '3 &times; 10<sup>9</sup> &times; 0.5.', eq('1.5 GB')], check=1.5)
K.calc('e', 'Chinchilla optimal tokens for a 1 billion parameter model, in billions?', '20', '20 per parameter.', ['20 tokens per parameter.', '1 billion parameters.', eq('20 billion tokens')], check=20)
K.calc('m', 'Llama 3.2 1B (1.24 billion parameters) trained on 9 trillion tokens. Tokens per parameter? (whole number)', '7258', 'Tokens over parameters.', ['9 &times; 10<sup>12</sup> / 1.24 &times; 10<sup>9</sup>.', '= 7,258.06.', eq('about 7,258')], check=7258, tol=1)
K.calc('m', 'Vocabulary 128,256 and hidden size 2,048, tied. How many million embedding parameters? (1 decimal)', '262.7', 'Vocab times hidden.', ['128,256 &times; 2,048.', '= 262,668,288.', eq('&asymp; 262.7 million')], check=262.7, tol=0.05)
K.calc('h', 'That embedding as a share of 1.24 billion total, in percent? (whole number)', '21', 'Divide.', ['262.7 / 1,240.', '= 0.212.', eq('&asymp; 21 percent')], check=21.2, tol=0.5)
K.calc('h', 'A phone reads memory at 60 GB/s. A 3.8B model at 4 bits. At most how many tokens per second? (whole number)', '31', 'Bandwidth over model bytes.', ['3.8 &times; 0.5 = 1.9 GB per token.', '60 / 1.9 = 31.6.', eq('about 31 tokens per second')], check=31.6, tol=0.7)

K.assign('embshare', 'e', 'Share of embeddings',
         '<p>Write <code>emb_share(vocab, d, total)</code> returning the share of the total parameters taken by one tied embedding table of size vocab &times; d, as a percent rounded to 1 decimal.</p>',
         '''
def emb_share(vocab, d, total):
    # your code here
    pass
''', [('emb_share(128256, 2048, 1.24e9)', 21.2), ('emb_share(49152, 576, 135e6)', 21.0), ('emb_share(32000, 4096, 7e9)', 1.9)],
         '''
def emb_share(vocab, d, total):
    return round(vocab * d / total * 100, 1)
''', 'Vocab times hidden, over total, times 100.', '<p>In big models the embedding is tiny. In small ones it is a big slice.</p>')
K.assign('fitting', 'm', 'Largest model that fits',
         '<p>Write <code>largest(models, budget_mb, bits, extra_mb)</code>. models is a list of (name, billions). Return the name of the largest model whose weights (billions &times; 10<sup>9</sup> &times; bits / 8 bytes, in MB of 10<sup>6</sup>) plus extra_mb fit in budget_mb, or None.</p>',
         '''
def largest(models, budget_mb, bits, extra_mb):
    # your code here
    pass
''', [('largest([("a", 0.5), ("b", 1.0), ("c", 3.0)], 1500, 4, 400)', 'b'), ('largest([("a", 0.5), ("b", 1.0)], 500, 4, 400)', None), ('largest([("x", 3.8), ("y", 1.7)], 3000, 4, 500)', 'x')],
         '''
def largest(models, budget_mb, bits, extra_mb):
    best, size = None, -1
    for name, b in models:
        need = b * 1e9 * bits / 8 / 1e6 + extra_mb
        if need <= budget_mb and b > size:
            best, size = name, b
    return best
''', 'Compute the need for each, keep the biggest that fits.', '<p>Then test the winners on your own task.</p>')

K.must('SLM', 'About 0.1 to 8B parameters for phones and laptops: Llama 3.2 1B/3B, SmolLM2, Gemma 3 and Gemma 4 E2B/E4B, Phi-4-mini, Qwen3.')
K.must('Training', 'Chinchilla optimal is about 20 tokens per parameter. SLMs train far longer (Llama 3.2 1B: up to 9T tokens) on better data.')
K.must('Design', 'GQA, tied embeddings (big share in small models), per layer embeddings (effective parameters), pruning plus distillation.')
K.must('Choosing', 'Memory first: about 0.5 GB per billion at 4 bits plus KV cache and runtime. Then your own test set.')
K.must('Limits', 'Fewer facts and weaker reasoning. Give narrow jobs, retrieval and a route to a bigger model.')

T = K.topic(
    slug='ea-slm', topic='ea-slm', step=(1, 'Small by design', 'ea-s1', 'Network designs that are fast on devices, for images and for language.', 'Small models'),
    title='Small language models: big ideas in a few billion parameters', short='Small language models', badge='1.2', minutes=50,
    lead='What small language models are and which ones exist, why they are trained far beyond Chinchilla on better data, the design tricks that save memory, how to choose and run one, and what they cannot do well.',
    desc='small language model, SLM, Llama 3.2, SmolLM2, Gemma 3, Gemma 3n, Gemma 4, Phi-4-mini, Qwen3, Chinchilla, tokens per parameter, grouped query attention, tied embeddings, per layer embeddings, effective parameters',
    summary='Small language models, how they are trained and designed, and how to pick one.',
    keywords=['small language models', 'SLM', 'Gemma', 'Llama 3.2', 'GQA'],
    recap='<p>Small language models trade facts and deep reasoning for privacy, speed and zero cost per call. Train them long, design them to save memory, and give them narrow, well fed jobs.</p>',
    added='2026-12-07')
