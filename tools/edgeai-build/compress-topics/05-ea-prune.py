# Compression 2.2: pruning and sparsity. Checked against LeCun, Denker and Solla, "Optimal Brain Damage" (1989), Han et
# al., "Learning both Weights and Connections for Efficient Neural Networks" (NeurIPS 2015: AlexNet 9 times and VGG-16
# 13 times fewer weights with no accuracy loss), Han, Mao and Dally, "Deep Compression" (ICLR 2016 best paper: pruning,
# quantisation and Huffman coding, AlexNet 240 MB to 6.9 MB, VGG-16 552 MB to 11.3 MB), Li et al., "Pruning Filters for
# Efficient ConvNets" (2017), Frankle and Carbin, "The Lottery Ticket Hypothesis" (ICLR 2019 best paper), NVIDIA's
# Ampere architecture whitepaper (2:4 structured sparsity, up to 2 times math throughput, 2020), Frantar and Alistarh,
# SparseGPT (2023: 50 percent one shot on OPT-175B and BLOOM-176B), Sun et al., Wanda (2023: weight times activation),
# and Muralidharan et al., "Compact Language Models via Pruning and Knowledge Distillation" (NVIDIA Minitron, 2024).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-prune')
K = Kit()

K.code('magnitude', r'''
# Magnitude pruning: set the smallest weights to zero and see how much of the layer's output survives
import numpy as np

rng = np.random.default_rng(0)
W = rng.laplace(0, 0.05, size=(64, 64))            # trained weights are often peaked around 0
x = rng.normal(size=(256, 64))
y = x @ W.T

for sparsity in (0.5, 0.7, 0.9, 0.97):
    cut = np.quantile(np.abs(W), sparsity)
    Wp = np.where(np.abs(W) > cut, W, 0.0)
    rel = np.linalg.norm(y - x @ Wp.T) / np.linalg.norm(y)
    print(f"{sparsity:.0%} of weights removed -> relative output error {rel:.3f}")
''')

K.code('nm', r'''
# 2:4 structured sparsity: in every group of 4 weights keep the 2 largest. Hardware can skip the zeros.
import numpy as np

rng = np.random.default_rng(1)
w = np.round(rng.normal(0, 1, 12), 2)

def prune_2_4(w):
    out = w.copy()
    for i in range(0, len(w), 4):
        grp = np.abs(w[i:i + 4])
        drop = np.argsort(grp)[:2]                   # the 2 smallest in this group
        out[i + drop] = 0.0
    return out

print("weights:", w)
print("2:4    :", prune_2_4(w))
''')

K.code('wanda', r'''
# Wanda for LLMs: score each weight by |weight| x size of its input activation, prune the lowest per output row
import numpy as np

rng = np.random.default_rng(2)
W = rng.normal(0, 0.05, size=(6, 8))
X = rng.normal(0, 1, size=(200, 8))
X[:, 5] *= 10                                         # input feature 5 is large, so its weights matter more
act = np.linalg.norm(X, axis=0)

def prune(score, keep=0.5):
    Wp = W.copy()
    for r in range(W.shape[0]):
        k = int(W.shape[1] * (1 - keep))
        Wp[r, np.argsort(score[r])[:k]] = 0.0
    return Wp

def err(Wp): return float(np.linalg.norm(X @ W.T - X @ Wp.T) / np.linalg.norm(X @ W.T))
print("magnitude only, 50% sparse, error:", round(err(prune(np.abs(W))), 3))
print("Wanda |W| x |X|, 50% sparse, error:", round(err(prune(np.abs(W) * act)), 3))
''')

K.lesson('what', 'What pruning is', f'''
{talk('Your brain prunes itself. A young child has far more connections between neurons than an adult, and the ones that are rarely used fade away. Neural networks can be pruned too. Many trained weights are tiny and barely affect the answer. Pruning sets them to zero, or removes whole neurons, channels or layers. The idea is old: Yann LeCun’s Optimal Brain Damage was published in 1989. In 2015 Song Han and colleagues showed that AlexNet could lose nine out of ten weights, and VGG-16 twelve out of thirteen, with no loss of accuracy after retraining.')}
{wwh('Pruning removes weights, or whole structures such as channels, heads or layers, that contribute little to a trained model’s output.',
     'Fewer weights means a smaller model, and with the right kind of pruning, fewer operations and faster inference.',
     'Score every weight or structure for importance, remove the least important, fine tune to recover, and repeat.')}
{table(['Kind', 'What is removed', 'Speed up on normal hardware'], [
    ['Unstructured', 'Individual weights anywhere', 'Small, unless sparse kernels are used. Mainly saves storage.'],
    ['Semi structured (N:M)', 'N of every M weights, such as 2 of 4', 'Up to 2 times on GPUs with sparse tensor cores (NVIDIA Ampere, 2020)'],
    ['Structured', 'Whole channels, filters, attention heads or layers', 'Yes: the model simply becomes smaller and dense'],
    ['Layer or depth pruning in LLMs', 'Whole transformer blocks', 'Yes, often with distillation afterwards']])}
''', kw=['pruning', 'sparsity', 'Optimal Brain Damage', 'unstructured', 'structured', 'N:M sparsity'])

K.lesson('magnitude', 'Magnitude pruning and fine tuning', f'''
{talk('The simplest score is the size of the weight: small weights are probably unimportant. Magnitude pruning sorts the weights by absolute value and zeroes the smallest ones until a target share, the sparsity, is reached. Pruning a lot in one go hurts accuracy, so the usual method is gradual: prune a little, fine tune to recover, prune a little more. Han’s 2015 work did exactly this, and Zhu and Gupta in 2017 gave a popular schedule that ramps the sparsity up smoothly during training.')}
{fx('Sparsity', 'sparsity = ' + frac('weights equal to zero', 'all weights'), '90 percent sparsity keeps 1 in 10 weights.', key=True)}
{viz('eaprune')}
{run('magnitude')}
{steps('Iterative magnitude pruning', [
    'Train the dense model.',
    'Remove the smallest 20 percent of the remaining weights in each layer.',
    'Fine tune for a short while so the other weights make up for the loss.',
    'Repeat until you reach the target sparsity or accuracy starts to drop.',
    'Store the result in a sparse format, or remove structures to get a smaller dense model.'])}
''', kw=['magnitude pruning', 'sparsity', 'iterative pruning', 'fine tuning', 'gradual pruning', 'schedule'])

K.lesson('structured', 'Structured and 2:4 pruning: getting real speed', f'''
{talk('Here is the catch. A matrix with 90 percent zeros scattered at random is still stored and multiplied as a full matrix by most hardware, so it is not faster. To get real speed you must either remove whole structures, so the remaining model is smaller and still dense, or use a pattern the hardware understands. Structured pruning removes entire filters or channels, for example those with the smallest total weight. NVIDIA’s Ampere GPUs in 2020 added 2:4 sparsity: in every group of four weights, two must be zero, and the tensor cores skip them for up to twice the maths throughput. Some phone and laptop NPUs support similar patterns.')}
{run('nm')}
{tradeoff([
    ['Unstructured 90 percent', 'Highest sparsity at a given accuracy', 'Little speed without special kernels, index storage overhead'],
    ['2:4 semi structured', 'Real 2 times maths on supporting hardware', 'Fixed 50 percent, needs fine tuning'],
    ['Channel or filter pruning', 'Works on every runtime, smaller dense model', 'Lower sparsity before accuracy drops']])}
{gotcha('Reporting sparsity as speed. A model with 80 percent zeros can run at exactly the same speed. Always measure latency on the target runtime.')}
''', kw=['structured pruning', 'filter pruning', 'channel pruning', '2:4 sparsity', 'sparse tensor cores', 'Ampere', 'latency'])

K.lesson('lottery', 'The lottery ticket hypothesis', f'''
{talk('In 2019 Jonathan Frankle and Michael Carbin from MIT won a best paper award at ICLR with a surprising idea. Inside a big, randomly started network there are small sub networks, which they called winning tickets, that could have been trained alone to the same accuracy, if you knew where they were from the start. They found them by training, pruning the smallest weights, then rewinding the remaining weights to their original starting values and training again. It does not make training cheaper yet, but it changed how people think about why big networks train well: big networks buy many lottery tickets.')}
{note('Lottery tickets explain why over sized networks are easy to prune: they contain much smaller networks that do the real work.', 'tip')}
''', kw=['lottery ticket hypothesis', 'winning ticket', 'rewinding', 'Frankle and Carbin', 'over parameterisation'])

K.lesson('llm', 'Pruning large language models', f'''
{talk('Pruning and retraining a 100 billion parameter model is too costly, so LLMs need one shot methods. SparseGPT in 2023 pruned huge models such as OPT-175B to 50 percent sparsity in one pass with little loss, using the same error correcting idea as GPTQ. Wanda, also in 2023, showed an even simpler score works: multiply the size of each weight by the size of the input activation it meets, then prune the lowest per output row. No updates needed. For real speed on phones, structured LLM pruning removes whole layers, heads or neurons and then distils from the original, as NVIDIA’s Minitron and Meta’s Llama 3.2 small models did in 2024.')}
{fx('Wanda score', 'score<sub>ij</sub> = |W<sub>ij</sub>| &middot; &#8214;X<sub>j</sub>&#8214;', 'A weight matters if it is big or meets big inputs.', key=True)}
{run('wanda')}
{see('edge-ai', 'ea-distill', 'Knowledge distillation', 'Structured pruning of LLMs is almost always followed by distillation from the unpruned model.')}
''', kw=['SparseGPT', 'Wanda', 'one shot pruning', 'LLM pruning', 'Minitron', 'layer pruning', 'activation aware'])

K.lesson('deepcomp', 'Deep Compression: combining the tools', f'''
{talk('Pruning works best together with the other compression tools. Song Han, Huizi Mao and Bill Dally’s Deep Compression, the best paper at ICLR 2016, chained three steps: prune the network, quantise the remaining weights by sharing values found with clustering, then compress the result with Huffman coding. AlexNet shrank from 240 megabytes to 6.9, thirty five times smaller, and VGG-16 from 552 megabytes to 11.3, forty nine times smaller, with no loss of accuracy. The same order, prune then quantise then pack, is still a good default today.')}
{table(['Model', 'Original', 'After Deep Compression', 'Ratio'], [
    ['AlexNet', '240 MB', '6.9 MB', '35 times'], ['VGG-16', '552 MB', '11.3 MB', '49 times'], ['LeNet-5', '1.72 MB', '0.044 MB', '39 times']])}
{see('edge-ai', 'ea-lowrank', 'Low rank and weight sharing', 'Compression 2.3 covers the weight sharing and clustering step in detail.')}
''', kw=['Deep Compression', 'Huffman coding', 'weight sharing', 'pipeline', 'Han Mao Dally'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows pruning cuts weights that do not matter. A student runs magnitude pruning and measures error. A professional uses structured or 2:4 pruning with fine tuning and checks real latency. An expert prunes LLMs with SparseGPT or Wanda and distils the result.')}
{ladder(
    '<p>Snip the connections the model hardly uses, like trimming a hedge.</p>',
    '<p>Sparsity, magnitude scores, iterative prune and fine tune.</p>',
    '<p>Structured and 2:4 sparsity for real speed, latency checks, Deep Compression pipelines.</p>',
    '<p>One shot LLM pruning (SparseGPT, Wanda), depth and width pruning with distillation, sparse kernels.</p>')}
{grow('Know what pruning is.', 'Prune and fine tune.', 'Prune LLMs for real speed.')}
{deep('storage of sparse matrices', '<p>A compressed sparse row (CSR) format stores each non zero value plus its column index, and where each row starts. With 16 bit indices, a 90 percent sparse float32 matrix needs 10 percent of the values plus 10 percent of indices, about 15 percent of the dense size. At 50 percent sparsity CSR can be larger than the dense matrix, which is why 2:4 uses tiny 2 bit indices.</p>')}
''', kw=['beginner', 'expert', 'CSR', 'sparse storage'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Pruning</b>: remove weights or structures that matter little (Optimal Brain Damage 1989, Han 2015).',
    '<b>Magnitude</b>: zero the smallest |w|, prune gradually with fine tuning.',
    '<b>Speed</b>: unstructured mostly saves storage. Structured and 2:4 give real speed.',
    '<b>Lottery tickets</b>: small trainable sub networks hide inside big ones (ICLR 2019).',
    '<b>LLMs</b>: SparseGPT, Wanda (|W| &middot; &#8214;X&#8214;), Minitron style structured pruning plus distillation. Deep Compression chains prune, share, Huffman.'],
    'Compression 2.3: low rank factorisation and weight sharing.')}
{files('Two tasks: magnitude pruning to a sparsity and 2:4 pruning.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Pruning means', ['Adding weights', 'Removing weights or parts that contribute little', 'Training longer', 'Changing the data'], 1, 'Trimming.', 'Like trimming a hedge.')
K.quiz('e', '90 percent sparsity means', ['90 percent of weights are kept', '90 percent of weights are zero', 'The model is 90 percent faster', '90 layers'], 1, 'Zeros.', '1 in 10 weights remain.')
K.quiz('e', 'Magnitude pruning removes', ['The biggest weights', 'The smallest weights by absolute value', 'Random layers', 'Biases only'], 1, 'Small |w|.', 'Simple and effective.')
K.quiz('m', 'Why might unstructured sparsity give no speed up?', ['Zeros are slow', 'Most hardware multiplies the full matrix anyway', 'It deletes the model', 'It adds layers'], 1, 'Scattered zeros.', 'Needs sparse kernels.')
K.quiz('m', '2:4 sparsity means', ['2 layers of 4', 'In every group of 4 weights, 2 are zero', '24 percent sparsity', '2 bits'], 1, 'Groups of 4.', 'NVIDIA Ampere, 2020.')
K.quiz('m', 'Structured pruning removes', ['Single weights', 'Whole channels, filters, heads or layers', 'The tokenizer', 'Training data'], 1, 'Whole structures.', 'The model stays dense but smaller.')
K.quiz('m', 'Why prune gradually?', ['It is slower for fun', 'Small steps with fine tuning let other weights compensate', 'It saves disk', 'Required by law'], 1, 'Recovery.', 'Prune, fine tune, repeat.')
K.quiz('h', 'The lottery ticket hypothesis says', ['Training is random', 'Big networks contain small sub networks that can train alone to the same accuracy from their original start', 'Pruning always fails', 'Lotteries are fair'], 1, 'Winning tickets.', 'Frankle and Carbin, ICLR 2019.')
K.quiz('h', 'Wanda scores a weight by', ['|W| only', '|W| times the size of its input activation', 'Random', 'Its gradient only'], 1, 'Weights and activations.', 'No retraining needed.')
K.quiz('h', 'Deep Compression shrank VGG-16 by about', ['2 times', '49 times', '1,000 times', 'Not at all'], 1, '552 MB to 11.3 MB.', 'Prune, share, Huffman.')
K.quiz('x', 'Interview: you pruned a model to 80 percent sparsity and the phone app is not faster. Why, and what now?', ['The phone is broken', 'Unstructured sparsity is still run densely by the runtime. Switch to structured channel pruning or a sparsity pattern the NPU supports, fine tune, and measure latency on the device', 'Prune to 99 percent', 'Remove fine tuning'], 1, 'Pattern matters.', 'Measure real latency.')

K.calc('e', 'A layer has 4,096 weights at 75 percent sparsity. How many weights remain?', '1024', 'Keep 25 percent.', ['100 - 75 = 25 percent kept.', '4,096 &times; 0.25.', eq('1,024')], check=1024)
K.calc('e', 'AlexNet 240 MB became 6.9 MB. About how many times smaller? (whole number)', '35', 'Divide.', ['240 / 6.9.', '= 34.8.', eq('about 35 times')], check=34.8, tol=0.5)
K.calc('m', '2:4 sparsity on a 1,000 by 1,000 matrix. How many non zero weights?', '500000', 'Half.', ['1,000,000 weights.', '2 of every 4 kept.', eq('500,000')], check=500000)
K.calc('m', 'Removing 25 of 100 filters in a conv layer and the matching input channels of the next layer cuts that next layer’s work by what percent?', '25', 'Proportional.', ['The next layer sees 75 of 100 input channels.', 'Its work scales with input channels.', eq('25 percent less')], check=25)
K.calc('h', 'Wanda: |W| = 0.02 with input norm 10, |W| = 0.05 with input norm 2. Which score is bigger? Answer 1 or 2.', '1', 'Multiply each.', ['0.02 &times; 10 = 0.2.', '0.05 &times; 2 = 0.1.', eq('the first, 0.2')], check=1)
K.calc('h', 'CSR storage of a 90 percent sparse float32 matrix with 16 bit indices, as a percent of dense size (ignore row pointers).', '15', 'Values plus indices.', ['10 percent of values at 4 bytes = 0.4 bytes per original weight.', '10 percent of indices at 2 bytes = 0.2 bytes.', eq('0.6 / 4 = 15 percent')], check=15)

K.assign('magprune', 'e', 'Magnitude pruning',
         '<p>Write <code>prune(w, sparsity)</code>. Zero the k = int(len(w) &times; sparsity) entries with the smallest absolute value (ties: the earlier index goes first) and return the new list.</p>',
         '''
def prune(w, sparsity):
    # your code here
    pass
''', [('prune([0.5, -0.1, 0.03, -0.8], 0.5)', [0.5, 0.0, 0.0, -0.8]), ('prune([1, 2, 3], 0)', [1, 2, 3]), ('prune([0.2, -0.2, 0.9, 0.1], 0.75)', [0.0, 0.0, 0.9, 0.0])],
         '''
def prune(w, sparsity):
    k = int(len(w) * sparsity)
    order = sorted(range(len(w)), key=lambda i: (abs(w[i]), i))
    out = list(w)
    for i in order[:k]:
        out[i] = 0.0
    return out
''', 'Sort indices by absolute value.', '<p>Real tools prune per layer or globally across layers.</p>')
K.assign('twofour', 'm', '2:4 pruning',
         '<p>Write <code>two_four(w)</code> for a list whose length is a multiple of 4. In each group of 4 keep the 2 with the largest absolute value (ties: keep the earlier one) and set the other 2 to 0.0.</p>',
         '''
def two_four(w):
    # your code here
    pass
''', [('two_four([0.1, -0.9, 0.4, 0.2])', [0.0, -0.9, 0.4, 0.0]), ('two_four([1, 1, 1, 1, 5, -6, 0, 2])', [1, 1, 0.0, 0.0, 5, -6, 0.0, 0.0])],
         '''
def two_four(w):
    out = list(w)
    for i in range(0, len(w), 4):
        idx = sorted(range(i, i + 4), key=lambda j: (-abs(w[j]), j))
        for j in idx[2:]:
            out[j] = 0.0
    return out
''', 'Sort each group by size, keep two.', '<p>Sparse tensor cores need exactly this pattern.</p>')

K.must('Pruning', 'Remove low importance weights or structures. Optimal Brain Damage 1989, Han 2015 (AlexNet 9x, VGG-16 13x fewer weights).')
K.must('Magnitude', 'Zero the smallest |w|. Prune gradually and fine tune. Sparsity = zeros / all weights.')
K.must('Speed', 'Unstructured saves storage. Structured (channels, heads, layers) and 2:4 (Ampere, up to 2x) give real speed. Measure latency.')
K.must('Lottery', 'Winning tickets: small sub networks trainable from their original start (Frankle and Carbin, ICLR 2019).')
K.must('LLMs', 'SparseGPT (50 percent one shot on 175B), Wanda |W|&#8214;X&#8214;, Minitron depth and width pruning plus distillation. Deep Compression: 35x and 49x.')

T = K.topic(
    slug='ea-prune', topic='ea-prune', step=(2, 'LLMs, pruning and low rank', 'ea-c2', 'Methods for language models, removing weights and factoring matrices.', 'Compression'),
    title='Pruning and sparsity: removing what the model does not need', short='Pruning and sparsity', badge='2.2', minutes=50,
    lead='What pruning is and its kinds, magnitude pruning with fine tuning, why structured and 2:4 sparsity are needed for real speed, the lottery ticket hypothesis, one shot pruning of LLMs with SparseGPT and Wanda, and Deep Compression.',
    desc='pruning, sparsity, magnitude pruning, structured pruning, channel pruning, 2:4 sparsity, N:M, lottery ticket hypothesis, SparseGPT, Wanda, Minitron, Deep Compression, Optimal Brain Damage, CSR',
    summary='Magnitude, structured and 2:4 pruning, lottery tickets and LLM pruning.',
    keywords=['pruning', 'sparsity', '2:4 sparsity', 'lottery ticket', 'Wanda'],
    recap='<p>Most trained weights barely matter. Remove them gradually with fine tuning, choose structures or patterns the hardware can skip, and measure the real speed.</p>',
    added='2026-12-07')
