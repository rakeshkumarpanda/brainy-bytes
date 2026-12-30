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
<h3>Cutting back the rose</h3>
<p>A gardener cuts a rose bush back in the spring. Anyone who sees it for the first time is shocked, for half of it is on the ground. In June it blooms more beautifully than before. What was cut off were thin shoots that needed water and brought no blossoms.</p>
<p>In our heads something similar takes place. A small child has far more connections between its nerve cells than an adult. Those that are not used disappear. Nobody becomes more stupid by this.</p>
<p>In a trained network many weights are very close to zero. Such a weight multiplies its input by 0.0003, and the result disappears in the sum. If you set it to exactly zero, hardly anybody will notice. This is called pruning.</p>
{wwh('Pruning removes weights, or whole structures such as channels, heads or layers, that contribute little to a trained model’s output.',
     'Fewer weights means a smaller model, and with the right kind of pruning, fewer operations and faster inference.',
     'Score every weight or structure for importance, remove the least important, fine tune to recover, and repeat.')}
<h3>How much can go</h3>
<p>This idea is old. In 1989 Yann LeCun and colleagues wrote about it under the lovely title &ldquo;Optimal Brain Damage&rdquo;. In 2015 Song Han showed how far one can go: with the network AlexNet nine out of ten weights could be removed, with VGG-16 twelve out of thirteen, and after some further training they were just as good as before.</p>
<p>One must add that these two were particularly fat. VGG-16 had 138 million weights, as you know from the chapter on MobileNet. A network that was built lean from the start cannot spare 90 per cent. With MobileNet one is glad about 30 to 50.</p>
{table(['Kind', 'What is removed', 'Speed up on normal hardware'], [
    ['Unstructured', 'Individual weights anywhere', 'Small, unless sparse kernels are used. Mainly saves storage.'],
    ['Semi structured (N:M)', 'N of every M weights, such as 2 of 4', 'Up to 2 times on GPUs with sparse tensor cores (NVIDIA Ampere, 2020)'],
    ['Structured', 'Whole channels, filters, attention heads or layers', 'Yes: the model simply becomes smaller and dense'],
    ['Layer or depth pruning in LLMs', 'Whole transformer blocks', 'Yes, often with distillation afterwards']])}
<p>Now look at the last column, since this is where most people are disappointed. Removing weights and being faster are two different things. The next lessons show why.</p>
''', kw=['pruning', 'sparsity', 'Optimal Brain Damage', 'unstructured', 'structured', 'N:M sparsity'])

K.lesson('magnitude', 'Magnitude pruning and fine tuning', f'''
<h3>The smallest go first</h3>
<p>Which weights may go? The simplest answer: the smallest. This is called magnitude pruning. You sort all the weights by size, without looking at the sign, and set the lowest half to zero.</p>
{fx('Sparsity', 'sparsity = ' + frac('weights equal to zero', 'all weights'), '90 percent sparsity keeps 1 in 10 weights.', key=True)}
<p>Sparsity says how large the share of zeros is. A sparsity of 90 per cent means that one out of ten weights is left. Be careful, since some people say it the other way round, &ldquo;10 per cent density&rdquo;.</p>
{viz('eaprune')}
<p>In the animation you see 8 by 8 weights as a coloured board. Dark means large. With 50 per cent everything up to 0.3 is removed, 32 of 64. Then comes the interesting number: 87.7 per cent of the energy is still there. Energy means the sum of the squares. So half of the weights carried only one eighth of the weight, and the other half seven eighths. This is exactly why it works.</p>
<p>Then take the second and third suggestions. With 2:4 there are two zeros in each group of four. With whole rows entire lines go. You will see that at the same share the energy that remains is smaller, the stricter the rule. That is logical. Whoever may choose freely always finds the smallest ones. Whoever has to take whole rows also hits some good ones.</p>
{run('magnitude')}
<p>The program measures the error in the output. With 50 per cent it is 0.18, with 70 it is 0.35, with 90 it is 0.64. This is a lot. Did not Song Han remove 90 per cent without loss? Yes, but he did something afterwards.</p>
<h3>Healing after cutting</h3>
<p>After pruning, the remaining weights are no longer suited to one another. They had relied on the small ones. So you train for a short while longer, with the zeros held at zero. The others take over the work of those that are missing. That is fine tuning.</p>
<p>And you do not cut everything at once. If you remove 90 per cent in one go, the network is so badly damaged that it cannot recover. If you remove 20 per cent, let it heal, then again 20 per cent of the rest, it goes well for a long time. Calculate: 0.8¹⁰ = 0.107. After ten rounds about 90 per cent have gone.</p>
{steps('Iterative magnitude pruning', [
    'Train the dense model.',
    'Remove the smallest 20 percent of the remaining weights in each layer.',
    'Fine tune for a short while so the other weights make up for the loss.',
    'Repeat until you reach the target sparsity or accuracy starts to drop.',
    'Store the result in a sparse format, or remove structures to get a smaller dense model.'])}
<p>Write down the accuracy after every round. The curve remains flat for a long time and then suddenly falls. The point just before it falls is the one that you want. If you go on past it, no healing helps any more.</p>
''', kw=['magnitude pruning', 'sparsity', 'iterative pruning', 'fine tuning', 'gradual pruning', 'schedule'])

K.lesson('structured', 'Structured and 2:4 pruning: getting real speed', f'''
<h3>Empty seats in a full bus</h3>
<p>A bus has 50 seats, and 45 of them are empty. Does it use less fuel? Hardly. It is the same bus. In order to save, you would have to take a smaller one.</p>
<p>A network with 90 per cent scattered zeros is this bus. In the memory there is still a table with all the places. The chip multiplies row by row, and it also multiplies by zero, because it does not look before. You can compress the file well, as zip likes zeros. But it does not become faster.</p>
<p>&ldquo;Then the chip should just skip the zeros.&rdquo; This is harder than it sounds. In order to know where they are, it has to look at a list. Looking takes time as well. A computer that calculates 64 numbers at once loses its rhythm if it has to ask in between, &ldquo;Is this one needed?&rdquo; Only from about 80 to 90 per cent of zeros is it worthwhile, and only with special programs.</p>
<p>There are two ways out.</p>
<h3>The first: taking out whole benches</h3>
<p>You do not remove single weights but whole channels. If a layer has 64 filters and you remove the 20 weakest, then it has 44. The table is really smaller. The next layer gets fewer inputs and becomes smaller too. No chip needs to know anything about it. This is structured pruning.</p>
<p>How do you recognise a weak filter? You add up the sizes of all its weights. If the sum is small, it usually does little. The disadvantage: together with every bench you also throw out a few good passengers. So at the same share the accuracy falls faster. 30 to 50 per cent is usually possible, not 90.</p>
<h3>The second: a fixed pattern</h3>
<p>NVIDIA found an agreement in between. In each group of four weights exactly two must be zero. The chip knows this in advance, so it never has to search. It simply takes the two others.</p>
{run('nm')}
<p>Look at the output. The first four are 0.35, 0.82, 0.33 and −1.30. The two smallest go, 0.35 and 0.33. In the second group are 0.91, 0.45, −0.54 and 0.58. Here 0.45 and −0.54 go, although −0.54 is larger than 0.36, which is allowed to stay in the third group. This is the price of a fixed rule: it is fair within the group and not over the whole.</p>
{tradeoff([
    ['Unstructured 90 percent', 'Highest sparsity at a given accuracy', 'Little speed without special kernels, index storage overhead'],
    ['2:4 semi structured', 'Real 2 times maths on supporting hardware', 'Fixed 50 percent, needs fine tuning'],
    ['Channel or filter pruning', 'Works on every runtime, smaller dense model', 'Lower sparsity before accuracy drops']])}
{gotcha('Reporting sparsity as speed. A model with 80 percent zeros can run at exactly the same speed. Always measure latency on the target runtime.')}
<p>For a telephone the advice is short: structured. It works everywhere. The 2:4 pattern is good on a graphics card that supports it. Scattered zeros are suitable if your problem is the size of the download and not the speed.</p>
''', kw=['structured pruning', 'filter pruning', 'channel pruning', '2:4 sparsity', 'sparse tensor cores', 'Ampere', 'latency'])

K.lesson('lottery', 'The lottery ticket hypothesis', f'''
<h3>Many tickets</h3>
<p>In 2019 two researchers at MIT, Jonathan Frankle and Michael Carbin, asked an unusual question. If one can remove 90 per cent afterwards, why did we train these at all? Why not build the small one from the start?</p>
<p>People had tried this, and it had not worked. If one trains the small network from new random values, it becomes worse. That was strange. The structure was the same, and yet it did not succeed.</p>
<p>They tried something else. They trained the large network, looked at which weights survived the pruning, and then set exactly these back to the values that they had had at the very beginning, before any training. Then they trained only these. And now the small network became as good as the large one, sometimes even faster.</p>
<p>So it was not only a matter of which connections are left. The starting values had to fit too. A few of these weights had been in a favourable place by chance from the beginning.</p>
<h3>Why it is called a lottery</h3>
<p>This is why they called it the lottery ticket hypothesis. A large network is like buying a million tickets. Among them is a small group that wins. If you buy only a few tickets, there is probably no winner among them. The large size is needed in order to have luck, and not in order to do the work.</p>
{note('Lottery tickets explain why over sized networks are easy to prune: they contain much smaller networks that do the real work.', 'tip')}
<p>What use is this to you? In practice, honestly, little so far. In order to find the winning ticket one first has to train the whole large network. So nothing is saved. With very large networks one also has to set back not to the very beginning but to a point shortly after it.</p>
<p>But it explains something. It explains why large networks learn more easily than small ones, although afterwards one can throw most of it away. And it gives you a practical rule: train larger than you need, and shrink afterwards. This is nearly always better than training small from the beginning.</p>
''', kw=['lottery ticket hypothesis', 'winning ticket', 'rewinding', 'Frankle and Carbin', 'over parameterisation'])

K.lesson('llm', 'Pruning large language models', f'''
<h3>Cutting without healing</h3>
<p>With a picture network, healing means a few hours of training. With a language model with 70 billion parameters it means weeks and a great deal of money. So one needs a way of cutting so well at the first attempt that hardly any healing is needed.</p>
<p>The method SparseGPT from 2023 does this in the same way as GPTQ from the last chapter: remove one weight, and at once let the others make up for the mistake. In this way half of the weights of a model with 175 billion parameters were removed in one pass, with a small loss.</p>
<p>Wanda, from the same year, is even simpler, and it is worth understanding.</p>
{fx('Wanda score', 'score<sub>ij</sub> = |W<sub>ij</sub>| &middot; &#8214;X<sub>j</sub>&#8214;', 'A weight matters if it is big or meets big inputs.', key=True)}
<p>Is a small weight unimportant? Not always. Imagine a tap that is only open a little. If the pressure in the pipe is enormous, a lot of water comes out all the same. And one that is wide open gives nothing if there is no pressure. What matters is opening times pressure.</p>
<p>Let us calculate. Weight A is 0.1 and its input is usually about 20. 0.1 × 20 = 2. Weight B is 0.8, its input is about 0.5. 0.8 × 0.5 = 0.4. If you go by the size, A is thrown out. According to Wanda B goes, and this is right, since A contributes five times as much to the result.</p>
{run('wanda')}
<p>The program removes half in both cases. Going only by the size, the error is 0.115, with Wanda 0.093. So a fifth less, for one single multiplication more per weight. For this you only need a few texts, to see how large the inputs are.</p>
<h3>Whole floors instead of single bricks</h3>
<p>For telephones even this helps little, since scattered zeros do not make anything faster. There one takes out entire layers. This sounds brutal. But in a language model with 32 layers the ones in the middle do rather similar things. If you remove 8 of them, the model stumbles but does not fall.</p>
<p>Afterwards it learns from the original. You know this from the chapter on distillation. NVIDIA made small models from large ones in this way, and Meta&rsquo;s Llama models with 1 and 3 billion parameters also came about like this: first cut out of a larger one, then taught by two even larger ones. This costs only a small part of what a training from the beginning would cost.</p>
{see('edge-ai', 'ea-distill', 'Knowledge distillation', 'Structured pruning of LLMs is almost always followed by distillation from the unpruned model.')}
''', kw=['SparseGPT', 'Wanda', 'one shot pruning', 'LLM pruning', 'Minitron', 'layer pruning', 'activation aware'])

K.lesson('deepcomp', 'Deep Compression: combining the tools', f'''
<h3>Three presses one behind the other</h3>
<p>If you squeeze an orange, first with your hand, then with a press, then once more, something comes out every time. In 2016 Song Han and his colleagues put three methods one behind the other and called it Deep Compression.</p>
<p>First: pruning. With AlexNet a ninth of the weights remained. Second: sharing. The remaining weights were sorted into groups with similar values, and each group got only one common value. So you store only the number of the group, 5 to 8 bits instead of 32. Third: packing. Numbers that occur often get a short code, rare ones a long one. This is called Huffman coding, and it is also in every zip file.</p>
{table(['Model', 'Original', 'After Deep Compression', 'Ratio'], [
    ['AlexNet', '240 MB', '6.9 MB', '35 times'], ['VGG-16', '552 MB', '11.3 MB', '49 times'], ['LeNet-5', '1.72 MB', '0.044 MB', '39 times']])}
<p>240 megabytes became 6.9. Let us follow it roughly. A ninth is left: 27 megabytes. But now one has to remember where the remaining ones were, this costs something again. From 32 bits to 8 or 5, so another factor of about 3 to 4 net. And the packing brings another third. In total 35 times.</p>
{see('edge-ai', 'ea-lowrank', 'Low rank and weight sharing', 'Compression 2.3 covers the weight sharing and clustering step in detail.')}
<h3>Which parts of this are still valid today</h3>
<p>The order is: first remove, then round, then pack. This is because the healing after pruning needs exact numbers. If you round first, the network can no longer adjust itself finely.</p>
<p>But one should not expect a factor of 35 today. Modern networks are lean from the beginning. And the third step makes only the file smaller, not the memory while running. For calculating everything has to be unpacked again. So with a lean network a factor of 6 to 8 is a good result: 1.5 to 2 from structured pruning, and 4 from int8.</p>
''', kw=['Deep Compression', 'Huffman coding', 'weight sharing', 'pipeline', 'Han Mao Dally'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Snip the connections the model hardly uses, like trimming a hedge.</p>',
    '<p>Sparsity, magnitude scores, iterative prune and fine tune.</p>',
    '<p>Structured and 2:4 sparsity for real speed, latency checks, Deep Compression pipelines.</p>',
    '<p>One shot LLM pruning (SparseGPT, Wanda), depth and width pruning with distillation, sparse kernels.</p>')}
{grow('Know what pruning is.', 'Prune and fine tune.', 'Prune LLMs for real speed.')}
{deep('storage of sparse matrices', '<p>A compressed sparse row (CSR) format stores each non zero value plus its column index, and where each row starts. With 16 bit indices, a 90 percent sparse float32 matrix needs 10 percent of the values plus 10 percent of indices, about 15 percent of the dense size. At 50 percent sparsity CSR can be larger than the dense matrix, which is why 2:4 uses tiny 2 bit indices.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;90 per cent zeros means ten times faster.&rdquo; The file becomes smaller if you pack it. The speed stays practically the same as long as the chip multiplies by zero. If somebody offers you a &ldquo;90 per cent sparse&rdquo; model, ask only one question back: how many milliseconds on which device.</p>
''', kw=['beginner', 'expert', 'CSR', 'sparse storage'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the eight weights 0.9, −0.1, 0.4, 0.05, −0.7, 0.6, 0.55, −0.5. Remove half of them, once freely by size, and once according to the 2:4 pattern. Freely, −0.1, 0.05, 0.4 and −0.5 go. With 2:4, −0.1 and 0.05 go in the first group, and 0.55 and −0.5 in the second. So 0.55 has to go and 0.4 may stay. Explain to somebody why one accepts this. If you can do that, you have understood the chapter.</p>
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
