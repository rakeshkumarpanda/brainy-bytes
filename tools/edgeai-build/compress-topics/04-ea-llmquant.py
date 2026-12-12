# Compression 2.1: quantising large language models. Checked against Dettmers et al., "LLM.int8()" (2022: outlier
# features from about 6.7B parameters, mixed int8 and float16 decomposition), Frantar et al., GPTQ (ICLR 2023: second
# order, one layer at a time, 175B models in about 4 GPU hours), Xiao et al., SmoothQuant (ICML 2023: moving the
# difficulty from activations to weights for W8A8), Lin et al., AWQ (MLSys 2024 best paper: protect about 1 percent of
# salient channels found from activations by scaling), Dettmers et al., QLoRA (2023, NF4 and double quantisation), the
# llama.cpp quantize README (bits per weight for Llama 3.1 8B: Q2_K 3.16, Q3_K_M 4.00, Q4_K_M 4.89, Q5_K_M 5.70,
# Q6_K 6.56, Q8_0 8.50, IQ4_XS 4.46), the Hugging Face GGUF docs, the OCP Microscaling (MX) spec (MXFP4: blocks of 32
# with a shared 8 bit power of two scale) and OpenAI's gpt-oss release (August 2025, MoE weights in MXFP4).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup

chapter('ea-llmquant')
K = Kit()

K.code('group', r'''
# Group wise int4 quantisation: one scale per group of weights. Smaller groups fence off outliers.
import numpy as np

rng = np.random.default_rng(0)
w = rng.normal(0, 0.02, 256)
w[[17, 140]] = [0.35, -0.30]                           # two outlier weights, as LLMs often have

def int4_groups(w, g):
    out = np.empty_like(w)
    for i in range(0, len(w), g):
        blk = w[i:i + g]
        s = np.abs(blk).max() / 7                      # symmetric 4 bit: levels -7 to 7
        out[i:i + g] = np.clip(np.round(blk / s), -7, 7) * s
    return out

for g in (256, 128, 64, 32):
    err = np.abs(w - int4_groups(w, g)).mean()
    bpw = 4 + 16 / g                                   # a float16 scale per group costs extra bits
    print(f"group {g:3d}: mean error {err:.5f}   bits per weight {bpw:.3f}")
''')

K.code('bpw', r'''
# File size of an 8 billion parameter model in common GGUF types (bits per weight from the llama.cpp README)
bpw = {"F16": 16.0, "Q8_0": 8.50, "Q6_K": 6.56, "Q5_K_M": 5.70, "Q4_K_M": 4.89, "IQ4_XS": 4.46, "Q3_K_M": 4.00, "Q2_K": 3.16}
params = 8.03e9
for name, b in bpw.items():
    gib = params * b / 8 / 2 ** 30
    print(f"{name:7s} {b:5.2f} bits per weight  ->  {gib:5.2f} GiB")
''')

K.code('awq', r'''
# The AWQ idea: scale up the few weight columns that meet large activations, so rounding hurts them less
import numpy as np

rng = np.random.default_rng(2)
W = rng.normal(0, 0.05, size=(8, 16))
x = rng.normal(0, 1, size=(500, 16))
x[:, 3] *= 20                                          # channel 3 carries large activations: its weights are salient

def q4(M):                                             # int4 per output row (per channel)
    s = np.abs(M).max(axis=1, keepdims=True) / 7
    return np.clip(np.round(M / s), -7, 7) * s

def err(Wq): return float(((x @ W.T - x @ Wq.T) ** 2).mean())

scale = np.ones(16); scale[3] = 4.0                    # AWQ searches this per channel scale from activation sizes
W_awq = q4(W * scale) / scale                          # scale weights up before rounding, divide back after
print("plain int4 output error:", round(err(q4(W)), 6))
print("AWQ style  output error:", round(err(W_awq), 6))
''')

K.lesson('why', 'Why language models need special care', f'''
{talk('Language models are big, so quantising them matters most. An 8 billion parameter model is 16 gigabytes in float16, too big for most laptops and every phone. At 4 bits it is under 5 gigabytes. But plain rounding to 4 bits hurts language models more than vision models, for two reasons. First, in 2022 Tim Dettmers and colleagues found that from about 6.7 billion parameters, a few hidden dimensions carry huge activation values, called outlier features, which ruin activation quantisation. Second, at 4 bits each step is so coarse that small errors pile up over dozens of layers. So the field invented methods that are smarter than plain rounding, without retraining the whole model.')}
{wwh('LLM quantisation shrinks language model weights, usually to 4 bits, and sometimes activations and the KV cache, with methods built for their outliers and size.',
     'Memory and memory bandwidth decide whether an LLM fits on a device and how many tokens per second it makes. 4 bits gives about four times both, compared with float16.',
     'Quantise in small groups with their own scales, use a little calibration data to decide how to round (GPTQ) or which weights to protect (AWQ), and pack the result in a format such as GGUF.')}
{table(['Problem', 'What it means', 'Fix'], [
    ['Outlier features', 'A few channels with activations 100 times larger', 'Keep them in float16 (LLM.int8), or move the difficulty into the weights (SmoothQuant)'],
    ['Coarse 4 bit steps', 'Rounding errors add up over many layers', 'Small groups, error correcting rounding (GPTQ), protecting salient weights (AWQ)'],
    ['Huge model, no retraining budget', 'Training a 70B model again is too costly', 'One shot methods with a few hundred calibration samples']])}
''', kw=['LLM quantisation', 'outlier features', 'LLM.int8', '4 bit', 'weight only', 'memory bandwidth'])

K.lesson('groups', 'Group wise quantisation', f'''
{talk('The first trick is simple. Instead of one scale for a whole row of thousands of weights, use one scale for every small group, for example 32, 64 or 128 weights. An outlier then only spoils its own small group. The price is a few extra bits for the scales: a float16 scale shared by 32 weights adds half a bit per weight, so 4 bit weights become 4.5 bits per weight. That is exactly the old Q4_0 format in llama.cpp. The newer K quants go further with super blocks of 256 weights, where the small group scales are themselves quantised.')}
{fx('Bits per weight with group scales', 'bpw = b + ' + frac('bits of one scale', 'group size'), '4 bit weights, a 16 bit scale per 32 weights: 4 + 0.5 = 4.5.', key=True)}
{viz('eallmq')}
{run('group')}
''', kw=['group wise quantisation', 'group size', 'block scale', 'bits per weight', 'Q4_0', 'K quants', 'super block'])

K.lesson('gptq', 'GPTQ: rounding that corrects its own errors', f'''
{talk('GPTQ, by Elias Frantar and colleagues, published at ICLR 2023, quantises one layer at a time. Inside a layer it quantises the weights one column at a time, and after each column it adjusts the columns not yet quantised to cancel the error it just made. Which adjustment is best depends on how the inputs to the layer are correlated, which GPTQ measures from a small calibration set using a second order quantity called the Hessian. The authors quantised 175 billion parameter models to 3 or 4 bits in about four GPU hours. GPTQ files are common on Hugging Face for GPU inference.')}
{steps('How GPTQ processes one layer', [
    'Run about 128 calibration samples to collect the inputs X of this layer.',
    'Compute H = 2 X X<sup>T</sup>, which says how input dimensions move together.',
    'Quantise the first column of weights to the 4 bit grid.',
    'Spread its rounding error onto the remaining columns, weighted using the inverse of H, so the layer output barely changes.',
    'Repeat column by column, in blocks for speed.',
    'Move on to the next layer, using the quantised layers so far.'])}
{note('GPTQ needs calibration data, but no labels and no training. It is often called one shot quantisation.', 'tip')}
''', kw=['GPTQ', 'Hessian', 'second order', 'error compensation', 'Optimal Brain Quantization', 'one shot', 'calibration'])

K.lesson('awq', 'AWQ and SmoothQuant: protect what matters', f'''
{talk('AWQ, activation aware weight quantisation, from Ji Lin, Song Han and colleagues at MIT, won the best paper award at MLSys 2024. They noticed that about one percent of weight channels matter far more than the rest: the ones that meet large activations. Keeping those in float16 would work but is awkward for hardware. Instead AWQ multiplies those weight channels by a scale before quantising, and divides the matching activations by the same scale, which changes nothing mathematically but makes the important weights round more precisely. SmoothQuant, from the same lab in 2023, uses the same scaling trick in the other direction, to make activations easier to quantise so both weights and activations can be int8.')}
{fx('The scaling trick', 'y = (x / s) &middot; (s &middot; W)', 'Same output. Choose s so that the hard part becomes easy to quantise.', key=True)}
{run('awq')}
{tradeoff([
    ['GPTQ', 'Strong 3 and 4 bit results, widely supported on GPUs', 'Calibration takes longer, can overfit the calibration set'],
    ['AWQ', 'Fast, robust, good on edge GPUs and phones', 'Weight only'],
    ['SmoothQuant (W8A8)', 'Both weights and activations int8, so integer maths', '8 bits, not 4'],
    ['GGUF K quants (llama.cpp)', 'No calibration needed, runs on CPUs and laptops everywhere', 'Without an importance matrix, a little worse at very low bits']])}
''', kw=['AWQ', 'activation aware', 'salient weights', 'SmoothQuant', 'W8A8', 'scaling', 'MLSys 2024'])

K.lesson('gguf', 'GGUF and the llama.cpp formats', f'''
{talk('If you have run a model with Ollama or LM Studio, you have used GGUF. It is the single file format of llama.cpp: weights, tokenizer and settings in one file. Its names tell you the method. Q8_0 is 8 bits with one scale per block of 32. Q4_K_M is a 4 bit K quant, medium, where the most sensitive tensors get more bits. IQ types use smarter codebooks for 1 to 4 bits. An importance matrix, made from calibration text, can guide any of them. For an 8 billion parameter Llama 3.1, Q4_K_M uses about 4.89 bits per weight, so the file is around 4.6 GiB. Q4_K_M is the usual sweet spot. Q5_K_M and Q6_K are safer if memory allows. Below about 3.5 bits per weight, quality falls quickly.')}
{run('bpw')}
{setup('quantising a model to GGUF with llama.cpp', [
    ('Get llama.cpp.', '<code>git clone https://github.com/ggml-org/llama.cpp</code>, then build it with CMake as its README says, or install a release.'),
    ('Convert.', '<code>python convert_hf_to_gguf.py path/to/hf-model --outtype f16 --outfile model-f16.gguf</code>.'),
    ('Optional importance matrix.', '<code>llama-imatrix -m model-f16.gguf -f calibration.txt -o imatrix.dat</code>.'),
    ('Quantise.', '<code>llama-quantize --imatrix imatrix.dat model-f16.gguf model-Q4_K_M.gguf Q4_K_M</code>.'),
    ('Check quality.', '<code>llama-perplexity -m model-Q4_K_M.gguf -f test.txt</code> and compare with the f16 file.')])}
{gotcha('Comparing quantised models only by file size. Always measure quality on your own prompts or with perplexity on the same text. Two Q4 files from different tools can differ noticeably.')}
''', kw=['GGUF', 'llama.cpp', 'Q4_K_M', 'Q8_0', 'IQ quants', 'importance matrix', 'perplexity', 'Ollama'])

K.lesson('beyond', 'KV cache, NF4 and new formats', f'''
{talk('Weights are not the only thing to shrink. For long chats the KV cache can grow larger than the weights, so runtimes can store it in 8 or 4 bits too. QLoRA, in 2023, introduced NF4, a 4 bit format whose levels follow a bell curve, because trained weights are bell shaped. Hardware is adding small float formats with shared block scales: the Open Compute Project’s microscaling formats, such as MXFP4, where 32 numbers share one power of two scale, and NVIDIA’s NVFP4. OpenAI’s gpt-oss models in August 2025 shipped most weights in MXFP4. On phones, int4 weights with float16 or int8 activations remain the most common recipe.')}
{table(['Format', 'Idea', 'Where'], [
    ['NF4', '16 levels placed for bell shaped weights', 'QLoRA fine tuning, bitsandbytes'],
    ['MXFP4', 'Tiny 4 bit floats, 32 share an 8 bit power of two scale', 'gpt-oss, newer GPUs'],
    ['int8 or int4 KV cache', 'Store past keys and values in fewer bits', 'llama.cpp, vLLM, phone runtimes'],
    ['int4 weights, float16 activations (W4A16)', 'The phone and laptop default', 'LiteRT-LM, ExecuTorch, MLC, llama.cpp']])}
{see('genai', 'ga-lora', 'LoRA, QLoRA and efficient fine tuning', 'The Generative AI subject shows QLoRA training on top of NF4 weights.')}
''', kw=['KV cache quantisation', 'NF4', 'QLoRA', 'MXFP4', 'NVFP4', 'microscaling', 'gpt-oss', 'W4A16'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner downloads a Q4_K_M file and runs it. A student understands groups and bits per weight. A professional chooses between GPTQ, AWQ and GGUF for a device and measures quality. An expert writes quantisation kernels and new methods.')}
{ladder(
    '<p>Big chat models are squeezed to 4 bits so they fit on laptops and phones.</p>',
    '<p>Group scales, bits per weight, outlier features, Q4_K_M versus Q8_0.</p>',
    '<p>GPTQ versus AWQ versus GGUF with an importance matrix, perplexity checks, KV cache quantisation.</p>',
    '<p>Hessian based rounding, rotation methods that remove outliers, MX formats and low bit kernels.</p>')}
{grow('Run a 4 bit model.', 'Choose and verify a method.', 'Invent new ones.')}
{deep('rotations remove outliers', '<p>Methods such as QuaRot and SpinQuant (2024) multiply weights and activations by a random looking rotation matrix and its inverse. The output does not change, but the outliers get spread over all dimensions, so every channel becomes easy to quantise and even 4 bit activations work.</p>')}
''', kw=['beginner', 'expert', 'QuaRot', 'SpinQuant', 'rotation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why special</b>: outlier features from about 6.7B (LLM.int8, 2022) and error build up at 4 bits.',
    '<b>Groups</b>: one scale per 32 to 128 weights. bpw = b + scale bits / group size (Q4_0 = 4.5).',
    '<b>GPTQ</b> (2023): column by column rounding with Hessian error correction. <b>AWQ</b> (2024): scale salient channels. <b>SmoothQuant</b>: W8A8.',
    '<b>GGUF</b>: Q4_K_M about 4.89 bpw, Q8_0 8.5 bpw, importance matrix, check perplexity.',
    '<b>Beyond</b>: KV cache quantisation, NF4, MXFP4 (gpt-oss 2025), W4A16 on phones.'],
    'Compression 2.2: pruning and sparsity.')}
{files('Two tasks: bits per weight with group scales and a GGUF file size.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'An 8B model in float16 is about', ['1 GB', '16 GB', '160 GB', '0.1 GB'], 1, '2 bytes each.', 'Too big for phones.')
K.quiz('e', 'GGUF is', ['A GPU', 'The single file model format of llama.cpp', 'A training method', 'A cloud service'], 1, 'llama.cpp.', 'Weights, tokenizer and settings in one file.')
K.quiz('e', 'Which GGUF type is the usual sweet spot?', ['Q2_K', 'Q4_K_M', 'F32', 'Q1'], 1, 'Medium 4 bit.', 'About 4.89 bpw for an 8B model.')
K.quiz('m', 'Group wise quantisation helps because', ['It adds layers', 'An outlier only spoils the scale of its own small group', 'It removes the KV cache', 'It is 32 bit'], 1, 'Local scales.', 'Costs a few bits for scales.')
K.quiz('m', 'GPTQ after quantising a column', ['Stops', 'Adjusts the remaining columns to cancel the error', 'Retrains everything', 'Deletes it'], 1, 'Error correction.', 'Using the Hessian from calibration data.')
K.quiz('m', 'AWQ protects', ['Random weights', 'Salient weight channels that meet large activations, by scaling them before rounding', 'The tokenizer', 'Only biases'], 1, 'About 1 percent.', 'MLSys 2024 best paper.')
K.quiz('m', 'SmoothQuant mainly enables', ['4 bit weights only', 'int8 weights and int8 activations (W8A8)', 'Float64', 'Pruning'], 1, 'Activations too.', 'Moves difficulty into weights.')
K.quiz('h', 'Outlier features in LLMs were reported to emerge from about', ['10 million parameters', '6.7 billion parameters', '1 trillion', 'Never'], 1, 'LLM.int8 paper.', 'Dettmers et al., 2022.')
K.quiz('h', 'MXFP4 shares one scale across', ['1 number', '32 numbers', 'The whole model', '1,000 numbers'], 1, 'Blocks of 32.', 'A power of two scale.')
K.quiz('h', 'Why might you quantise the KV cache?', ['It is the tokenizer', 'In long chats it can grow larger than the weights', 'To train faster', 'It is required'], 1, 'Long contexts.', 'int8 or int4 KV cache.')
K.quiz('x', 'Interview: ship an 8B assistant on 16 GB laptops with good quality. How do you quantise?', ['F16', 'Try Q4_K_M and Q5_K_M GGUF with an importance matrix from in domain text, and an AWQ int4 build for GPU users, measure perplexity and a task test set against f16, check memory with a long context and KV cache quantisation', 'Q2_K for speed', 'No quantisation'], 1, 'Candidates and measurement.', 'Pick by quality per GB.')

K.calc('e', '4 bit weights with a 16 bit scale per group of 64. Bits per weight?', '4.25', '4 + 16/64.', ['Weights: 4 bits.', 'Scale: 16 / 64 = 0.25 bits each.', eq('4.25 bpw')], check=4.25)
K.calc('e', 'An 8B model at 4.5 bits per weight. How many GB (10<sup>9</sup> bytes)?', '4.5', 'params &times; bpw / 8.', ['8 &times; 10<sup>9</sup> &times; 4.5 = 36 &times; 10<sup>9</sup> bits.', '/ 8 = 4.5 &times; 10<sup>9</sup> bytes.', eq('4.5 GB')], check=4.5)
K.calc('m', 'Q4_K_M at 4.89 bpw for 8.03 billion parameters. GB (10<sup>9</sup> bytes)? (2 decimals)', '4.91', 'params &times; bpw / 8.', ['8.03 &times; 4.89 = 39.27.', '/ 8 = 4.908.', eq('&asymp; 4.91 GB')], check=4.908, tol=0.006)
K.calc('m', 'A laptop reads memory at 100 GB/s. At most tokens per second for that 4.91 GB model? (whole number)', '20', 'Bandwidth over bytes.', ['Each token reads the weights once.', '100 / 4.91 = 20.4.', eq('about 20 tokens per second')], check=20.4, tol=0.5)
K.calc('h', 'Same model in F16 (16 bpw). How many times slower at most, compared with 4.89 bpw? (2 decimals)', '3.27', 'Ratio of bits.', ['16 / 4.89.', 'Bytes per token grow by this factor.', eq('&asymp; 3.27 times')], check=3.272, tol=0.006)
K.calc('h', 'AWQ scales a weight channel by 4 and its activation by 1/4. If x = 8 and w = 0.05, what is the product after scaling?', '0.4', 'Unchanged.', ['x / 4 = 2.', 'w &times; 4 = 0.2.', eq('2 &times; 0.2 = 0.4 = 8 &times; 0.05')], check=0.4)

K.assign('bpw', 'e', 'Bits per weight with group scales',
         '<p>Write <code>bpw(bits, scale_bits, group)</code> returning bits + scale_bits / group, rounded to 3 decimals.</p>',
         '''
def bpw(bits, scale_bits, group):
    # your code here
    pass
''', [('bpw(4, 16, 32)', 4.5), ('bpw(4, 16, 128)', 4.125), ('bpw(8, 16, 32)', 8.5)],
         '''
def bpw(bits, scale_bits, group):
    return round(bits + scale_bits / group, 3)
''', 'One scale is shared by the whole group.', '<p>Q4_0 and Q8_0 in llama.cpp are exactly 4.5 and 8.5 bpw.</p>')
K.assign('ggufsize', 'm', 'Model file size',
         '<p>Write <code>file_gb(params, bpw)</code> returning the size in GB (10<sup>9</sup> bytes) rounded to 2 decimals, and <code>tok_s(gbs, size_gb)</code> returning the most tokens per second, bandwidth divided by size, rounded to 1 decimal.</p>',
         '''
def file_gb(params, bpw):
    # your code here
    pass

def tok_s(gbs, size_gb):
    # your code here
    pass
''', [('file_gb(8.03e9, 4.89)', 4.91), ('file_gb(1.24e9, 8.5)', 1.32), ('tok_s(100, 4.91)', 20.4), ('tok_s(60, 0.75)', 80.0)],
         '''
def file_gb(params, bpw):
    return round(params * bpw / 8 / 1e9, 2)

def tok_s(gbs, size_gb):
    return round(gbs / size_gb, 1)
''', 'Bits to bytes, then divide.', '<p>Real speeds are lower, but this upper bound is a good first guess.</p>')

K.must('Why special', 'Outlier features from about 6.7B (LLM.int8, 2022). 4 bit errors add up over layers. No budget to retrain.')
K.must('Groups', 'One scale per 32 to 128 weights. bpw = b + scale bits / group (Q4_0 4.5, Q8_0 8.5).')
K.must('Methods', 'GPTQ: Hessian based column wise error correction (ICLR 2023). AWQ: scale ~1% salient channels (MLSys 2024). SmoothQuant: W8A8.')
K.must('GGUF', 'llama.cpp format. Q4_K_M about 4.89 bpw (8B: about 4.6 GiB), Q5_K_M, Q6_K, Q8_0. Use an importance matrix and check perplexity.')
K.must('Beyond', 'KV cache int8 or int4, NF4 (QLoRA), MXFP4 (blocks of 32, gpt-oss 2025), W4A16 the phone default.')

T = K.topic(
    slug='ea-llmquant', topic='ea-llmquant', step=(2, 'LLMs, pruning and low rank', 'ea-c2', 'Methods for language models, removing weights and factoring matrices.', 'Compression'),
    title='LLM quantisation: groups, GPTQ, AWQ and GGUF', short='LLM quantisation', badge='2.1', minutes=55,
    lead='Why language models need special quantisation, group wise scales and bits per weight, GPTQ error correcting rounding, AWQ and SmoothQuant scaling, the GGUF formats of llama.cpp with real file sizes, and KV cache, NF4 and MXFP4.',
    desc='LLM quantisation, outlier features, LLM.int8, group wise quantisation, bits per weight, GPTQ, AWQ, SmoothQuant, GGUF, llama.cpp, Q4_K_M, importance matrix, KV cache quantisation, NF4, MXFP4',
    summary='Group scales, GPTQ, AWQ, SmoothQuant and GGUF for language models.',
    keywords=['GPTQ', 'AWQ', 'GGUF', 'Q4_K_M', 'LLM quantisation'],
    recap='<p>Language models go to 4 bits with small groups of scales and smart rounding. Pick GPTQ, AWQ or a GGUF K quant for the device, and always check quality against the 16 bit model.</p>',
    added='2026-12-07')
