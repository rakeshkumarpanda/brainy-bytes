# Small models 2.2: neural architecture search. Checked against Zoph and Le, "Neural Architecture Search with
# Reinforcement Learning" (ICLR 2017, 800 GPUs), Zoph et al., NASNet (2018), Real et al., AmoebaNet (2019, evolution),
# Liu et al., DARTS (ICLR 2019, a few GPU days), Tan et al., MnasNet (CVPR 2019: latency measured on Pixel phones,
# reward ACC x (LAT / T) ^ w with w = -0.07), Cai et al., ProxylessNAS (ICLR 2019, latency lookup tables), Yang et al.,
# NetAdapt (2018), Howard et al., MobileNetV3 (2019), Cai et al., Once-for-All (ICLR 2020: train once, specialise
# sub networks for many devices), Lin et al., MCUNet (NeurIPS 2020) and the Optuna documentation.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-nas')
K = Kit()

K.code('space', r'''
# A tiny search space: depth, width and kernel size for each of 3 stages
import itertools

depths, widths, kernels = [1, 2, 3], [16, 24, 32], [3, 5]
space = list(itertools.product(depths, widths, kernels))
print("choices per stage:", len(space))
print("whole networks with 3 stages:", len(space) ** 3)
print("with 20 stages, as in real search spaces:", f"{len(space) ** 20:.2e}")
''')

K.code('lut', r'''
# Predict latency without running the network: add up a lookup table of layer times measured once on the phone
lut_ms = {(16, 3): 0.21, (16, 5): 0.34, (24, 3): 0.30, (24, 5): 0.52, (32, 3): 0.41, (32, 5): 0.70}   # per block

def latency(arch):                 # arch: list of (depth, width, kernel) per stage
    return round(sum(d * lut_ms[(w, k)] for d, w, k in arch), 2)

print("small :", latency([(1, 16, 3), (1, 24, 3), (1, 32, 3)]), "ms")
print("medium:", latency([(2, 16, 3), (2, 24, 5), (2, 32, 3)]), "ms")
print("large :", latency([(3, 16, 5), (3, 24, 5), (3, 32, 5)]), "ms")
''')

K.code('search', r'''
# A small evolutionary search with the MnasNet reward: accuracy x (latency / target) ^ w
import math, random

random.seed(3)
lut = {(16, 3): 0.21, (16, 5): 0.34, (24, 3): 0.30, (24, 5): 0.52, (32, 3): 0.41, (32, 5): 0.70}
choices = [(d, w, k) for d in (1, 2, 3) for w in (16, 24, 32) for k in (3, 5)]

def latency(a): return sum(d * lut[(w, k)] for d, w, k in a)
def accuracy(a):          # a made up stand in for "train and test it": bigger and wider helps, with diminishing returns
    cap = sum(d * w * (1.3 if k == 5 else 1.0) for d, w, k in a)
    return 0.60 + 0.20 * (1 - math.exp(-cap / 120))
def reward(a, target=2.5, w=-0.07):
    return accuracy(a) * (latency(a) / target) ** w

pop = [[random.choice(choices) for _ in range(3)] for _ in range(8)]
for gen in range(6):
    pop.sort(key=reward, reverse=True)
    best = pop[0]
    print(f"gen {gen}: best {best}  acc {accuracy(best):.3f}  {latency(best):.2f} ms  reward {reward(best):.4f}")
    children = []
    for p in pop[:4]:
        c = list(p)
        c[random.randrange(3)] = random.choice(choices)    # mutate one stage
        children.append(c)
    pop = pop[:4] + children
''', long=True)

K.lesson('what', 'Letting computers design networks', f'''
{talk('MobileNet and EfficientNet were designed partly by people and partly by computers. Neural architecture search, NAS, is the idea of letting an algorithm try many network designs and keep the best. In 2017 Barret Zoph and Quoc Le at Google used reinforcement learning to search for networks, using 800 GPUs. It worked, but it was far too expensive for most teams. Since then NAS has become thousands of times cheaper, and, most importantly for edge AI, it has learned to search for designs that are fast on a specific phone, not just accurate.')}
{wwh('Neural architecture search is an automatic way to choose a network’s layers, sizes and connections from a large set of options.',
     'The best design for a phone NPU differs from the best one for a GPU or a microcontroller. Hand design for every device is slow, and computers can explore millions of options.',
     'Define a search space, a search strategy and a way to score each candidate, including its measured or predicted latency on the target device.')}
{table(['Part of NAS', 'Question it answers', 'Examples'], [
    ['Search space', 'Which designs are allowed?', 'Depth, width, kernel size, expansion ratio per stage'],
    ['Search strategy', 'How do we pick the next design to try?', 'Random, evolution, reinforcement learning, gradients (DARTS)'],
    ['Evaluation', 'How good is a design, and how fast?', 'Short training, weight sharing, latency lookup tables, real device runs']])}
''', kw=['neural architecture search', 'NAS', 'AutoML', 'search space', 'search strategy', 'Zoph and Le'])

K.lesson('space', 'The search space', f'''
{talk('The search space is the menu of possible networks. A good menu for phones is built from blocks that are known to work, such as the MobileNet V2 inverted residual. For each stage the search chooses how many blocks, how wide, which kernel size and how much expansion. Even a small menu explodes. With 18 choices per stage and 20 stages there are more choices than atoms in a person. So you can never try them all. You need a smart search strategy and a cheap way to score each candidate.')}
{fx('Size of a layer wise search space', 'designs = (choices per stage)<sup>stages</sup>', '18 choices and 20 stages gives about 1.3 &times; 10<sup>25</sup>.', key=True)}
{run('space')}
''', kw=['search space', 'blocks', 'stages', 'combinatorial explosion', 'cells'])

K.lesson('latency', 'Searching for speed on a real device', f'''
{talk('In 2019 Google’s MnasNet changed NAS for phones. Instead of counting FLOPs, it measured the real latency of each candidate on Pixel phones, and put that number in the score. Its reward multiplies accuracy by latency divided by the target, raised to a small negative power, w equals minus 0.07. A model slower than the target is gently punished, a faster one gently rewarded. ProxylessNAS made this cheaper with a lookup table: measure each kind of block once on the phone, then predict the latency of any network by adding up its blocks. MobileNet V3 was found this way, then fine tuned with NetAdapt, which trims layers one at a time while watching measured latency.')}
{fx('MnasNet reward', 'reward = ACC(m) &times; ' + '[ ' + frac('LAT(m)', 'T') + ' ]<sup>w</sup>, w = -0.07', 'T is the target latency. Slower than T lowers the reward.', key=True)}
{fx('Latency lookup table', 'LAT(m) &asymp; &Sigma;<sub>blocks</sub> LUT[block type, size]', 'Measured once per device, added up for any candidate.')}
{viz('eanas')}
{run('lut')}
{run('search')}
''', kw=['MnasNet', 'hardware aware NAS', 'latency lookup table', 'ProxylessNAS', 'NetAdapt', 'reward', 'target latency'])

K.lesson('cheap', 'Making search cheap', f'''
{talk('Training every candidate from scratch is what made early NAS so costly. Three ideas changed that. Weight sharing: train one big super network that contains every candidate, so each candidate reuses the shared weights instead of starting from zero. Differentiable search, DARTS in 2019, turns the choice between operations into soft weights that can be learned with gradients, taking a few GPU days instead of thousands. And Once for All, from MIT in 2020, trains one network once so that many sub networks inside it already work well, then picks a sub network for each device in minutes without retraining.')}
{table(['Method (year)', 'Strategy', 'Cost'], [
    ['NAS with RL (2017)', 'A controller network proposes designs, rewarded by accuracy', '800 GPUs'],
    ['AmoebaNet (2019)', 'Evolution: mutate the best designs, keep the fittest', 'Hundreds of TPUs'],
    ['DARTS (2019)', 'Continuous relaxation, learn operation weights by gradient', 'A few GPU days'],
    ['ProxylessNAS (2019)', 'Search directly on the target with latency loss', 'About 200 GPU hours'],
    ['Once for All (2020)', 'Train one super network, then pick sub networks per device', 'Train once, specialise in minutes']])}
{gotcha('Trusting a latency predictor without checking. Lookup tables miss effects such as caching, fusing of layers and thermal throttling. Always time the final pick on the real device.')}
''', kw=['weight sharing', 'super network', 'DARTS', 'differentiable search', 'Once for All', 'evolution', 'AmoebaNet'])

K.lesson('practice', 'NAS and tuning in your own projects', f'''
{talk('Most teams do not run full NAS. They do something simpler with the same spirit. Pick a proven family, such as MobileNet V3 or EfficientNet, and search only a few knobs, like width, input size and number of blocks, with a tool such as Optuna or KerasTuner. Score each trial by accuracy and by latency measured on the device or from a lookup table. For microcontrollers, MIT’s MCUNet searched the network and the memory plan together, so the whole model fits in a few hundred kilobytes of SRAM.')}
{steps('A hardware aware search on a budget', [
    'Fix the family, for example MobileNet V3 blocks.',
    'Choose a few knobs: width multiplier, input size, depth per stage.',
    'Measure a latency lookup table on the target phone once.',
    'Run 50 to 200 trials with Optuna, each a short training run, scored with the MnasNet style reward.',
    'Retrain the top 3 fully and time them on the device.',
    'Ship the best, then quantise it.'])}
{see('machine-learning', 'ml-tuning', 'Tuning and calibration', 'The Machine Learning subject explains grid, random and Bayesian search, the same tools used for small scale NAS.')}
''', kw=['Optuna', 'KerasTuner', 'hyperparameter search', 'MCUNet', 'practical NAS', 'trials'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows computers can search for good network designs. A student understands search space, strategy and evaluation. A professional runs a hardware aware search over a few knobs and confirms the winner on the device. An expert builds super networks and latency predictors for new chips.')}
{ladder(
    '<p>A computer tries many model shapes and keeps the one that is both smart and fast on your phone.</p>',
    '<p>Search space, strategy, evaluation, the MnasNet reward, lookup tables.</p>',
    '<p>Optuna searches over width, depth and resolution with device latency in the score, retraining the top candidates.</p>',
    '<p>Weight sharing super networks, Once for All, joint search of model and memory plan as in MCUNet.</p>')}
{grow('Know what NAS is.', 'Score designs by speed and accuracy.', 'Build super networks.')}
{deep('why w = -0.07', '<p>MnasNet picked w so that doubling the latency costs about 5 percent of the reward: 2<sup>-0.07</sup> &asymp; 0.953. That matched what the authors saw in practice: a model twice as slow is typically about 5 percent more accurate. With this choice the search treats both as equally good, so it explores the trade off curve.</p>')}
''', kw=['beginner', 'expert', 'Pareto', 'trade off curve'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>NAS</b>: automatic design from a search space, a search strategy and an evaluation (Zoph and Le 2017).',
    '<b>Space</b>: choices<sup>stages</sup> explodes, so you search, never list.',
    '<b>Hardware aware</b>: MnasNet reward = ACC &times; (LAT / T)<sup>w</sup>, w = -0.07. Lookup tables predict latency.',
    '<b>Cheap NAS</b>: weight sharing, DARTS, ProxylessNAS, Once for All.',
    '<b>Practice</b>: search a few knobs of a proven family with Optuna and confirm on the device.'],
    'Compression 1.1: quantisation from first principles.')}
{files('Two tasks: count a search space and compute the MnasNet reward.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'NAS stands for', ['Network attached storage', 'Neural architecture search', 'New AI system', 'No accuracy score'], 1, 'Here it is about networks.', 'Automatic design of model structure.')
K.quiz('e', 'The search space is', ['The hard disk', 'The menu of allowed network designs', 'The GPU', 'The test set'], 1, 'Allowed choices.', 'Depth, width, kernels and more.')
K.quiz('e', 'MnasNet measured latency on', ['A calculator', 'Real Pixel phones', 'A supercomputer only', 'Nothing'], 1, 'Real devices.', 'Hardware aware NAS.')
K.quiz('m', 'A latency lookup table', ['Stores accuracy', 'Stores measured times of each block type so you can add them up for any network', 'Is a database of users', 'Replaces training'], 1, 'Add up blocks.', 'ProxylessNAS made it popular.')
K.quiz('m', 'In the MnasNet reward with w = -0.07, a model slower than the target', ['Gets a higher reward', 'Gets a slightly lower reward', 'Is removed', 'Gets zero'], 1, 'Soft penalty.', '(LAT/T) above 1 raised to a negative power is below 1.')
K.quiz('m', 'Weight sharing makes NAS cheaper because', ['It removes the GPU', 'Candidates reuse one trained super network instead of training from zero', 'It uses fewer layers', 'It skips testing'], 1, 'Shared weights.', 'One training for many candidates.')
K.quiz('m', 'DARTS searches with', ['Random guesses', 'Gradients over soft operation weights', 'Only humans', 'Lookup tables'], 1, 'Differentiable.', 'A few GPU days.')
K.quiz('h', 'Once for All lets you', ['Train once and pick a sub network per device without retraining', 'Train a new model per device', 'Skip quantisation', 'Avoid testing'], 0, 'Specialise in minutes.', 'MIT, ICLR 2020.')
K.quiz('h', 'Why not trust FLOPs as the latency in NAS?', ['FLOPs are always right', 'Memory traffic, op support and fusion make latency differ from FLOPs on real chips', 'FLOPs are illegal', 'They are too small'], 1, 'Hardware effects.', 'MnasNet measured real time.')
K.quiz('h', 'MCUNet searched', ['Only accuracy', 'The network and its memory plan together to fit microcontroller SRAM', 'Cloud servers', 'Only kernels'], 1, 'Joint search.', 'NeurIPS 2020.')
K.quiz('x', 'Interview: your team has a week to find a faster model for three phone tiers. Plan?', ['Full NAS from scratch', 'Use a proven family, build latency tables on one phone per tier, search width, input size and depth with Optuna and the MnasNet reward, retrain the top few, confirm on each phone', 'Pick the biggest model', 'Guess'], 1, 'Cheap, hardware aware search.', 'Confirm on real devices.')

K.calc('e', '3 depths, 3 widths and 2 kernels per stage. How many choices per stage?', '18', 'Multiply.', ['3 &times; 3 = 9.', '9 &times; 2.', eq('18 choices')], check=18)
K.calc('e', 'With 18 choices per stage and 3 stages, how many networks?', '5832', '18 cubed.', ['18 &times; 18 = 324.', '324 &times; 18.', eq('5,832')], check=5832)
K.calc('m', 'Blocks take 0.21, 0.30 and 0.41 ms, used 2, 1 and 3 times. Predicted latency in ms? (2 decimals)', '1.95', 'Sum of count times time.', ['2 &times; 0.21 = 0.42.', '1 &times; 0.30 = 0.30 and 3 &times; 0.41 = 1.23.', eq('0.42 + 0.30 + 1.23 = 1.95')], check=1.95)
K.calc('m', 'Accuracy 0.75, latency equal to the target, w = -0.07. Reward? (2 decimals)', '0.75', '1 to any power is 1.', ['LAT / T = 1.', '1<sup>-0.07</sup> = 1.', eq('0.75 &times; 1 = 0.75')], check=0.75)
K.calc('h', 'Accuracy 0.78, latency twice the target, w = -0.07. Reward? (3 decimals)', '0.743', '2 to the power -0.07.', ['2<sup>-0.07</sup> &asymp; 0.9526.', '0.78 &times; 0.9526.', eq('&asymp; 0.743')], check=0.7430, tol=0.001)
K.calc('h', 'Which reward is higher: 0.75 at the target, or 0.78 at twice the target? Answer 1 for the first, 2 for the second.', '1', 'Compare 0.75 and 0.743.', ['First: 0.750.', 'Second: 0.743.', eq('0.750 is higher, so the answer is 1')], check=1)

K.assign('reward', 'e', 'MnasNet reward',
         '<p>Write <code>reward(acc, lat, target, w)</code> returning acc &times; (lat / target)<sup>w</sup>, rounded to 4 decimals.</p>',
         '''
def reward(acc, lat, target, w):
    # your code here
    pass
''', [('reward(0.75, 80, 80, -0.07)', 0.75), ('reward(0.78, 160, 80, -0.07)', 0.7431), ('reward(0.7, 40, 80, -0.07)', 0.7348)],
         '''
def reward(acc, lat, target, w):
    return round(acc * (lat / target) ** w, 4)
''', 'One line with the power operator.', '<p>A faster model than the target gets a small bonus.</p>')
K.assign('lutlat', 'm', 'Latency from a lookup table',
         '<p>Write <code>predict(arch, lut)</code>. arch is a list of (depth, width, kernel) per stage. lut maps (width, kernel) to the ms of one block. Return the total, depth times block time summed over stages, rounded to 2 decimals.</p>',
         '''
def predict(arch, lut):
    # your code here
    pass
''', [('predict([(1, 16, 3), (1, 24, 3)], {(16, 3): 0.21, (24, 3): 0.30})', 0.51), ('predict([(2, 32, 5), (3, 16, 5)], {(32, 5): 0.7, (16, 5): 0.34})', 2.42), ('predict([], {})', 0)],
         '''
def predict(arch, lut):
    return round(sum(d * lut[(w, k)] for d, w, k in arch), 2)
''', 'Sum depth times the table value.', '<p>Fast to compute for millions of candidates, but always confirm on the device.</p>')

K.must('NAS', 'Search space, search strategy, evaluation. Zoph and Le 2017 used 800 GPUs. Today it is far cheaper.')
K.must('Space', 'Designs = choices<sup>stages</sup>, too many to list, built from proven blocks.')
K.must('Hardware aware', 'MnasNet: reward = ACC &times; (LAT/T)<sup>w</sup>, w = -0.07, latency measured on Pixel phones. Lookup tables predict latency.')
K.must('Cheap NAS', 'Weight sharing super networks, DARTS (gradients), ProxylessNAS, Once for All (train once, specialise per device).')
K.must('Practice', 'Search a few knobs of MobileNet or EfficientNet with Optuna, score by accuracy and device latency, confirm on the device.')

T = K.topic(
    slug='ea-nas', topic='ea-nas', step=(2, 'Learning to be small', 'ea-s2', 'Teach small models from big ones, and let computers search for good small designs.', 'Small models'),
    title='Neural architecture search: finding fast designs for each device', short='Architecture search', badge='2.2', minutes=45,
    lead='How computers design networks, search spaces and strategies, hardware aware search with the MnasNet reward and latency lookup tables, the ideas that made NAS cheap such as weight sharing, DARTS and Once for All, and practical searches with Optuna.',
    desc='neural architecture search, NAS, search space, MnasNet, hardware aware NAS, latency lookup table, ProxylessNAS, NetAdapt, DARTS, Once for All, weight sharing, MCUNet, Optuna',
    summary='Search spaces, hardware aware rewards, lookup tables and cheap NAS methods.',
    keywords=['neural architecture search', 'MnasNet', 'Once for All', 'latency lookup table'],
    recap='<p>Let the computer search, but score every design by measured speed on the target device as well as accuracy, and confirm the winner on the real hardware.</p>',
    added='2026-12-07')
