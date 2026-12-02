# Tune 2.1: open weight models and running them locally. Checked against the Open Source Initiative's Open Source AI
# Definition 1.0 (October 2024), model cards and licences of Llama (Meta community licence), Mistral 7B (Apache 2.0),
# Qwen3 (Apache 2.0, April 2025), Gemma 3 (Gemma terms, March 2025), DeepSeek-R1 (MIT, January 2025), Phi-4 (MIT) and
# gpt-oss-120b and gpt-oss-20b (Apache 2.0, August 2025), the Ollama documentation (ollama run, REST API on port 11434,
# Python library), llama.cpp (GGUF, Q4_K_M), LM Studio, vLLM, GPTQ (Frantar et al. 2022), AWQ (Lin et al. 2023), and the
# Hugging Face Transformers pipeline documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-local')
K = Kit()

K.code('mem', r'''
# Will it fit? Rough memory for model weights at different bit widths, plus 20 percent extra
models = {"Llama 3.2 3B": 3.2, "Qwen3 8B": 8.2, "Gemma 3 27B": 27, "Llama 3.3 70B": 70}
for name, billions in models.items():
    row = []
    for bits in (16, 8, 4):
        gb = billions * bits / 8 * 1.2
        row.append(f"{bits:2d} bit {gb:6.1f} GB")
    print(f"{name:14s}", " | ".join(row))
''')

K.code('quant', r'''
# Symmetric 8 bit and 4 bit quantization of a few weights
weights = [0.12, -0.53, 0.91, -0.07, 0.33, -0.88]

def quantize(ws, bits):
    levels = 2 ** (bits - 1) - 1                 # 127 for 8 bit, 7 for 4 bit
    scale = max(abs(w) for w in ws) / levels     # one scale for the whole group
    q = [round(w / scale) for w in ws]           # small whole numbers, stored cheaply
    return q, scale

for bits in (8, 4):
    q, scale = quantize(weights, bits)
    back = [round(v * scale, 3) for v in q]
    err = max(abs(a - b) for a, b in zip(weights, back))
    print(f"{bits} bit: stored {q}")
    print(f"       back {back}  biggest error {err:.3f}")
''')

K.code('speed', r'''
# Writing each new token reads all the weights once, so memory bandwidth sets the speed limit
devices = {"laptop CPU, DDR5": 60, "Apple M3 Pro": 150, "RTX 4090 GPU": 1008}   # GB per second
model_gb = 8.2 * 4 / 8                                                          # an 8B model in 4 bit
for name, bw in devices.items():
    print(f"{name:18s} about {bw / model_gb:5.0f} tokens per second at best")
''')

OLLAMA = '''import ollama

reply = ollama.chat(
    model="llama3.2",
    messages=[{"role": "user", "content": "Give me three tips to save water at home."}],
)
print(reply["message"]["content"])'''

CURL = '''curl http://localhost:11434/api/chat -d '{
  "model": "llama3.2",
  "messages": [{"role": "user", "content": "Why is the sky blue?"}],
  "stream": false
}\''''

HF = '''from transformers import pipeline

chat = pipeline("text-generation", model="Qwen/Qwen2.5-1.5B-Instruct")
messages = [{"role": "user", "content": "Explain a rainbow in two sentences."}]
out = chat(messages, max_new_tokens=120)
print(out[0]["generated_text"][-1]["content"])'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('open', 'Open weight models', f'''
{talk('Some companies keep their best models behind an API: you send text and get text back, but you never see the model. Others publish the weights, the trained numbers, so anyone can download the model and run it on their own computer. These are called open weight models. Meta’s Llama, Mistral, Alibaba’s Qwen, Google’s Gemma, DeepSeek, Microsoft’s Phi and OpenAI’s gpt-oss, released in August 2025, are well known examples. Open weight is not always open source. The Open Source Initiative’s definition from October 2024 also asks for enough information about the training data and code to rebuild the model, which most releases do not give. Licences differ too: Qwen3, gpt-oss and Mistral 7B use Apache 2.0, DeepSeek-R1 and Phi-4 use MIT, while Llama and Gemma have their own terms with some limits. Always read the licence before using a model in a product.')}
{wwh('An open weight model is one whose trained weights you can download and run yourself.',
     'For privacy, offline use, control over versions, fine tuning, and lower cost at high volume.',
     'Download weights from Hugging Face or a tool like Ollama, often in a quantized form, and run them on a GPU, a Mac or even a CPU.')}
{table(['Family', 'Maker', 'Licence (check the model card)'], [
    ['Llama 3 and 4', 'Meta', 'Llama community licence with limits'],
    ['Qwen3', 'Alibaba', 'Apache 2.0'],
    ['Mistral 7B and others', 'Mistral AI', 'Apache 2.0 for many, others differ'],
    ['Gemma 3', 'Google', 'Gemma terms of use'],
    ['DeepSeek-V3 and R1', 'DeepSeek', 'MIT for R1'],
    ['Phi-4', 'Microsoft', 'MIT'],
    ['gpt-oss-20b and 120b', 'OpenAI', 'Apache 2.0']])}
{versus('API model', 'Open weight model on your machine', [
    ['Quality', 'Usually the strongest models', 'Good and improving, often a step behind'],
    ['Privacy', 'Data goes to the provider', 'Data never leaves your machine'],
    ['Cost', 'Pay per token', 'Pay for hardware and power'],
    ['Work', 'Almost none', 'Setup, updates, scaling and security are yours']])}
''', kw=['open weight', 'open source AI definition', 'Llama', 'Qwen', 'Mistral', 'Gemma', 'DeepSeek', 'Phi', 'gpt-oss', 'licence', 'Apache 2.0', 'MIT'])

K.lesson('quant', 'Quantization: making models smaller', f'''
{talk('A model with 8 billion weights stored at 16 bits needs about 16 gigabytes, more than most laptops have for a GPU. Quantization stores each weight with fewer bits, such as 8 or 4, by rounding to a small set of levels with a shared scale. A 4 bit model is about a quarter of the size, and usually loses only a little quality. Several formats exist. GGUF is the file format of llama.cpp and Ollama, with types such as Q4_K_M and Q8_0. GPTQ and AWQ are popular 4 bit methods for GPUs, and bitsandbytes does on the fly quantization in Transformers. Use the animation to see whether a model fits your GPU.')}
{viz('gaquant')}
{run('quant')}
{run('mem')}
{eq('memory &asymp; parameters &times; bits / 8 &times; 1.2')}
{note('Quantization makes the model smaller and faster but a little less accurate. Very low bits, such as 2 or 3, can hurt quality a lot, especially for small models. Test on your own task.', 'tip')}
''', kw=['quantization', 'GGUF', 'Q4_K_M', 'GPTQ', 'AWQ', 'bitsandbytes', '4 bit', '8 bit', 'memory estimate'])

K.lesson('run', 'Run a model on your own computer', f'''
{talk('The easiest way to start is Ollama. Install it, type one command, and it downloads a quantized model and starts chatting. It also runs a small web server on your computer at port 11434, so your own programs can call the model, and a Python library makes that one function call. LM Studio does the same with a friendly window, and llama.cpp is the fast engine underneath many of these tools. On a Mac with Apple silicon, the GPU shares the main memory, so a 16 gigabyte Mac can run models that a 16 gigabyte laptop GPU could not. On a plain CPU, small models still work, only slower. Speed depends mostly on memory bandwidth, because every new token reads all the weights once.')}
{setup('Ollama on Windows, macOS or Linux', [
    ['Install', 'Download from ollama.com, or on Linux run the install script shown on the site.'],
    ['First chat', '<code>ollama run llama3.2</code> downloads a 3B model of about 2 GB and opens a chat. Type /bye to leave.'],
    ['More models', '<code>ollama pull qwen3:8b</code>, then <code>ollama list</code> to see what you have.'],
    ['From Python', '<code>pip install ollama</code>, then run the program below while Ollama is running.'],
    ['LM Studio', 'Prefer windows and buttons: install LM Studio, search a model, download a GGUF file and chat.']])}
{api('local_chat.py', OLLAMA, {1: 'The Ollama Python library talks to the local server.', 3: 'chat sends messages, like a cloud API.', 4: 'Any model you have pulled.', 7: 'The answer text.'})}
{api('chat.sh', CURL, {1: 'The same call over plain HTTP to port 11434.', 4: 'Ask for one complete answer instead of a stream.'}, lang='bash')}
{api('hf_chat.py', HF, {3: 'Downloads the model from the Hugging Face Hub the first time.', 5: 'Messages in, generated chat out.', 6: 'The last message is the model’s reply.'})}
{run('speed')}
''', kw=['Ollama', 'ollama run', 'LM Studio', 'llama.cpp', 'local LLM', 'port 11434', 'Hugging Face pipeline', 'Apple silicon', 'memory bandwidth', 'tokens per second'])

K.lesson('choose', 'Choosing an open model', f'''
{talk('Pick the smallest model that does your task well. Start with what fits your hardware, then test two or three candidates on your own examples, not only on public leaderboards, which can be gamed. Look at the languages the model was trained on: for Hindi, Tamil or Bengali, check models and teams that focus on Indian languages, such as AI4Bharat and Sarvam AI. Check the context length, whether it supports tool calling, and the licence. Mixture of experts models such as Mixtral or gpt-oss-120b have many weights but use only some for each token, so they run faster than their size suggests but still need memory for all weights.')}
{steps('A quick model pick', [
    'Set your hardware limit: GPU or Mac memory.',
    'Shortlist 2 or 3 models that fit at 4 or 8 bit.',
    'Check the licence and the languages.',
    'Run 30 of your real tasks on each and score them.',
    'Measure speed in tokens per second on your machine.',
    'Pick the smallest model that passes.'])}
{lab('Local model bake off', 'Install Ollama and pull three small models, for example llama3.2, qwen3:4b and gemma3:4b. Write ten questions from your own studies, including two in an Indian language you know. Ask each model, score the answers from 0 to 2, and time each answer. Write which model you would keep and why.')}
''', kw=['choosing a model', 'leaderboards', 'Indian languages', 'AI4Bharat', 'Sarvam AI', 'mixture of experts', 'context length'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a model with Ollama and chats offline. A student calls a local model from Python and estimates memory. A professional picks models by licence, language and tests, chooses quantization, and serves them for a team. An expert runs open models at scale with vLLM, fine tunes and quantizes them, and decides when open beats API.')}
{ladder(
    '<p>Open weight models run on your own computer. Ollama makes it one command.</p>',
    '<p>Memory = parameters &times; bits / 8, plus extra. Call local models from Python or HTTP.</p>',
    '<p>Licences, GGUF, GPTQ and AWQ, bandwidth limits, model selection on your own tests.</p>',
    '<p>Serving with vLLM, fine tuned and quantized fleets, total cost against APIs.</p>')}
{grow('Run a local model.', 'Choose and size models.', 'Run open models for an organisation.')}
{see('genai', 'ga-serve', 'Serving at scale', 'Production 2.2 covers vLLM, batching and GPU serving for many users.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Open weight</b>: download and run the weights. Not always open source. Licences differ: Apache 2.0, MIT, or custom.',
    '<b>Quantization</b>: fewer bits per weight. Memory &asymp; parameters &times; bits / 8 &times; 1.2. GGUF, GPTQ, AWQ, bitsandbytes.',
    '<b>Run</b>: ollama run, LM Studio, llama.cpp, Transformers pipeline. Local API on port 11434.',
    '<b>Speed</b>: tokens per second &asymp; memory bandwidth / model size.',
    '<b>Choose</b>: fits hardware, licence, languages, your own tests, smallest that passes.'],
    'Tune 2.2: models that see, hear and create images.')}
{files('Two tasks: quantize weights and check whether a model fits.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An open weight model is one where', ['You can only chat on a website', 'You can download the trained weights and run them yourself', 'There are no weights', 'It is always free of rules'], 1, 'Download.', 'Licences still apply.')
K.quiz('e', 'Which tool runs a local model with one command?', ['Ollama', 'A spreadsheet', 'A PDF reader', 'None'], 0, 'ollama run.', 'LM Studio and llama.cpp are other options.')
K.quiz('e', 'Quantization means', ['Adding more weights', 'Storing weights with fewer bits', 'Deleting the model', 'Training longer'], 1, 'Fewer bits.', 'Smaller and faster, slightly less accurate.')
K.quiz('m', 'An 8B model at 4 bits needs about how many GB for its weights?', ['32', '16', '4', '1'], 2, '8 &times; 0.5.', 'Plus some extra for the KV cache.')
K.quiz('m', 'What is GGUF?', ['A GPU brand', 'The model file format used by llama.cpp and Ollama', 'A licence', 'A benchmark'], 1, 'File format.', 'With types such as Q4_K_M.')
K.quiz('m', 'What mostly limits tokens per second on a local machine?', ['Screen size', 'Memory bandwidth', 'Keyboard speed', 'Disk colour'], 1, 'Reading weights.', 'Each token reads all weights once.')
K.quiz('m', 'Open weight models are always open source by the OSI definition.', ['True', 'False'], 1, 'Not always.', 'OSI also asks for data information and code.')
K.quiz('h', 'Why can a 16 GB Mac run bigger models than a laptop with a 16 GB GPU plus less shared memory?', ['Macs are magic', 'Apple silicon shares main memory with the GPU', 'Macs use no memory', 'They cannot'], 1, 'Unified memory.', 'The GPU can use most of the system memory.')
K.quiz('h', 'A mixture of experts model', ['Uses all weights for every token', 'Uses only some experts per token, but all weights must still fit in memory', 'Needs no memory', 'Is always small'], 1, 'Sparse use.', 'Faster than its size, not smaller.')
K.quiz('h', 'Which licence is used by gpt-oss and Qwen3?', ['Apache 2.0', 'No licence', 'GPL only', 'Proprietary only'], 0, 'Permissive.', 'Always read the model card.')
K.quiz('x', 'Interview: a hospital wants a chatbot that never sends patient data outside. What do you propose?', ['A public API without checks', 'An open weight model served inside the hospital network, quantized to fit their GPUs, tested on their tasks, with access control and logging', 'No chatbot ever', 'A bigger prompt'], 1, 'Keep data inside.', 'Open weights make on premises serving possible.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A 3 billion parameter model at 16 bits. GB for the weights?', '6', 'Parameters times 2 bytes.', ['16 bits = 2 bytes.', '3 &times; 2.', eq('6 GB')], check=6)
K.calc('e', 'The same model at 4 bits?', '1.5', 'Half a byte each.', ['4 bits = 0.5 bytes.', '3 &times; 0.5.', eq('1.5 GB')], check=1.5)
K.calc('m', 'A 14B model at 4 bits plus 20 percent extra. Total GB?', '8.4', 'Weights then extra.', ['14 &times; 0.5 = 7 GB.', '&times; 1.2.', eq('8.4 GB')], check=8.4)
K.calc('m', 'With 8 bit symmetric quantization, the largest weight is 0.91. Scale = 0.91 / 127. Stored value for 0.33? Round to a whole number.', '46', 'Weight over scale.', ['Scale = 0.007165.', '0.33 / 0.007165 = 46.06.', eq('46')], check=46)
K.calc('h', 'A Mac reads memory at 150 GB per second. An 8B model at 4 bits is about 4.1 GB. Best case tokens per second? Round to a whole number.', '37', 'Bandwidth over size.', ['Each token reads 4.1 GB.', '150 / 4.1 = 36.6.', eq('about 37 tokens per second')], check=37)
K.calc('h', 'An API costs 0.5 dollars per million tokens. A team uses 600 million tokens a month. A local GPU server costs 2,400 dollars a year to run. Yearly API cost minus server cost?', '1200', 'Yearly API cost first.', ['Monthly: 600 &times; 0.5 = 300 dollars.', 'Yearly: 300 &times; 12 = 3,600.', eq('3,600 &minus; 2,400 = 1,200 dollars')], check=1200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('quantize', 'm', 'Quantize weights',
         '<p>Write <code>quantize(ws, bits)</code>. levels = 2<sup>bits &minus; 1</sup> &minus; 1. scale = the largest absolute weight / levels. Return the list of round(w / scale) for each weight.</p>',
         '''
def quantize(ws, bits):
    # your code here
    pass
''', [('quantize([0.12, -0.53, 0.91, -0.07], 8)', [17, -74, 127, -10]), ('quantize([0.5, -1.0, 0.25], 4)', [4, -7, 2]), ('quantize([2.0, -2.0], 2)', [1, -1])],
         '''
def quantize(ws, bits):
    levels = 2 ** (bits - 1) - 1
    scale = max(abs(w) for w in ws) / levels
    return [round(w / scale) for w in ws]
''', 'Find the scale from the biggest absolute weight first.', '<p>Real formats use one scale per small block of weights, which keeps errors lower.</p>')
K.assign('fits', 'e', 'Does it fit?',
         '<p>Write <code>fits(billions, bits, vram_gb)</code> that returns True if billions &times; bits / 8 &times; 1.2 is at most vram_gb, else False.</p>',
         '''
def fits(billions, bits, vram_gb):
    # your code here
    pass
''', [('fits(8, 4, 8)', True), ('fits(8, 16, 8)', False), ('fits(70, 4, 24)', False), ('fits(3, 8, 4)', True)],
         '''
def fits(billions, bits, vram_gb):
    return billions * bits / 8 * 1.2 <= vram_gb
''', 'One line with the memory formula.', '<p>Long prompts make the KV cache bigger, so leave extra room for them.</p>')

K.must('Open weight', 'Downloadable weights: Llama, Qwen, Mistral, Gemma, DeepSeek, Phi, gpt-oss. Not always open source (OSI 2024). Read the licence.')
K.must('Quantization', 'Fewer bits per weight. Memory &asymp; parameters &times; bits / 8 &times; 1.2. GGUF (llama.cpp, Ollama), GPTQ, AWQ, bitsandbytes.')
K.must('Running', 'ollama run llama3.2, Python ollama.chat, HTTP on port 11434, LM Studio, llama.cpp, Transformers pipeline. Apple silicon shares memory.')
K.must('Speed', 'Tokens per second &asymp; memory bandwidth / model size in bytes. Mixture of experts uses part of the weights per token but needs all in memory.')
K.must('Choosing', 'Fits hardware, licence, languages, your own tests over leaderboards, smallest model that passes.')

T = K.topic(
    slug='ga-local', topic='ga-local', step=(2, 'Open models and many senses', 'ga-t2', 'Running open weight models on your own computer, and models that work with images, sound and video.', 'Fine tuning and open models'),
    title='Open models and running LLMs locally', short='Open and local models', badge='2.1', minutes=50,
    lead='What open weight means, the main model families and licences, quantization and memory, running models with Ollama, LM Studio and Transformers, and how to choose one.',
    desc='open weight models, open source AI, Llama, Qwen, Mistral, Gemma, DeepSeek, Phi, gpt-oss, licences, quantization, GGUF, GPTQ, AWQ, Ollama, LM Studio, llama.cpp, Hugging Face Transformers, memory bandwidth, tokens per second',
    summary='Open weight models, quantization, running LLMs locally and choosing the right one.',
    keywords=['open models', 'Ollama', 'quantization', 'GGUF', 'local LLM'],
    recap='<p>Open weight models let you keep data on your own machine, so size them with the memory formula, read the licence, and test them on your own tasks.</p>',
    added='2026-12-02')
