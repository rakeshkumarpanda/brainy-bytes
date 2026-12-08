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
{talk('Not long ago, a chat model needed a data centre. Today a laptop, and even a good phone, can run a small language model at reading speed. People do it for privacy, such as summarising medical notes or company documents that must not leave the building, for offline use on a plane or a farm, for low cost when calls add up, and for control: the model does not change under you. The price is a smaller and less capable model than the best cloud ones, and you are now in charge of memory, speed and updates.')}
{wwh('A local language model runs fully on your device, using a quantised file and an engine such as llama.cpp, LiteRT-LM or MLX.',
     'Privacy, offline use, no cost per request, and a model that stays the same.',
     'Pick a model that fits your memory, download a 4 or 5 bit file, run it with a local engine, and call it from your app through a local API.')}
{stack([
    ('llama.cpp', 'C and C++ engine for GGUF files, runs on CPUs and GPUs on every platform. llama-cli to chat, llama-server for an OpenAI style API.', 'The base under many tools, laptops, servers, phones'),
    ('Ollama', 'An easy installer and model library built on llama.cpp, with a local API.', 'Quick start on a laptop'),
    ('LM Studio', 'A desktop app to find, download and chat with local models.', 'People who prefer a window to a terminal'),
    ('MLX', 'Apple’s array framework for Apple silicon, with mlx-lm for language models.', 'Macs with unified memory'),
    ('LiteRT-LM', 'Google’s engine for language models on Android and other devices.', 'Gemma class models in Android apps'),
    ('ONNX Runtime GenAI', 'Generate loop and KV cache on top of ONNX Runtime, with NPU providers.', 'Windows PCs and cross platform apps')])}
''', kw=['local LLM', 'on device language model', 'llama.cpp', 'Ollama', 'LM Studio', 'MLX', 'LiteRT-LM', 'privacy', 'offline'])

K.lesson('fit', 'Will it fit? Weights and the KV cache', f'''
{talk('Two things fill memory. First the weights: parameters times bits per weight. An 8 billion parameter model at 16 bits needs about 16 GB, but in the popular Q4_K_M format, which averages about 4.89 bits per weight for Llama 3.1 8B, it needs about 4.9 GB. Second the KV cache: for every token in the conversation the model keeps a key and a value vector in every layer, so the cache grows with the context length. Long chats or long documents can need gigabytes just for the cache. Leave room for the operating system and other apps too.')}
{fx('KV cache size', 'bytes = 2 &middot; layers &middot; kv heads &middot; head size &middot; tokens &middot; bytes per value', 'The 2 counts keys and values.', key=True)}
{run('fit')}
{table(['GGUF type', 'Bits per weight (Llama 3.1 8B)', 'When to pick it'], [
    ['Q8_0', '8.50', 'Almost no loss, if memory allows'],
    ['Q6_K', '6.56', 'Very close to the original'],
    ['Q5_K_M', '5.70', 'A safe quality choice'],
    ['Q4_K_M', '4.89', 'The usual default for laptops and phones'],
    ['IQ4_XS', '4.46', 'Smaller 4 bit with an importance matrix'],
    ['Q3_K_M', '4.00', 'Tight memory, some quality loss'],
    ['Q2_K', '3.16', 'Last resort, clear quality loss']])}
{gotcha('Planning only for the weights. A model that just fits at a 2,000 token context may run out of memory on a long document, because the KV cache grows with every token. Plan for the longest context you will allow.')}
''', kw=['GGUF', 'Q4_K_M', 'bits per weight', 'KV cache', 'context length', 'memory planning', 'quantisation types'])

K.lesson('speed', 'Prefill and decode: why tokens per second is about memory', f'''
{talk('A chat reply has two phases. First the model reads your whole prompt at once, called prefill. That is a lot of maths done in parallel, so it is limited by compute, the TOPS of the chip. Then it writes the answer one token at a time, called decode. For every single token it must read all the weights from memory again, so decode speed is limited by memory bandwidth. A simple estimate: tokens per second is at most bandwidth divided by the size of the weights. That is why a 4 bit model is not only smaller but also faster, and why Macs with very fast unified memory are popular for local models. Google reports that Gemma 4 E2B decodes at about 52 tokens per second on the GPU of a Galaxy S26 Ultra.')}
{fx('Decode speed limit', 'tokens per second &le; ' + frac('memory bandwidth (GB/s)', 'weights (GB)'), 'Every new token reads every weight once.', key=True)}
{viz('eallmrun')}
{run('speed')}
''', kw=['prefill', 'decode', 'tokens per second', 'memory bandwidth', 'compute bound', 'memory bound', 'time to first token', 'unified memory'])

K.lesson('run', 'Running one yourself', f'''
{talk('The quickest start on a laptop is Ollama or LM Studio. For full control, build or download llama.cpp, get a GGUF file of a small open model such as a Gemma, Llama, Qwen or Phi model, and run llama-cli to chat or llama-server to give your apps a local web API that speaks the same format as the OpenAI API. Read the model’s licence first: some open models allow any use, others have rules. Start small, with a model of 1 to 4 billion parameters, and move up only if your memory and speed allow.')}
{setup('a local chat model with llama.cpp', [
    ('Install', 'Download a release of llama.cpp for your system from its GitHub page, or install it with a package manager such as Homebrew (brew install llama.cpp).'),
    ('Get a model', 'Download a GGUF file of a small open model at Q4_K_M from Hugging Face. Check the licence.'),
    ('Chat', 'llama-cli -m model.gguf'),
    ('Serve', 'llama-server -m model.gguf --port 8080, then send requests to http://localhost:8080/v1/chat/completions'),
    ('Measure', 'Note the prompt and generation speeds that llama.cpp prints after each reply.')])}
{talk('Two more tricks make local models faster. Speculative decoding lets a tiny draft model guess several tokens ahead and the big model check them all in one pass, keeping the big model’s exact output. And sampling settings change the feel: temperature makes choices more or less random, and top-p keeps only the most likely words.')}
{run('sample')}
''', kw=['llama-cli', 'llama-server', 'OpenAI compatible API', 'Hugging Face', 'licence', 'speculative decoding', 'temperature', 'top-p', 'sampling'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner chats with a local model in Ollama or LM Studio. A student picks quantisation types and context sizes from a memory plan. A professional builds apps on llama-server, LiteRT-LM or ONNX Runtime GenAI, measures prefill and decode speed, and handles licences and updates. An expert writes kernels, new quantisation types and decoding methods.')}
{ladder(
    '<p>Chat with a local model in a desktop app.</p>',
    '<p>Memory plans: weights, KV cache, GGUF types. Prefill against decode.</p>',
    '<p>Local APIs in products, speculative decoding, per device model choice, licence checks.</p>',
    '<p>Kernels, quantisation formats, new decoding methods in the engines.</p>')}
{grow('Chat locally.', 'Ship local AI features.', 'Build the engines.')}
{deep('why mixture of experts helps on devices', '<p>A mixture of experts model has many expert blocks but uses only a few for each token. Speed follows the weights actually read per token, not the total. The catch is that all experts must still be stored, so memory, not speed, becomes the limit.</p>')}
''', kw=['beginner', 'expert', 'mixture of experts'])

K.lesson('recap', 'Chapter summary', f'''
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
