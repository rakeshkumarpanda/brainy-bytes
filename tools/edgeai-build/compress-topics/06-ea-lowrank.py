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
<h3>A timetable instead of a thick book</h3>
<p>A bus runs every ten minutes from 6 to 22 o&rsquo;clock. You could write down all 97 departure times. Or you write: &ldquo;From 6 to 22, every 10 minutes.&rdquo; The same information in one line. It works because there is a pattern in the numbers.</p>
<p>In a table of who likes which film in a village there are 1,000 people and 500 films, so half a million numbers. If you look closer, there are perhaps five kinds of taste: action, romance, comedy, horror, documentaries. For each person you note five numbers, how much they like each. For each film also five, how much of each is in it. That is 1,000 × 5 + 500 × 5 = 7,500 numbers. With these you can calculate the whole table fairly well. This is exactly how services recommended films for a long time.</p>
<p>A layer in a network is such a table too, and there are often patterns in it as well. If it is described well by few patterns, one says that it has a low rank.</p>
{wwh('Low rank factorisation replaces a weight matrix W of size m by n with the product of two thin matrices A (m by r) and B (r by n), with r much smaller than m and n.',
     'It cuts both parameters and multiply adds, works on any hardware as two ordinary dense layers, and needs no special kernels.',
     'Use the singular value decomposition to find the best rank r approximation, replace the layer by two layers, then fine tune.')}
<h3>A large box from two narrow ones</h3>
{fx('Parameters of a rank r factorisation', 'r (m + n) instead of m &middot; n', 'Saves memory and work when r is below mn / (m + n).', key=True)}
<p>Let us calculate for a layer from a language model. 4,096 inputs and 4,096 outputs, so 16.8 million weights. With 256 patterns you need one table from 4,096 to 256 and one from 256 to 4,096. 256 × (4,096 + 4,096) = 2.1 million. That is an eighth. And because each weight is multiplied once, the work is an eighth too. No chip has to know anything special for this, they are two quite normal layers one behind the other.</p>
<p>When is it worthwhile? Only if the number of patterns is small enough. With 4,096 by 4,096 the limit is 2,048. With more than that the two narrow tables together are larger than the large one.</p>
{fx('Best rank r approximation (Eckart and Young, 1936)', 'W &asymp; U<sub>r</sub> &Sigma;<sub>r</sub> V<sub>r</sub><sup>T</sup>', 'Keep the r largest singular values and their vectors.')}
<p>This second formula says something reassuring. There is one best way of choosing the patterns, and it has been known since 1936. You do not have to search or guess. It is called the singular value decomposition, and it is the next lesson.</p>
''', kw=['low rank', 'factorisation', 'matrix rank', 'SVD', 'singular values', 'Eckart Young'])

K.lesson('svd', 'Finding the rank with SVD', f'''
<h3>The most important pattern first</h3>
<p>The singular value decomposition, SVD for short, takes a table apart into patterns and sorts them by strength. First the pattern that explains the most. Then the one that explains the most of what is left. And so on. For each there is a number, its singular value, which says how strong it is.</p>
<p>You know something similar when describing a person. &ldquo;Tall, grey hair, glasses.&rdquo; With three details your friend will find them on the platform. The colour of the shoelaces would be the hundredth detail, and nobody needs it.</p>
{fx('Energy kept at rank r', 'E(r) = ' + frac('&sigma;<sub>1</sub><sup>2</sup> + ... + &sigma;<sub>r</sub><sup>2</sup>', '&sigma;<sub>1</sub><sup>2</sup> + ... + &sigma;<sub>n</sub><sup>2</sup>'), 'Pick the smallest r with E(r) above your target.', key=True)}
<p>Energy is the measure of how much one has explained. You square the strengths, add up those that you keep and divide by the sum of all of them.</p>
{viz('ealowrank')}
<p>In the animation the strengths are 3.00, 1.50, 0.75, 0.38 and so on, each half of the one before. You keep two. Squares: 9 and 2.25, together 11.25. All of them together are 12.0. 11.25 ÷ 12.0 = 93.8 per cent. So with two out of eight patterns you have almost everything. The table needs 2 × (12 + 8) = 40 numbers instead of 96.</p>
<p>Then look at the error: 25 per cent. How do 93.8 per cent of the energy and an error of 25 per cent fit together? The energy is made of squares. 6.2 per cent are missing, and the root of 0.0625 is 0.25. Keep this in mind when somebody proudly reports &ldquo;90 per cent of the energy kept&rdquo;. That is still an error of over 30 per cent.</p>
<p>With the second suggestion the strengths fall slowly, and two patterns are nowhere near enough. The third shows rank 5: 5 × 20 = 100 numbers, more than the original 96. It has become larger. This happens with small tables.</p>
{run('svd')}
<p>The program takes a larger table that was built from 20 patterns with a little noise. Up to rank 20 the energy climbs steeply: 0.380, 0.648, 0.959. After that it hardly moves. 0.971, 0.985. At 20 there is a bend, and this is exactly where the real patterns end and the noise begins. In a real layer the bend is softer. But one looks for it in the same way: where does it stop being worthwhile?</p>
{note('For convolutions, the 4D kernels can be split with tensor decompositions such as CP or Tucker, as Jaderberg and colleagues and Lebedev and colleagues showed in 2014 and 2015. A depthwise separable convolution is itself a hand designed low rank split.', 'tip')}
<p>Remember MobileNet. There a large step was divided into two small ones, looking at neighbours and mixing. This is the same idea, only thought up by a human being instead of calculated.</p>
''', kw=['singular value decomposition', 'energy', 'rank selection', 'tensor decomposition', 'CP', 'Tucker'])

K.lesson('lora', 'Low rank in language models: LoRA and friends', f'''
<h3>Learning a new task without forgetting the old one</h3>
<p>You have an experienced cook. Now they are to cook for a hospital too, with less salt. You do not send them to a cookery school again for three years. You give them a small note: &ldquo;Halve the salt, no pepper, everything softer.&rdquo; The cook remains the same, and the note is changed according to the guest.</p>
<p>LoRA, which appeared in 2021, does this with language models. The large weights remain untouched. For each layer one adds a small correction, and this correction has a low rank. So it consists of two narrow tables.</p>
<p>Why should a correction have few patterns? Because it is only a change of behaviour and not a whole education. &ldquo;Answer briefly and politely&rdquo; does not need 16 million new numbers.</p>
{run('lora')}
<p>With rank 8 it is 65,536 numbers instead of 16.8 million, 0.39 per cent. Calculate it yourself: 8 × (4,096 + 4,096) = 65,536. For all the layers of a model with 3 billion parameters this comes to a few megabytes.</p>
<h3>Why this is so important on a telephone</h3>
<p>A telephone has room for one language model and not for ten. But it has ten tasks: summarising messages, correcting mails, suggesting replies. With LoRA there is one large model in the memory and ten small notes on the storage. When you open the mail program, the note for mails is put on top. This takes a few milliseconds.</p>
{scene('One model, many features on a phone', '<p>A phone keeps one 3 billion parameter base model in memory. Summarising notifications, rewriting an email and suggesting replies each use their own LoRA adapter of a few megabytes, loaded in milliseconds when the feature is used. Shipping a new feature means downloading a small adapter, not a new model.</p>')}
<p>Think of the effects on the development too. The team for mails improves its note and sends out 5 megabytes as an update, without disturbing the team for photos. Nobody has to download the 2 gigabytes again. And if a note is bad, you take it back, and the rest keeps on running.</p>
<p>One thing has to be observed. A note fits only the model for which it was written. If the large model gets a new version, all the notes have to be learned again. So plan for this: whoever changes the base, changes everything on top of it.</p>
{see('genai', 'ga-lora', 'LoRA, QLoRA and efficient fine tuning', 'The Generative AI subject trains LoRA adapters step by step.')}
''', kw=['LoRA', 'adapters', 'low rank update', 'frozen base model', 'on-device adapters', 'fine tuning'])

K.lesson('sharing', 'Weight sharing and palettisation', f'''
<h3>Painting with 16 pots of paint</h3>
<p>A painter does not buy a tube for every shade. They have 16 pots, and on the sketch there is a number in every field: 7 for this field, 3 for that one. The picture then consists of numbers, plus a small list of what each number means.</p>
<p>In the same way one can treat the weights. Instead of 4,096 different values one looks for 16 that represent them all well. Then only the number of the pot is stored for each weight, that is 4 bits. And in addition there is the list with 16 values. This is called palettisation, or weight sharing.</p>
<p>How does one find the 16 best values? With a method called k-means. You begin with 16 guessed values. Each weight goes to the nearest one. Then each value moves to the middle of its group. Then once more, and again, until nothing moves any more.</p>
<h3>What is the difference from quantising</h3>
<p>Both store 4 bits. With int4 the 16 values lie at equal distances, like the marks on a ruler. With the palette they lie where they are needed. If two thirds of the weights are near zero, there are many pots near zero and few outside.</p>
{fx('Size with a palette', 'bytes &asymp; ' + frac('weights &times; n', '8') + ' + 2<sup>n</sup> &times; bytes per table entry', 'n bit indices plus a small table.', key=True)}
{run('palette')}
<p>The program has 4,096 weights. With 16 bits each it is 8,192 bytes. With 4 bits: 4,096 × 4 ÷ 8 = 2,048, plus 16 values with 2 bytes each, 32. Together 2,080. The mean error is 0.0038. With 3 bits it is 0.0075 and 1,552 bytes, with 2 bits 0.0140 and 1,032 bytes. Each bit less roughly doubles the error. You know this rule from the ruler.</p>
{tradeoff([
    ['Uniform int4 quantisation', 'Integer maths on NPUs, simple', 'Levels evenly spaced, wasted where few weights live'],
    ['4 bit palettisation', 'Levels where the weights are, often better accuracy', 'Look up then float maths, needs runtime support'],
    ['Low rank factorisation', 'Fewer multiply adds on any hardware', 'Needs fine tuning, not every layer is low rank']])}
<p>The first line of the table contains the reason why not everybody does it like this. With int4 a chip can calculate directly. With a palette it first has to look up what the number means, and then calculate with floating point numbers. This is good if your problem is the size and the carrying. It does not help if your chip can only do whole numbers. Apple has built its chips in such a way that looking up is fast, and so this method is common there.</p>
''', kw=['weight sharing', 'palettisation', 'palettization', 'k-means', 'lookup table', 'coremltools', 'clustering'])

K.lesson('combine', 'Putting the compression toolbox together', f'''
<h3>The whole toolbox</h3>
<p>You now know six tools: building lean, learning from a master, rounding, pruning, splitting into two narrow tables, sharing values. One can use them one after another. But in the right order, for otherwise one destroys the work of the other.</p>
{steps('A full compression plan', [
    'Choose an efficient architecture that fits the budget (Small models section).',
    'Distil from a strong teacher to raise the small model’s accuracy.',
    'Prune structures or factorise large layers where the energy falls quickly, then fine tune.',
    'Quantise to int8, or int4 or a 4 bit palette for LLM weights, with PTQ, then QAT if needed.',
    'Export to the runtime format and check outputs.',
    'Measure size, latency, memory, energy and accuracy on real devices after every step.'])}
<p>The order has a simple reason. First come the steps after which the network has to learn again: distilling, pruning, splitting. While learning you need exact numbers. At the end comes the rounding, because after it nothing is learned any more, or only a very little.</p>
<h3>One example from beginning to end</h3>
<p>A team has a picture model with 100 megabytes and 90 per cent accuracy. It needs 200 milliseconds on the telephone. The budget is 10 megabytes and 30 milliseconds, with at least 87 per cent.</p>
<p>Step one, a lean structure: MobileNet V3 with 5.4 million weights. 22 megabytes, 24 milliseconds, 84 per cent. The time is fine, the accuracy is not. Step two, distilling from the large one: 87.5 per cent. The size remains the same. Step three, pruning a third of the channels: 14 megabytes, 17 milliseconds, 86.9 after healing. This is just under the limit. The team considers: do we need it? Step four without step three: int8. 5.6 megabytes, 9 milliseconds, 87.2 per cent. All the limits are kept.</p>
<p>So step three is left out. This is the most important lesson of this example. You do not have to use every tool. Each costs work, and each can bring in mistakes. When the budget has been met, stop.</p>
{gotcha('Doing every step at once and losing track. If accuracy drops by 5 points you will not know which step caused it. Change one thing at a time and keep a table of results.')}
<h3>Write it down</h3>
<p>Make a table with one row for each step: megabytes, milliseconds, peak memory, accuracy, and what you did. It takes two minutes. In three months somebody will ask, &ldquo;Why did we not prune?&rdquo; Then you open the table and have an answer. Without it you will do the whole experiment once more.</p>
''', kw=['compression pipeline', 'stacking', 'order of steps', 'measurement', 'Core AI'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Store a big table as a few patterns, or paint with a small palette of shared values.</p>',
    '<p>Rank r costs r(m + n). SVD energy picks r. k-means palettes with n bit indices.</p>',
    '<p>Factorising layers and fine tuning, LoRA adapters on devices, coremltools palettisation, full compression plans.</p>',
    '<p>Tensor decompositions of convolutions, joint low rank and quantisation, per channel palettes, hardware aware compression search.</p>')}
{grow('Know the ideas.', 'Factorise and palettise.', 'Design compression plans.')}
{deep('when low rank does not help', '<p>If r(m + n) is close to mn, the two thin layers cost almost as much as the original and add an extra memory round trip. For a square n by n matrix, low rank only saves work when r is below n/2, and real speed usually needs r below about n/4.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Every layer can be split into two narrow ones.&rdquo; Only if there are few patterns in it. In a layer that is lean already, all the directions are needed. There the strengths fall slowly, and if you cut, it hurts. So first look at the curve and then cut. The curve takes one second to calculate.</p>
''', kw=['beginner', 'expert', 'break even rank'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the strengths 4, 2, 1 and 1. How much energy do you keep with two patterns? 16 + 4 = 20 of 22, that is 91 per cent. How large is the error? The root of 2 ÷ 22, so 30 per cent. Then a layer with 1,000 inputs and 1,000 outputs and rank 50: 50 × 2,000 = 100,000 instead of a million numbers. If you got all three right, you have the entire chapter in your hand.</p>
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
