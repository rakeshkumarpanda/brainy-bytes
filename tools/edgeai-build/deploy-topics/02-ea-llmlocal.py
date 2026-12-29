# Deploying on devices 1.2: running language models locally. Checked on 2026-12-08 against the llama.cpp README and
# quantisation docs (GGUF, llama-cli, llama-server with an OpenAI style API, Q4_K_M and other types, bits per weight
# for Llama 3.1 8B: Q2_K 3.16, Q3_K_M 4.00, Q4_K_M 4.89, Q5_K_M 5.70, Q6_K 6.56, Q8_0 8.50, IQ4_XS 4.46), the Ollama and
# LM Studio sites, Apple's MLX repository, Google's Gemma 4 announcement (2 April 2026: E2B, E4B, 26B mixture of experts
# and 31B sizes, Apache 2.0), the LiteRT-LM repository (version 0.19, 2 November 2026) and Google's published Gemma 4
# E2B speed on a Galaxy S26 Ultra GPU (about 52 tokens per second decode), and Leviathan et al., "Fast Inference from
# Transformers via Speculative Decoding" (ICML 2023).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-llmlocal')
K = Kit()

K.code('fit', r'''
# Will a model fit? Weights from bits per weight, plus the KV cache for the context you want
def weights_gb(params_b, bpw):
    return params_b * 1e9 * bpw / 8 / 1e9

def kv_gb(layers, kv_heads, head_dim, ctx, bytes_per=2):
    return 2 * layers * kv_heads * head_dim * ctx * bytes_per / 1e9   # 2 = keys and values

# A Llama 3.1 8B shape: 32 layers, 8 KV heads of size 128
for name, bpw in [("F16", 16), ("Q8_0", 8.5), ("Q4_K_M", 4.89), ("Q2_K", 3.16)]:
    w = weights_gb(8.03, bpw)
    for ctx in [4096, 32768]:
        kv = kv_gb(32, 8, 128, ctx)
        print(f"{name:7s} weights {w:5.2f} GB + KV cache for {ctx:5d} tokens {kv:4.2f} GB = {w + kv:5.2f} GB")
''')

K.code('speed', r'''
# Two phases: reading the prompt (prefill) is limited by compute, writing each new token (decode) by memory bandwidth
def decode_tps(weights_gb, bandwidth_gbs):
    return bandwidth_gbs / weights_gb              # every new token reads all the weights once

def prefill_s(prompt_tokens, params_b, tops):
    flops = 2 * params_b * 1e9 * prompt_tokens     # about 2 operations per weight per token
    return flops / (tops * 1e12)

for dev, bw, tops in [("phone", 60, 10), ("laptop", 120, 30), ("Apple M-series Max", 400, 30)]:
    w = 8.03 * 4.89 / 8                            # 8B at Q4_K_M, in GB
    print(f"{dev:18s} decode at most {decode_tps(w, bw):5.1f} tokens/s, "
          f"a 1000 token prompt needs at least {prefill_s(1000, 8.03, tops):5.2f} s")
''')

K.code('sample', r'''
# The decode loop picks one token at a time: temperature and top-p change how adventurous it is
import numpy as np

words = ["the", "cat", "sat", "on", "a", "mat", "rug", "sofa"]
logits = np.array([0.5, 2.0, 1.0, 0.2, 0.1, 3.0, 2.6, 1.2])

def probs(logits, temperature):
    z = logits / temperature
    e = np.exp(z - z.max())
    return e / e.sum()

def top_p(p, keep):
    order = np.argsort(-p)
    cum = np.cumsum(p[order])
    chosen = order[: np.searchsorted(cum, keep) + 1]
    q = np.zeros_like(p); q[chosen] = p[chosen]
    return q / q.sum()

for t in [0.5, 1.0, 1.5]:
    p = top_p(probs(logits, t), 0.9)
    top = np.argsort(-p)[:3]
    print(f"temperature {t}: " + ", ".join(f"{words[i]} {p[i]:.2f}" for i in top), f"({(p > 0).sum()} words left after top-p 0.9)")
''')

K.lesson('why', 'Your own chat model, on your own machine', f'''
<h3>A library of your own</h3>
<p>You can go to the public library. It is huge, and it has nearly every book. But it closes at 8 o&rsquo;clock, somebody writes down what you borrow, and next year it may have different books. Or you have a shelf at home. It is smaller. In exchange it is always open, nobody sees what you read, and no book disappears overnight.</p>
<p>A chat model in the internet is the public library. One on your own laptop is the shelf.</p>
<p>Only a few years ago this was not possible. Today a normal laptop writes as fast as you read. Why should one want this? For four reasons. Privacy: a doctor wants to have reports summarised and is not allowed to send them anywhere. No internet: on a plane, on a ship, on a farm. Costs: a company has a million short texts to be sorted, and with every single one a fee would be due. And control: the model remains exactly as it is. If you have tested it today, it will give the same answers in two years.</p>
{wwh('A local language model runs fully on your device, using a quantised file and an engine such as llama.cpp, LiteRT-LM or MLX.',
     'Privacy, offline use, no cost per request, and a model that stays the same.',
     'Pick a model that fits your memory, download a 4 or 5 bit file, run it with a local engine, and call it from your app through a local API.')}
<h3>What you give up</h3>
<p>You should also know the other side. The model is smaller. It knows less, and it makes more mistakes in long considerations. And you are now your own technician. If it is slow, nobody else is to blame.</p>
{stack([
    ('llama.cpp', 'C and C++ engine for GGUF files, runs on CPUs and GPUs on every platform. llama-cli to chat, llama-server for an OpenAI style API.', 'The base under many tools, laptops, servers, phones'),
    ('Ollama', 'An easy installer and model library built on llama.cpp, with a local API.', 'Quick start on a laptop'),
    ('LM Studio', 'A desktop app to find, download and chat with local models.', 'People who prefer a window to a terminal'),
    ('MLX', 'Apple’s array framework for Apple silicon, with mlx-lm for language models.', 'Macs with unified memory'),
    ('LiteRT-LM', 'Google’s engine for language models on Android and other devices.', 'Gemma class models in Android apps'),
    ('ONNX Runtime GenAI', 'Generate loop and KV cache on top of ONNX Runtime, with NPU providers.', 'Windows PCs and cross platform apps')])}
<p>Which of these programs should you take? If you prefer clicking to typing: LM Studio. If one line in the terminal does not frighten you: Ollama. Under both of them there is the same engine, llama.cpp. You only need it directly if you want to set everything yourself. MLX is only for Macs, and the last two are for people who build apps.</p>
<h3>A calculation for a small company</h3>
<p>A tax office has 12 employees. Every day each of them wants to have about 30 letters summarised. That is 360 letters a day, each with about 800 tokens to read and 150 to write.</p>
<p>With a service in the internet that would be cheap, perhaps a dollar a day. The money is therefore not the reason. The reason is that every letter contains names, incomes and tax numbers. Each of them would leave the building. For this the office would need contracts, checks and the consent of its clients.</p>
<p>So it puts one computer with a good graphics card in the corner. The model with 8 billion parameters runs on it at about 50 tokens per second. One letter takes 3 seconds for writing and half a second for reading. 360 letters are 21 minutes of calculation a day. The computer is bored for the rest of the time. It costs about 2,000 dollars once, and nobody has to explain to a client where their letter went.</p>
<p>The test before buying was simple. Somebody took 40 old letters, had them summarised and compared them with their own summaries. 37 were usable straight away. In 3 an amount was missing. So a rule was added: every summary shows the original amounts next to it. This is how a sensible local project begins, with 40 letters and not with a purchase.</p>
''', kw=['local LLM', 'on device language model', 'llama.cpp', 'Ollama', 'LM Studio', 'MLX', 'LiteRT-LM', 'privacy', 'offline'])

K.lesson('fit', 'Will it fit? Weights and the KV cache', f'''
<h3>Two things on the desk</h3>
<p>Before you download anything, calculate for a minute. That saves you hours.</p>
<p>Imagine your desk. On it lies a thick book, the model. It always takes up the same space. Next to it is your notebook, and it becomes thicker with each page of the conversation. The desk is your memory. If both together do not fit on it, you have to keep getting up and going to the cupboard, and everything becomes unbearably slow.</p>
<p>The book first. Parameters times bits, divided by 8. The model in the program has 8.03 billion parameters. With 16 bits it is 16.06 gigabytes, with Q4_K_M 4.91. Then the notebook.</p>
{fx('KV cache size', 'bytes = 2 &middot; layers &middot; kv heads &middot; head size &middot; tokens &middot; bytes per value', 'The 2 counts keys and values.', key=True)}
<p>Take the formula apart. For every token the model notes down two things, a key and a value. That is the 2. It does this in every layer, here there are 32. In each layer there are 8 groups of heads with 128 numbers each. And each number has 2 bytes. 2 × 32 × 8 × 128 × 2 = 131,072 bytes. So every token costs 128 kilobytes. This does not sound like much. With 4,096 tokens it is 0.54 gigabytes, and with 32,768 it is 4.29. Then the notebook is almost as thick as the book.</p>
{run('fit')}
<p>Look for your computer in the output. You have a laptop with 16 gigabytes. The system and the browser need about 6 of them, so 10 are left. F16: not a chance. Q8_0 with a short conversation: 9.07, that is very tight. Q4_K_M with a short one: 5.45, comfortable. Q4_K_M with a very long one: 9.20, just about.</p>
{table(['GGUF type', 'Bits per weight (Llama 3.1 8B)', 'When to pick it'], [
    ['Q8_0', '8.50', 'Almost no loss, if memory allows'],
    ['Q6_K', '6.56', 'Very close to the original'],
    ['Q5_K_M', '5.70', 'A safe quality choice'],
    ['Q4_K_M', '4.89', 'The usual default for laptops and phones'],
    ['IQ4_XS', '4.46', 'Smaller 4 bit with an importance matrix'],
    ['Q3_K_M', '4.00', 'Tight memory, some quality loss'],
    ['Q2_K', '3.16', 'Last resort, clear quality loss']])}
<p>So for most people the line Q4_K_M is the right one. If you have more room, go up to Q5 or Q6. Before you go down to Q3 or Q2, rather take a smaller model with Q4.</p>
{gotcha('Planning only for the weights. A model that just fits at a 2,000 token context may run out of memory on a long document, because the KV cache grows with every token. Plan for the longest context you will allow.')}
<h3>A setting that many overlook</h3>
<p>Programs such as Ollama have a setting for the length of the context. If it is small, for example 4,096, the notebook stays thin. But then the model forgets the beginning of a long conversation without saying so. If you put in a document of 30 pages and it only knows about the last 6, then this is why. If it is large, more memory is reserved from the start, even if you only say &ldquo;hello&rdquo;. So set it to what you really need.</p>
<h3>If it is just not enough</h3>
<p>Suppose that you are short of 1 gigabyte. There are four ways out, in the order in which you should try them. Close the browser, since with 30 open tabs it alone takes 3 gigabytes. Halve the length of the context. Store the notebook with 8 bits instead of 16, which many programs offer as a setting. And only then take a smaller model.</p>
<p>Some programs can also divide a model: 24 of 32 layers on the graphics card, 8 in the normal memory. This works, but the slow part sets the pace. If a quarter of the weights lies in memory that is five times slower, then for this quarter alone you need more time than for all the rest together. So the whole thing becomes about half as fast. It is a way out for trying something, and not for daily use.</p>
''', kw=['GGUF', 'Q4_K_M', 'bits per weight', 'KV cache', 'context length', 'memory planning', 'quantisation types'])

K.lesson('speed', 'Prefill and decode: why tokens per second is about memory', f'''
<h3>Reading and writing are two different things</h3>
<p>If you ask a model something, it does two things one after the other. First it reads your question. Then it writes the answer. The two work so differently that one has to calculate them separately.</p>
<p>When reading, it sees the entire text at once. It can process all the words side by side. This is an enormous amount of calculation, and the chip is fully occupied. So the calculating power decides, the TOPS. This phase is called prefill, and you notice it as the pause before the first word.</p>
<p>When writing, it can only produce one word after another, since each depends on the one before it. And for each single word all the weights have to be fetched from the memory once. Calculating is quick, but the carrying takes time. So here the speed of the memory decides. This phase is called decode.</p>
{fx('Decode speed limit', 'tokens per second &le; ' + frac('memory bandwidth (GB/s)', 'weights (GB)'), 'Every new token reads every weight once.', key=True)}
{viz('eallmrun')}
<p>The animation shows both for a laptop. The model has 4 billion parameters, 2.44 gigabytes. Reading 500 tokens: 0.13 seconds. Writing: 120 gigabytes per second ÷ 2.44 = at most 49 tokens per second. An answer with 200 tokens takes at least 4.1 seconds. So the reading is hardly noticeable, and the writing is what you wait for.</p>
<p>Take the second suggestion, the same model with 16 bits. Now 8 gigabytes have to be carried for each word, and it falls to 15. From this you see: fewer bits do not only save space. They make it faster in the same proportion.</p>
{run('speed')}
<p>The output compares three devices with a model of 8 billion. The telephone manages at most 12 tokens per second, the laptop 24, a Mac with fast memory 81. You read about 4 to 5 words per second, that is about 6 tokens. So even the telephone would be fast enough for reading. If a program is to process the text, for example a hundred emails, you will be glad of the 81.</p>
<p>These are upper limits. In reality you reach perhaps 60 to 80 per cent of this. If you measure much less, something is wrong. Usually the model does not fit completely into the fast memory.</p>
''', kw=['prefill', 'decode', 'tokens per second', 'memory bandwidth', 'compute bound', 'memory bound', 'time to first token', 'unified memory'])

K.lesson('run', 'Running one yourself', f'''
<h3>Your first evening</h3>
{setup('a local chat model with llama.cpp', [
    ('Install', 'Download a release of llama.cpp for your system from its GitHub page, or install it with a package manager such as Homebrew (brew install llama.cpp).'),
    ('Get a model', 'Download a GGUF file of a small open model at Q4_K_M from Hugging Face. Check the licence.'),
    ('Chat', 'llama-cli -m model.gguf'),
    ('Serve', 'llama-server -m model.gguf --port 8080, then send requests to http://localhost:8080/v1/chat/completions'),
    ('Measure', 'Note the prompt and generation speeds that llama.cpp prints after each reply.')])}
<p>Do it now, if you can. The download is the longest part. Take a model with 1 to 4 billion parameters. When it is running, ask it something from your own field, something that you know well. In this way you find out most quickly what it can do and where it begins to invent things.</p>
<p>Before using it in a company, read the licence. &ldquo;Open&rdquo; does not mean the same everywhere. Some may be used for anything, others not above a certain number of users, or not for certain purposes. This is written on the page of the model, usually on one screen.</p>
<h3>The local socket</h3>
<p>The command llama-server is more than a chat. It opens an address on your own computer that speaks the same language as the well-known services in the internet. An app that was written for one of these can be directed to your computer by changing one line, the address. So you can try out in the evening what it would be like if everything stayed with you.</p>
<h3>Two tricks for more speed</h3>
<p>The first is called speculative decoding. Imagine an experienced boss and a quick assistant. The assistant writes four words in advance. The boss looks at all four in one go and says, &ldquo;The first three are right, the fourth is not.&rdquo; Looking takes the boss as long as writing one single word. So with one step three words are gained. The assistant is a tiny model, the boss is your large one. The text at the end is exactly the one that the boss would have written alone. It only comes sooner.</p>
<p>The second trick is not to say too much. Every token in your instruction has to be read, and every one in the answer has to be written. &ldquo;Answer in one sentence&rdquo; often makes a model five times as fast as any new hardware.</p>
<h3>How adventurous should it be</h3>
{run('sample')}
<p>At each step the model does not have one word but a list with probabilities. &ldquo;The cat sat on the...&rdquo; mat, rug, cat, sofa. How to choose from it? The temperature decides. You know it from the chapter on distillation. In the program at 0.5 it is mat with 63 per cent, and only three words are left to choose from at all. At 1.5 it is only 33 per cent, and six words may be chosen.</p>
<p>A low temperature is good for facts, code and filling in forms. There you do not want any surprises. A higher one is good for names for a dog or the beginning of a story. The second setting, top-p, cuts off the tail: at 0.9 it keeps the most probable words that together make up 90 per cent. So nonsense that would have come up once in a hundred times never appears.</p>
''', kw=['llama-cli', 'llama-server', 'OpenAI compatible API', 'Hugging Face', 'licence', 'speculative decoding', 'temperature', 'top-p', 'sampling'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Chat with a local model in a desktop app.</p>',
    '<p>Memory plans: weights, KV cache, GGUF types. Prefill against decode.</p>',
    '<p>Local APIs in products, speculative decoding, per device model choice, licence checks.</p>',
    '<p>Kernels, quantisation formats, new decoding methods in the engines.</p>')}
{grow('Chat locally.', 'Ship local AI features.', 'Build the engines.')}
{deep('why mixture of experts helps on devices', '<p>A mixture of experts model has many expert blocks but uses only a few for each token. Speed follows the weights actually read per token, not the total. The catch is that all experts must still be stored, so memory, not speed, becomes the limit.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;My graphics card has a lot of TOPS, so the answer comes quickly.&rdquo; It helps with reading the question. For writing the answer it is the speed of the memory that counts, and whether the model fits into it completely. A card with less calculating power and more fast memory often wins.</p>
''', kw=['beginner', 'expert', 'mixture of experts'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take your own computer. Find out two numbers: how many gigabytes of memory are free, and how many gigabytes per second the memory manages. Then choose a model and calculate: the size with Q4_K_M (parameters in billions times 0.61), plus the notebook for 8,000 tokens (about 1 gigabyte with a model of 8 billion). After this the upper limit of the speed. Then install it and measure. If your forecast is right to within a third, you have understood this chapter.</p>
{recap([
    '<b>Why local</b>: privacy, offline, no cost per request, stable behaviour. Smaller models than the cloud.',
    '<b>Engines</b>: llama.cpp (GGUF), Ollama, LM Studio, MLX, LiteRT-LM, ONNX Runtime GenAI.',
    '<b>Memory</b>: weights = parameters &times; bits / 8, plus a KV cache that grows with the context.',
    '<b>Speed</b>: prefill is compute bound, decode is bandwidth bound: tokens per second at most bandwidth / weights.',
    '<b>Tricks</b>: 4 to 5 bit types, speculative decoding, sensible sampling.'],
    'Deploying on devices 2.1: TinyML on microcontrollers.')}
{files('Two tasks: KV cache size and the decode speed limit.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'GGUF files are run by', ['TensorRT', 'llama.cpp and tools built on it', 'Core ML only', 'Excel'], 1, 'llama.cpp.', 'Also Ollama and LM Studio.')
K.quiz('e', 'A big reason to run a chat model locally is', ['It is always smarter', 'Private data stays on the machine', 'It needs no memory', 'It is the only option'], 1, 'Privacy.', 'Also offline use.')
K.quiz('e', 'Q4_K_M uses roughly how many bits per weight for Llama 3.1 8B?', ['16', '8.5', '4.89', '1'], 2, 'About 4.9.', 'A common default.')
K.quiz('m', 'Decode speed is mostly limited by', ['The screen', 'Memory bandwidth', 'The prompt length only', 'The licence'], 1, 'Reading weights.', 'Every token reads all weights.')
K.quiz('m', 'Prefill is mostly limited by', ['Compute (TOPS)', 'Battery', 'Disk', 'Network'], 0, 'Many tokens at once.', 'Parallel maths.')
K.quiz('m', 'The KV cache grows with', ['The model licence', 'The number of tokens in the context', 'The temperature', 'The disk size'], 1, 'Per token.', 'Plan for long chats.')
K.quiz('m', 'llama-server gives your apps', ['A GPU', 'A local web API in the OpenAI style', 'A training loop', 'A phone app'], 1, 'Local API.', '/v1/chat/completions.')
K.quiz('h', 'Speculative decoding', ['Changes the big model’s answers', 'Lets a draft model guess tokens that the big model checks in one pass, keeping its exact output', 'Removes the KV cache', 'Only works in the cloud'], 1, 'Draft and verify.', 'Leviathan et al., 2023.')
K.quiz('h', 'Lower temperature makes the sampling', ['More random', 'More focused on the likely words', 'Slower', 'Use more memory'], 1, 'Sharper.', 'Divides logits by a small number.')
K.quiz('h', 'A mixture of experts model on a device is mainly limited by', ['Speed', 'Memory to store all experts', 'The prompt', 'The screen'], 1, 'Storage.', 'Speed follows active weights.')
K.quiz('x', 'Interview: a law firm wants document Q and A on office laptops with 16 GB RAM, no cloud. Plan?', ['A 70B model at 16 bits', 'A 4B to 8B model at Q4_K_M or Q5_K_M in llama.cpp or ONNX Runtime GenAI, a memory plan for weights plus KV cache at the needed context, retrieval to keep prompts short, measured speeds, licence check, and a local server for the app', 'Use a phone', 'Upload to the cloud anyway'], 1, 'Fit, measure, keep context lean.', 'Retrieval shortens prompts.')

K.calc('e', 'An 8B model at 16 bits. Weights in GB? (1 GB = 1e9 bytes)', '16', '8e9 &times; 2.', ['2 bytes per weight.', '16e9 bytes.', eq('16 GB')], check=16)
K.calc('e', 'The same at 4 bits per weight?', '4', '8e9 &times; 0.5.', ['Half a byte each.', '4e9 bytes.', eq('4 GB')], check=4)
K.calc('m', 'Weights 4.9 GB, bandwidth 120 GB/s. Decode limit in tokens per second? (1 decimal)', '24.5', '120 / 4.9.', ['Each token reads 4.9 GB.', '120 / 4.9.', eq('about 24.5 tokens per second')], check=24.49, tol=0.05)
K.calc('m', 'KV cache: 32 layers, 8 KV heads, head size 128, 4096 tokens, 2 bytes. Size in GB? (2 decimals, 1 GB = 1e9)', '0.54', '2 &times; 32 &times; 8 &times; 128 &times; 4096 &times; 2.', ['Per token: 2 &times; 32 &times; 8 &times; 128 &times; 2 = 131,072 bytes.', '&times; 4096 = 536,870,912.', eq('about 0.54 GB')], check=0.5369, tol=0.006)
K.calc('h', 'Same model at 32,768 tokens? (2 decimals)', '4.29', '8 times more.', ['32,768 / 4096 = 8.', '0.537 &times; 8.', eq('about 4.29 GB')], check=4.295, tol=0.006)
K.calc('h', 'Prefill of 1000 tokens with an 8B model on a 10 TOPS chip, at 2 operations per weight per token. Seconds? (1 decimal)', '1.6', '2 &times; 8e9 &times; 1000 / 1e13.', ['1.6e13 operations.', 'Divide by 1e13 per second.', eq('at least 1.6 s')], check=1.6)

K.assign('kvgb', 'e', 'KV cache size',
         '<p>Write <code>kv_gb(layers, kv_heads, head_dim, tokens, bytes_per)</code> returning the KV cache in GB (1e9 bytes), rounded to 2 decimals. Remember the factor 2 for keys and values.</p>',
         '''
def kv_gb(layers, kv_heads, head_dim, tokens, bytes_per):
    # your code here
    pass
''', [('kv_gb(32, 8, 128, 4096, 2)', 0.54), ('kv_gb(32, 8, 128, 32768, 2)', 4.29), ('kv_gb(26, 4, 256, 8192, 2)', 0.87)],
         '''
def kv_gb(layers, kv_heads, head_dim, tokens, bytes_per):
    return round(2 * layers * kv_heads * head_dim * tokens * bytes_per / 1e9, 2)
''', 'Multiply everything.', '<p>Quantising the KV cache to 8 bits halves it.</p>')
K.assign('tps', 'm', 'The decode limit',
         '<p>Write <code>max_tps(params_b, bpw, bandwidth_gbs)</code>: weights in GB are params_b &times; bpw / 8. Return bandwidth divided by that, rounded to 1 decimal.</p>',
         '''
def max_tps(params_b, bpw, bandwidth_gbs):
    # your code here
    pass
''', [('max_tps(8.03, 4.89, 120)', 24.4), ('max_tps(2, 4, 60)', 60.0), ('max_tps(8, 16, 400)', 25.0)],
         '''
def max_tps(params_b, bpw, bandwidth_gbs):
    return round(bandwidth_gbs / (params_b * bpw / 8), 1)
''', 'Weights first.', '<p>Real speeds come out lower, but this sets the ceiling.</p>')

K.must('Engines', 'llama.cpp (GGUF, llama-cli, llama-server with an OpenAI style API), Ollama, LM Studio, MLX, LiteRT-LM, ONNX Runtime GenAI.')
K.must('Memory', 'Weights = params &times; bpw / 8. Q4_K_M about 4.89 bpw for Llama 3.1 8B. KV cache = 2 &middot; layers &middot; kv heads &middot; head size &middot; tokens &middot; bytes.')
K.must('Speed', 'Prefill: compute bound. Decode: bandwidth bound, tokens/s at most bandwidth / weights. Gemma 4 E2B about 52 tokens/s on an S26 Ultra GPU (Google).')
K.must('Tricks', 'Speculative decoding (draft and verify, same output). Temperature and top-p sampling. Shorter prompts with retrieval.')
K.must('Practice', 'Start with 1B to 4B at Q4_K_M, check the licence, plan for the longest context, measure prompt and generation speed.')

T = K.topic(
    slug='ea-llmlocal', topic='ea-llmlocal', step=(1, 'Phones and local language models', 'ea-d1', 'Apps on Android and iOS, and chat models on your own laptop or phone.', 'Deploying on devices'),
    title='Running language models locally: memory, speed and engines', short='Local language models', badge='1.2', minutes=55,
    lead='Run chat models on laptops and phones: why people do it, the engines (llama.cpp, Ollama, LM Studio, MLX, LiteRT-LM, ONNX Runtime GenAI), memory plans for weights and the KV cache with GGUF types, why decode speed follows memory bandwidth, and how to set up and tune your own local model.',
    desc='local LLM, llama.cpp, GGUF, Q4_K_M, Ollama, LM Studio, MLX, LiteRT-LM, ONNX Runtime GenAI, KV cache, context length, prefill, decode, tokens per second, memory bandwidth, speculative decoding, temperature, top-p, Gemma 4',
    summary='GGUF types, KV cache, bandwidth bound decode and local engines.',
    keywords=['llama.cpp', 'GGUF', 'KV cache', 'tokens per second'],
    recap='<p>Plan memory for weights plus the KV cache, expect decode speed near bandwidth divided by weight size, start small with Q4_K_M, and measure on the real machine.</p>',
    added='2026-12-08')
