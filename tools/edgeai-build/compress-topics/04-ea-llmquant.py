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
<h3>A lorry that has to fit into a garage</h3>
<p>A picture network has perhaps 20 megabytes. If it does not become smaller, that is a pity, and the telephone can carry it anyway. A language model with 8 billion parameters has 16 gigabytes in the 16 bit format. This does not fit onto any telephone and hardly onto any laptop. With 4 bits it is under 5, and suddenly it runs on a normal laptop on your desk. So for language models quantising is not a refinement. It decides whether the thing is possible at all.</p>
<p>And as reading speed depends on how many bytes have to be fetched for each word, it also becomes about three to four times faster.</p>
<p>But if one simply rounds a language model to 4 bits, as in the last two chapters, it often begins to talk nonsense. Why these in particular? There are two reasons.</p>
{wwh('LLM quantisation shrinks language model weights, usually to 4 bits, and sometimes activations and the KV cache, with methods built for their outliers and size.',
     'Memory and memory bandwidth decide whether an LLM fits on a device and how many tokens per second it makes. 4 bits gives about four times both, compared with float16.',
     'Quantise in small groups with their own scales, use a little calibration data to decide how to round (GPTQ) or which weights to protect (AWQ), and pack the result in a format such as GGUF.')}
<h3>The first reason: the loud voices</h3>
<p>In 2022 Tim Dettmers and colleagues looked at which numbers flow through such models. Almost all of them are small. But in a few places, always the same ones, there are numbers that are 100 times larger. They called them outlier features. From about 6.7 billion parameters on they appear in every layer.</p>
<p>You know from the chapter on calibration what a single outlier does. The range becomes huge, and all the others fall into the same drawer. Cutting off does not help here, since these loud voices are important. If you cut them off, the model is broken.</p>
<h3>The second reason: many small mistakes</h3>
<p>A language model writes word by word, and each word goes through 32 or more layers. At 4 bits each layer makes a small mistake. The mistake from the first one goes into the second, and so on. And the word that was chosen in the end is then the input for the next word. This is like the game in which children whisper a sentence into each other&rsquo;s ear in a long row.</p>
{table(['Problem', 'What it means', 'Fix'], [
    ['Outlier features', 'A few channels with activations 100 times larger', 'Keep them in float16 (LLM.int8), or move the difficulty into the weights (SmoothQuant)'],
    ['Coarse 4 bit steps', 'Rounding errors add up over many layers', 'Small groups, error correcting rounding (GPTQ), protecting salient weights (AWQ)'],
    ['Huge model, no retraining budget', 'Training a 70B model again is too costly', 'One shot methods with a few hundred calibration samples']])}
<p>The table names the three problems and next to them the medicine. The following lessons go through them one by one. What they all have in common is that nobody has to train the model again. That would cost millions. A few hundred texts and a few hours must be enough.</p>
''', kw=['LLM quantisation', 'outlier features', 'LLM.int8', '4 bit', 'weight only', 'memory bandwidth'])

K.lesson('groups', 'Group wise quantisation', f'''
<h3>Quarrelling only within one room</h3>
<p>Imagine a school class of 256 children, and one of them screams. All 256 cannot hear anything any more. Now divide them among eight rooms with 32 each. The child still screams, but only 31 others suffer. In the other seven rooms it is quiet.</p>
<p>This is the first trick, and it is the most effective one. Instead of one step for the entire row with thousands of weights, each small group of 32, 64 or 128 weights gets one of its own. A large weight spoils only its own group.</p>
{viz('eallmq')}
<p>In the animation there are 16 weights, and one of them is 2.1, while the others are below 0.25. The groups have 4 weights. Look at the steps: 0.0357, 0.3000, 0.0243, 0.0343. Only in the second group is it large. Its integers are 0, 7, 0, −1. So of its three small weights hardly anything is left. In the other three groups there are lively numbers such as −7, 1, −6.</p>
<p>The average error is 0.0146. Now take the second suggestion, one step for all 16. The error is 0.0663, more than four times as large. The third one shows that without an outlier a single step would be perfectly fine too. So the groups are an insurance against outliers.</p>
<h3>What the insurance costs</h3>
<p>Each group has to remember its step, a number with 16 bits. If you divide this among 32 weights, each of them pays half a bit.</p>
{fx('Bits per weight with group scales', 'bpw = b + ' + frac('bits of one scale', 'group size'), '4 bit weights, a 16 bit scale per 32 weights: 4 + 0.5 = 4.5.', key=True)}
<p>4 + 16 ÷ 32 = 4.5. With groups of 128 it is 4.125. With groups of 4, as in the animation, it is 8, and then you could have taken 8 bits from the beginning. So the groups must not be too small.</p>
{run('group')}
<p>The program shows the trade. With 256 the mean error is 0.0125 for 4.06 bits. With 32 it is 0.0039 for 4.5 bits. So for 11 per cent more space you get an error that is only a third. There is hardly a better offer in this whole subject.</p>
<p>Even the steps themselves can be quantised. In the K formats of llama.cpp eight groups with 32 weights each form a block of 256. The block has one exact number, and the eight steps are written down as small whole numbers in relation to it. So one saves at the saving.</p>
''', kw=['group wise quantisation', 'group size', 'block scale', 'bits per weight', 'Q4_0', 'K quants', 'super block'])

K.lesson('gptq', 'GPTQ: rounding that corrects its own errors', f'''
<h3>Making up for a mistake at once</h3>
<p>You are sharing out a bill of 100 among three friends, in whole coins. The first should pay 33.33. You say 33. A clumsy person does the same with all three, 33 + 33 + 33 = 99, and one coin is missing. A clever one remembers the 0.33 that is missing after the first and adds it to the next: 33.66 becomes 34. Now the sum is right, although each single number was rounded.</p>
<p>This is exactly the idea of GPTQ. It rounds the weights of a layer column by column. After each column it asks: how large is the mistake that I have just made, and how can the columns that have not been rounded yet make up for it? Those are changed a little before they are rounded in their turn.</p>
{steps('How GPTQ processes one layer', [
    'Run about 128 calibration samples to collect the inputs X of this layer.',
    'Compute H = 2 X X<sup>T</sup>, which says how input dimensions move together.',
    'Quantise the first column of weights to the 4 bit grid.',
    'Spread its rounding error onto the remaining columns, weighted using the inverse of H, so the layer output barely changes.',
    'Repeat column by column, in blocks for speed.',
    'Move on to the next layer, using the quantised layers so far.'])}
<p>Step two needs an explanation. When can one weight make up for another? Only if their inputs behave similarly. If input 5 and input 9 are always large at the same time, then a mistake in weight 5 can be corrected in weight 9. If they have nothing to do with each other, it is not possible. In order to know this you let about 128 texts run through and write down which inputs move together. This table is called the Hessian, H. It is large but it is only needed once.</p>
<h3>A small example with numbers</h3>
<p>Two weights, 0.4 and 0.4, both inputs are always 1. The output is 0.8. The grid has steps of 1. Rounded in the ordinary way: 0 and 0, output 0, error 0.8. With GPTQ: the first becomes 0. The error of 0.4 is pushed onto the second: 0.8. Rounded this is 1. Output 1, error only 0.2.</p>
<p>And if the inputs had nothing to do with each other? Then nothing would be pushed, and it would be the same as ordinary rounding. So the method never does any harm, and it helps where there is something to help with.</p>
<p>In this way the authors processed models with 175 billion parameters in about four hours on one graphics card. Before that people had thought that one would have to train again for weeks.</p>
{note('GPTQ needs calibration data, but no labels and no training. It is often called one shot quantisation.', 'tip')}
<p>&ldquo;No labels&rdquo; means that nobody has to say what the right answer to these 128 texts would be. You only watch how the numbers flow. So any texts will do that resemble your real ones. If your model is to write Hindi, take Hindi texts and not only English ones. This is often forgotten, and then the model is good in English and strangely bad in the language that you need.</p>
''', kw=['GPTQ', 'Hessian', 'second order', 'error compensation', 'Optimal Brain Quantization', 'one shot', 'calibration'])

K.lesson('awq', 'AWQ and SmoothQuant: protect what matters', f'''
<h3>Giving the soloist a better microphone</h3>
<p>An orchestra has 100 musicians. One plays the solo. If you have only a few good microphones, you do not give them out at random. The soloist gets the best one.</p>
<p>In a language model about one per cent of the weights are soloists. You recognise them not by their own size but by what comes in: they are multiplied by the large inputs, the loud voices from the first lesson. A rounding error in such a weight is multiplied by 100. The same error in another is hardly noticed.</p>
<p>The first idea would be to store these weights with 16 bits. This works, but the chip does not like it if there are weights of two kinds in one row.</p>
{fx('The scaling trick', 'y = (x / s) &middot; (s &middot; W)', 'Same output. Choose s so that the hard part becomes easy to quantise.', key=True)}
<p>AWQ solves this with a trick from school. If you make one factor twice as large and the other half as large, the product stays the same. 0.13 × 100 is the same as 0.26 × 50. Now look at what happens when rounding to steps of 0.1. 0.13 becomes 0.1, the product is 10 instead of 13. But 0.26 becomes 0.3, times 50 is 15. That is closer. With a factor of 4: 0.52 becomes 0.5, times 25 is 12.5. Almost right. By making the weight larger before rounding, the rounding error becomes smaller in proportion.</p>
<p>So AWQ looks for a factor for each channel, large for the soloists and near 1 for the rest. The inputs are divided by the same factor. Usually one can put this into the layer before it, so that it costs nothing at all while running.</p>
{run('awq')}
<p>The output error falls from 0.0059 to 0.0020, so to a third. And that at the same 4 bits, without one single additional byte.</p>
<h3>The same trick the other way round</h3>
<p>SmoothQuant from the same group uses this too, but for a different purpose. It makes the loud inputs quieter and the weights louder in exchange. Then the inputs can be stored with 8 bits as well, and the chip can calculate completely in whole numbers. It moves the difficulty to the place where it is easier to bear.</p>
{tradeoff([
    ['GPTQ', 'Strong 3 and 4 bit results, widely supported on GPUs', 'Calibration takes longer, can overfit the calibration set'],
    ['AWQ', 'Fast, robust, good on edge GPUs and phones', 'Weight only'],
    ['SmoothQuant (W8A8)', 'Both weights and activations int8, so integer maths', '8 bits, not 4'],
    ['GGUF K quants (llama.cpp)', 'No calibration needed, runs on CPUs and laptops everywhere', 'Without an importance matrix, a little worse at very low bits']])}
<p>If you do not know which one to take: on a laptop or a processor GGUF, because it runs everywhere. On a graphics card or a telephone AWQ or GPTQ. In quality they are so close to each other that your own test decides and not the name.</p>
''', kw=['AWQ', 'activation aware', 'salient weights', 'SmoothQuant', 'W8A8', 'scaling', 'MLSys 2024'])

K.lesson('gguf', 'GGUF and the llama.cpp formats', f'''
<h3>What the strange names mean</h3>
<p>If you want to download a model for Ollama or LM Studio, you see a list of files: Q4_K_M, Q5_K_S, IQ3_XS. It looks like codes from a car workshop. You can read it now.</p>
<p>GGUF is the format of the file. Everything is in it: the weights, the vocabulary, the settings. So you need only one file. The number after the Q says how many bits a weight has roughly. K stands for the blocks of 256 from the second lesson. S, M and L stand for small, medium and large. The difference is how many of the sensitive layers get more bits. In Q4_K_M most have 4 bits, and a few important ones have 6.</p>
{run('bpw')}
<p>The program calculates the size for a model with 8.03 billion parameters. Take the line Q4_K_M: 4.89 bits. 8.03 billion × 4.89 ÷ 8 = 4.9 billion bytes, and divided by 1,073,741,824 this is 4.57 GiB. Why is it almost 5 and not 4 bits? Because the steps of the groups and the better layers count as well. If you have to calculate quickly, take 0.6 bytes per parameter for Q4_K_M. With 3 billion parameters that is about 1.8 gigabytes.</p>
<h3>Which one should you take</h3>
<p>Think of it in this way. From 16 to 8 bits you save half, and nobody notices any difference. From 8 to 5 or 6 you hardly notice anything. At 4, with K_M, there is a small loss that one can measure and seldom sees. Below that it goes downhill quickly. With 2 bits the model still writes fluently, but it makes mistakes that it did not make before.</p>
<p>And one comparison that surprises many: with 4 gigabytes of space, is it better to have a large model with 2 bits or a smaller one with 4? Nearly always the smaller one with 4. A clever person who is very tired is worse at arithmetic than an average one who has slept.</p>
{setup('quantising a model to GGUF with llama.cpp', [
    ('Get llama.cpp.', '<code>git clone https://github.com/ggml-org/llama.cpp</code>, then build it with CMake as its README says, or install a release.'),
    ('Convert.', '<code>python convert_hf_to_gguf.py path/to/hf-model --outtype f16 --outfile model-f16.gguf</code>.'),
    ('Optional importance matrix.', '<code>llama-imatrix -m model-f16.gguf -f calibration.txt -o imatrix.dat</code>.'),
    ('Quantise.', '<code>llama-quantize --imatrix imatrix.dat model-f16.gguf model-Q4_K_M.gguf Q4_K_M</code>.'),
    ('Check quality.', '<code>llama-perplexity -m model-Q4_K_M.gguf -f test.txt</code> and compare with the f16 file.')])}
<p>Go through the five steps once with a small model. You will need about half an hour for this, and most of it is waiting. Step three is worthwhile if you go below 4 bits. In the importance matrix it says which weights are used particularly strongly, the soloists again. Step five measures the perplexity: how surprised is the model by a real text? Smaller is better. If it rises from 8.0 to 8.2, all is well. If it rises to 12, something has gone wrong.</p>
{gotcha('Comparing quantised models only by file size. Always measure quality on your own prompts or with perplexity on the same text. Two Q4 files from different tools can differ noticeably.')}
''', kw=['GGUF', 'llama.cpp', 'Q4_K_M', 'Q8_0', 'IQ quants', 'importance matrix', 'perplexity', 'Ollama'])

K.lesson('beyond', 'KV cache, NF4 and new formats', f'''
<h3>The notebook becomes thicker than the book</h3>
<p>So far we have shrunk the weights. While chatting a second thing grows, the KV cache. With long conversations it can become larger than the model itself. A model with 8 billion parameters and room for 32,000 tokens needs about 4 gigabytes for it at 16 bits, almost as much as its weights at 4 bits.</p>
<p>So one does the same with it. With 8 bits it is half, and you notice nothing. With 4 bits it is a quarter, and on long texts it can happen that the model remembers details from the beginning less exactly. Try it out with a question about the first page.</p>
<h3>Drawers where they are needed</h3>
<p>The 16 drawers of int4 are at equal distances from each other. But the weights are not: most of them lie near zero, and only a few far out. That is as if a shop had 16 shelves of the same size, one for bread, which everybody wants, and one for candles, which two people a year buy.</p>
<p>NF4 arranges the drawers in such a way that each is about equally full: many narrow ones near zero, few wide ones outside. It became known through QLoRA, a method for further training large models on a single graphics card.</p>
<p>Others make the drawers from tiny floating point numbers. With MXFP4, 32 weights share one common size, and each has 4 bits for the rest. The advantage is that newer graphics cards can calculate with it directly.</p>
{table(['Format', 'Idea', 'Where'], [
    ['NF4', '16 levels placed for bell shaped weights', 'QLoRA fine tuning, bitsandbytes'],
    ['MXFP4', 'Tiny 4 bit floats, 32 share an 8 bit power of two scale', 'gpt-oss, newer GPUs'],
    ['int8 or int4 KV cache', 'Store past keys and values in fewer bits', 'llama.cpp, vLLM, phone runtimes'],
    ['int4 weights, float16 activations (W4A16)', 'The phone and laptop default', 'LiteRT-LM, ExecuTorch, MLC, llama.cpp']])}
<p>For telephones nothing of this is really necessary today. There the last line of the table is the normal case: weights with 4 bits, activations with 16. The weights are what has to be carried, so they are made small. The activations are few, so they may remain exact. If you remember only one recipe from this chapter, then this one.</p>
{see('genai', 'ga-lora', 'LoRA, QLoRA and efficient fine tuning', 'The Generative AI subject shows QLoRA training on top of NF4 weights.')}
''', kw=['KV cache quantisation', 'NF4', 'QLoRA', 'MXFP4', 'NVFP4', 'microscaling', 'gpt-oss', 'W4A16'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Big chat models are squeezed to 4 bits so they fit on laptops and phones.</p>',
    '<p>Group scales, bits per weight, outlier features, Q4_K_M versus Q8_0.</p>',
    '<p>GPTQ versus AWQ versus GGUF with an importance matrix, perplexity checks, KV cache quantisation.</p>',
    '<p>Hessian based rounding, rotation methods that remove outliers, MX formats and low bit kernels.</p>')}
{grow('Run a 4 bit model.', 'Choose and verify a method.', 'Invent new ones.')}
{deep('rotations remove outliers', '<p>Methods such as QuaRot and SpinQuant (2024) multiply weights and activations by a random looking rotation matrix and its inverse. The output does not change, but the outliers get spread over all dimensions, so every channel becomes easy to quantise and even 4 bit activations work.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;4 bits are 4 bits.&rdquo; Two files with 4 bits can be of very different quality, depending on how large the groups are, whether the soloists were protected and with which texts the calibration was done. So do not compare names. Give both the same 50 questions.</p>
''', kw=['beginner', 'expert', 'QuaRot', 'SpinQuant', 'rotation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Work out for yourself: a model with 4 billion parameters, 4 bits per weight, a step with 16 bits for every 64 weights. Bits per weight: 4 + 16 ÷ 64 = 4.25. Size: 4 billion × 4.25 ÷ 8 = 2.125 billion bytes. Then look up a real model of this size and compare the size of the Q4 file. You will be close to it, and the difference is explained by the better layers.</p>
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
