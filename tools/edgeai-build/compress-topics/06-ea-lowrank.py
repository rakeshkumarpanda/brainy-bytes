# Compression 2.3: low rank factorisation, weight sharing and palettisation. Checked against Denton et al., "Exploiting
# Linear Structure Within Convolutional Networks" (NeurIPS 2014), Jaderberg, Vedaldi and Zisserman, "Speeding up
# Convolutional Neural Networks with Low Rank Expansions" (2014), Lebedev et al., CP decomposition of convolutions (ICLR
# 2015), Eckart and Young (1936) on truncated SVD, Hu et al., LoRA (2021), Han, Mao and Dally, Deep Compression (ICLR
# 2016: k-means weight sharing with 32 shared values in conv layers), Apple's coremltools optimization guide
# (palettization with k-means into 2 to 8 bit lookup tables, per grouped channel palettes), and the InfoQ report on
# Apple's Core AI framework (WWDC 2026: models compressed with quantisation and palettisation).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-lowrank')
K = Kit()

K.code('svd', r'''
# Truncated SVD: replace a 256x256 weight matrix by two thin matrices of rank r
import numpy as np

rng = np.random.default_rng(0)
U0 = rng.normal(size=(256, 20)); V0 = rng.normal(size=(20, 256))
W = U0 @ V0 / 20 + rng.normal(0, 0.05, size=(256, 256))     # mostly low rank plus a little noise, like many trained layers

U, S, Vt = np.linalg.svd(W, full_matrices=False)
energy = np.cumsum(S ** 2) / (S ** 2).sum()
for r in (5, 10, 20, 40, 80):
    A = U[:, :r] * S[:r]               # 256 x r
    B = Vt[:r]                         # r x 256
    err = np.linalg.norm(W - A @ B) / np.linalg.norm(W)
    params = A.size + B.size
    print(f"rank {r:3d}: params {params:6d} ({params / W.size:5.1%} of dense)  energy kept {energy[r - 1]:.3f}  error {err:.3f}")
''')

K.code('palette', long=True, src=r'''
# Palettisation (weight sharing): cluster the weights into 2^n values and store an n bit index per weight
import numpy as np

rng = np.random.default_rng(1)
w = rng.normal(0, 0.05, 4096)

def kmeans_1d(x, k, iters=20):
    c = np.quantile(x, np.linspace(0, 1, k))          # start the centres spread over the data
    for _ in range(iters):
        idx = np.abs(x[:, None] - c[None, :]).argmin(1)
        c = np.array([x[idx == j].mean() if np.any(idx == j) else c[j] for j in range(k)])
    return c, idx

for bits in (2, 3, 4):
    c, idx = kmeans_1d(w, 2 ** bits)
    err = np.abs(w - c[idx]).mean()
    size = len(w) * bits / 8 + len(c) * 2               # indices plus a float16 lookup table
    print(f"{bits} bit palette: {2 ** bits:2d} shared values, mean error {err:.5f}, {size:.0f} bytes instead of {len(w) * 2} in float16")
''')

K.code('lora', r'''
# Why LoRA adapters are tiny: a rank r update to a d x d layer has 2 d r numbers
d = 4096
for r in (4, 8, 16, 64):
    full = d * d
    lora = 2 * d * r
    print(f"rank {r:3d}: {lora:9,d} numbers instead of {full:,d}  ({lora / full:.2%})")
''')

K.lesson('idea', 'Low rank: a big matrix from two thin ones', f'''
{talk('A spreadsheet of how much each customer likes each product can be huge, but it often follows a few hidden patterns: some people like sport, some like cooking. You can rebuild almost the whole table from a short list of patterns per customer and per product. That is low rank. Many weight matrices in trained networks behave the same way. A 4096 by 4096 matrix has about 16.8 million numbers, but if it is close to rank 256, you can store it as a 4096 by 256 matrix times a 256 by 4096 matrix, about 2.1 million numbers, eight times fewer, and the layer does eight times less work.')}
{wwh('Low rank factorisation replaces a weight matrix W of size m by n with the product of two thin matrices A (m by r) and B (r by n), with r much smaller than m and n.',
     'It cuts both parameters and multiply adds, works on any hardware as two ordinary dense layers, and needs no special kernels.',
     'Use the singular value decomposition to find the best rank r approximation, replace the layer by two layers, then fine tune.')}
{fx('Parameters of a rank r factorisation', 'r (m + n) instead of m &middot; n', 'Saves memory and work when r is below mn / (m + n).', key=True)}
{fx('Best rank r approximation (Eckart and Young, 1936)', 'W &asymp; U<sub>r</sub> &Sigma;<sub>r</sub> V<sub>r</sub><sup>T</sup>', 'Keep the r largest singular values and their vectors.')}
''', kw=['low rank', 'factorisation', 'matrix rank', 'SVD', 'singular values', 'Eckart Young'])

K.lesson('svd', 'Finding the rank with SVD', f'''
{talk('The singular value decomposition splits any matrix into three parts: directions in, strengths, and directions out. The strengths, called singular values, are sorted from biggest to smallest. If they fall quickly, a few directions carry almost everything and a low rank version is accurate. The share of the sum of squared singular values that you keep is called the energy kept. A common rule is to choose the smallest rank that keeps 90 to 99 percent of the energy, then fine tune the factorised model to recover what is lost.')}
{fx('Energy kept at rank r', 'E(r) = ' + frac('&sigma;<sub>1</sub><sup>2</sup> + ... + &sigma;<sub>r</sub><sup>2</sup>', '&sigma;<sub>1</sub><sup>2</sup> + ... + &sigma;<sub>n</sub><sup>2</sup>'), 'Pick the smallest r with E(r) above your target.', key=True)}
{viz('ealowrank')}
{run('svd')}
{note('For convolutions, the 4D kernels can be split with tensor decompositions such as CP or Tucker, as Jaderberg and colleagues and Lebedev and colleagues showed in 2014 and 2015. A depthwise separable convolution is itself a hand designed low rank split.', 'tip')}
''', kw=['singular value decomposition', 'energy', 'rank selection', 'tensor decomposition', 'CP', 'Tucker'])

K.lesson('lora', 'Low rank in language models: LoRA and friends', f'''
{talk('Low rank ideas are everywhere in language models. LoRA, from Microsoft in 2021, fine tunes a model by learning only a low rank update B times A for each layer, while the big original weights stay frozen. For a 4096 by 4096 layer and rank 8 that is about 65 thousand numbers instead of 16.8 million. On devices this has a lovely consequence: one shared base model on the phone, plus many tiny adapters, one per feature, each just a few megabytes. Apple’s on device models use adapters this way, swapping them per task. Grouped query attention, from the small models chapter, is also a kind of low rank sharing.')}
{run('lora')}
{scene('One model, many features on a phone', '<p>A phone keeps one 3 billion parameter base model in memory. Summarising notifications, rewriting an email and suggesting replies each use their own LoRA adapter of a few megabytes, loaded in milliseconds when the feature is used. Shipping a new feature means downloading a small adapter, not a new model.</p>')}
{see('genai', 'ga-lora', 'LoRA, QLoRA and efficient fine tuning', 'The Generative AI subject trains LoRA adapters step by step.')}
''', kw=['LoRA', 'adapters', 'low rank update', 'frozen base model', 'on-device adapters', 'fine tuning'])

K.lesson('sharing', 'Weight sharing and palettisation', f'''
{talk('Another way to compress is to let many weights share a few values. Cluster all the weights of a layer into, say, 16 groups with k-means, keep only the 16 group centres in a small lookup table, and store for each weight a 4 bit index into that table. Deep Compression did this in 2016. Apple calls it palettisation, like an artist who paints a picture with a palette of 16 colours, and its Core ML tools support palettes of 1 to 8 bits. Unlike normal quantisation, the 16 values do not need to be evenly spaced, so they can crowd where most weights are, near zero. The runtime looks up the real value, so the maths still happens in float16.')}
{fx('Size with a palette', 'bytes &asymp; ' + frac('weights &times; n', '8') + ' + 2<sup>n</sup> &times; bytes per table entry', 'n bit indices plus a small table.', key=True)}
{run('palette')}
{tradeoff([
    ['Uniform int4 quantisation', 'Integer maths on NPUs, simple', 'Levels evenly spaced, wasted where few weights live'],
    ['4 bit palettisation', 'Levels where the weights are, often better accuracy', 'Look up then float maths, needs runtime support'],
    ['Low rank factorisation', 'Fewer multiply adds on any hardware', 'Needs fine tuning, not every layer is low rank']])}
''', kw=['weight sharing', 'palettisation', 'palettization', 'k-means', 'lookup table', 'coremltools', 'clustering'])

K.lesson('combine', 'Putting the compression toolbox together', f'''
{talk('You have now met every main compression tool: efficient design, distillation, quantisation, pruning, low rank and weight sharing. They stack. A typical order is: start from an efficient architecture, distil from a strong teacher, prune or factorise structures that are not needed, then quantise or palettise, and finally pack the file. Each step should be measured on its own, so you know what each one costs and gives. Apple’s Core AI framework, announced at WWDC 2026, again uses quantisation and palettisation to compress models for its devices.')}
{steps('A full compression plan', [
    'Choose an efficient architecture that fits the budget (Small models section).',
    'Distil from a strong teacher to raise the small model’s accuracy.',
    'Prune structures or factorise large layers where the energy falls quickly, then fine tune.',
    'Quantise to int8, or int4 or a 4 bit palette for LLM weights, with PTQ, then QAT if needed.',
    'Export to the runtime format and check outputs.',
    'Measure size, latency, memory, energy and accuracy on real devices after every step.'])}
{gotcha('Doing every step at once and losing track. If accuracy drops by 5 points you will not know which step caused it. Change one thing at a time and keep a table of results.')}
''', kw=['compression pipeline', 'stacking', 'order of steps', 'measurement', 'Core AI'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a big table can be rebuilt from a few patterns. A student uses SVD to pick a rank. A professional factorises and palettises real layers and combines the tools in order. An expert designs tensor decompositions and mixed compression plans for new chips.')}
{ladder(
    '<p>Store a big table as a few patterns, or paint with a small palette of shared values.</p>',
    '<p>Rank r costs r(m + n). SVD energy picks r. k-means palettes with n bit indices.</p>',
    '<p>Factorising layers and fine tuning, LoRA adapters on devices, coremltools palettisation, full compression plans.</p>',
    '<p>Tensor decompositions of convolutions, joint low rank and quantisation, per channel palettes, hardware aware compression search.</p>')}
{grow('Know the ideas.', 'Factorise and palettise.', 'Design compression plans.')}
{deep('when low rank does not help', '<p>If r(m + n) is close to mn, the two thin layers cost almost as much as the original and add an extra memory round trip. For a square n by n matrix, low rank only saves work when r is below n/2, and real speed usually needs r below about n/4.</p>')}
''', kw=['beginner', 'expert', 'break even rank'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Low rank</b>: W &asymp; A B with r(m + n) numbers instead of mn.',
    '<b>SVD</b>: keep the r largest singular values. Energy kept guides r (Eckart and Young).',
    '<b>LoRA</b>: rank r updates of 2dr numbers, many adapters on one base model on the device.',
    '<b>Palettisation</b>: k-means into 2<sup>n</sup> shared values, n bit indices (Deep Compression, coremltools).',
    '<b>Plan</b>: design, distil, prune or factorise, quantise, export, measure each step.'],
    'ONNX and runtimes 1.1: the ONNX format.')}
{files('Two tasks: low rank parameter counts and SVD energy.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Low rank factorisation replaces one matrix with', ['Ten matrices', 'Two thin matrices multiplied together', 'A single number', 'Nothing'], 1, 'A times B.', 'r(m + n) numbers.')
K.quiz('e', 'Palettisation stores', ['Every weight in float32', 'An index per weight into a small table of shared values', 'Only biases', 'Images'], 1, 'A palette.', 'Like painting with 16 colours.')
K.quiz('e', 'SVD singular values are sorted', ['Randomly', 'From biggest to smallest', 'Smallest first', 'By name'], 1, 'Strengths.', 'Keep the biggest r.')
K.quiz('m', 'A 1000 by 1000 matrix at rank 100 needs how many numbers?', ['1,000,000', '200,000', '100', '10,000'], 1, 'r(m + n).', '100 &times; 2000.')
K.quiz('m', 'Energy kept at rank r is', ['The battery', 'The share of the sum of squared singular values kept', 'The file size', 'The latency'], 1, 'Squared strengths.', 'Pick r for 90 to 99 percent.')
K.quiz('m', 'A 4 bit palette has how many shared values?', ['4', '16', '256', '2'], 1, '2 to the 4.', 'Each weight stores a 4 bit index.')
K.quiz('m', 'Why can a palette beat uniform int4 on accuracy?', ['It uses more bits', 'Its values can crowd where most weights are', 'It is newer', 'It skips layers'], 1, 'Non uniform levels.', 'k-means places them.')
K.quiz('h', 'For a square n by n matrix, low rank saves parameters only when', ['r above n', 'r below n/2', 'r = n', 'always'], 1, '2nr must be below n squared.', 'Real speed needs smaller r.')
K.quiz('h', 'Why are LoRA adapters attractive on phones?', ['They make the base model bigger', 'One shared base model plus small swappable adapters per feature', 'They remove the need for a model', 'They train on the phone only'], 1, 'Small and swappable.', 'A few MB each.')
K.quiz('h', 'A depthwise separable convolution is related to low rank because', ['It is random', 'It splits a full convolution into cheaper factors', 'It uses SVD at run time', 'It has no weights'], 1, 'Factorised by design.', 'Spatial and channel parts.')
K.quiz('x', 'Interview: a speech model’s large dense layers dominate latency on a CPU. Which tool, and how?', ['Bigger CPU', 'SVD each large layer, pick the smallest rank with about 95 percent energy, replace by two layers, fine tune, then quantise, measuring latency and word error rate after each step', 'Palettise to 1 bit', 'Remove the layers'], 1, 'Low rank plus fine tuning.', 'It speeds up any hardware.')

K.calc('e', 'A 512 by 512 layer. How many weights does it have?', '262144', 'm &times; n.', ['512 &times; 512.', '= 262,144.', eq('262,144 weights')], check=262144)
K.calc('e', 'Factorised at rank 64, how many numbers? (r (m + n))', '65536', '64 &times; 1024.', ['m + n = 1,024.', '64 &times; 1,024.', eq('65,536')], check=65536)
K.calc('m', 'What share of the dense size is that, in percent?', '25', 'Divide.', ['65,536 / 262,144.', '= 0.25.', eq('25 percent')], check=25)
K.calc('m', 'Singular values 4, 2, 1, 1 (squares 16, 4, 1, 1). Energy kept at rank 1, in percent? (1 decimal)', '72.7', '16 / 22.', ['Total = 16 + 4 + 1 + 1 = 22.', 'Rank 1 keeps 16.', eq('16 / 22 &asymp; 72.7 percent')], check=72.73, tol=0.05)
K.calc('h', 'Same singular values, energy kept at rank 2, in percent? (1 decimal)', '90.9', '20 / 22.', ['Rank 2 keeps 16 + 4 = 20.', 'Total 22.', eq('20 / 22 &asymp; 90.9 percent')], check=90.91, tol=0.05)
K.calc('h', '1 million weights palettised at 4 bits with a 16 entry float16 table. Size in bytes?', '500032', 'Indices plus table.', ['Indices: 1,000,000 &times; 4 / 8 = 500,000 bytes.', 'Table: 16 &times; 2 = 32 bytes.', eq('500,032 bytes')], check=500032)

K.assign('lowrank', 'e', 'Does low rank save?',
         '<p>Write <code>lr_params(m, n, r)</code> returning [dense, factorised, saves] where dense = m &times; n, factorised = r &times; (m + n), and saves is True if factorised is smaller.</p>',
         '''
def lr_params(m, n, r):
    # your code here
    pass
''', [('lr_params(512, 512, 64)', [262144, 65536, True]), ('lr_params(100, 100, 60)', [10000, 12000, False]), ('lr_params(4096, 1024, 128)', [4194304, 655360, True])],
         '''
def lr_params(m, n, r):
    dense = m * n
    fact = r * (m + n)
    return [dense, fact, fact < dense]
''', 'Compare r(m + n) with mn.', '<p>Real speed needs a good margin, not just a small saving.</p>')
K.assign('energy', 'm', 'Smallest rank for a target energy',
         '<p>Write <code>rank_for(svals, target)</code>. svals are singular values, biggest first. Return the smallest r such that the sum of the first r squared values divided by the sum of all squared values is at least target.</p>',
         '''
def rank_for(svals, target):
    # your code here
    pass
''', [('rank_for([4, 2, 1, 1], 0.9)', 2), ('rank_for([4, 2, 1, 1], 0.7)', 1), ('rank_for([1, 1, 1, 1], 0.99)', 4)],
         '''
def rank_for(svals, target):
    total = sum(s * s for s in svals)
    run = 0
    for r, s in enumerate(svals, 1):
        run += s * s
        if run / total >= target:
            return r
    return len(svals)
''', 'Add squares until you pass the target.', '<p>Flat singular values, as in the last test, mean the matrix is not low rank.</p>')

K.must('Low rank', 'W (m &times; n) &asymp; A (m &times; r) B (r &times; n), r(m + n) numbers. Two dense layers, works on any hardware.')
K.must('SVD', 'Best rank r: keep the r largest singular values (Eckart and Young 1936). Energy kept E(r) = &Sigma;<sub>r</sub>&sigma;&sup2; / &Sigma;&sigma;&sup2;, target 90 to 99 percent.')
K.must('LoRA', 'Rank r updates of 2dr numbers. One base model plus small swappable adapters on the device.')
K.must('Palettisation', 'k-means into 2<sup>n</sup> shared values, n bit indices plus a small table (Deep Compression, coremltools, Core AI).')
K.must('Plan', 'Efficient design, distil, prune or factorise, quantise or palettise, export, measure after each step.')

T = K.topic(
    slug='ea-lowrank', topic='ea-lowrank', step=(2, 'LLMs, pruning and low rank', 'ea-c2', 'Methods for language models, removing weights and factoring matrices.', 'Compression'),
    title='Low rank, weight sharing and palettisation: the rest of the toolbox', short='Low rank and palettes', badge='2.3', minutes=45,
    lead='Replace big matrices with two thin ones using the SVD and energy kept, low rank adapters (LoRA) on devices, weight sharing and Apple style palettisation with k-means, and how to stack every compression tool in a measured plan.',
    desc='low rank factorisation, SVD, singular values, energy kept, Eckart Young, tensor decomposition, LoRA adapters, weight sharing, palettisation, k-means, coremltools, Deep Compression, compression pipeline',
    summary='Low rank factorisation, LoRA adapters, palettisation and a compression plan.',
    keywords=['low rank', 'SVD', 'palettisation', 'LoRA', 'weight sharing'],
    recap='<p>Big matrices often hide a few patterns. Factorise them with the SVD, share values with a small palette, and stack every compression tool one measured step at a time.</p>',
    added='2026-12-07')
