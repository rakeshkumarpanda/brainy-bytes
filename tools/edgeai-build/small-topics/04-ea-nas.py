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
<h3>Who finds the best recipe for pancakes</h3>
<p>You want to find the best pancake. Flour, milk, eggs, sugar, heat, time. You could think about it. You could also make a list of all the possibilities, and somebody bakes one after another, writes down how it tasted, and tries things that are similar to the best ones so far. After a hundred pancakes this person has found something that you would not have thought of.</p>
<p>So far, human beings have thought up the networks. How many layers? How wide? Windows of 3 by 3 or 5 by 5? Neural architecture search, NAS for short, leaves the trying out to a computer.</p>
{wwh('Neural architecture search is an automatic way to choose a network’s layers, sizes and connections from a large set of options.',
     'The best design for a phone NPU differs from the best one for a GPU or a microcontroller. Hand design for every device is slow, and computers can explore millions of options.',
     'Define a search space, a search strategy and a way to score each candidate, including its measured or predicted latency on the target device.')}
<h3>The most expensive pancakes in the world</h3>
<p>In 2017 Barret Zoph and Quoc Le published how they had done it. One network suggested other networks. Each was trained, tested, and the result went back as praise or blame. It worked. It needed 800 graphics cards for weeks. Every single pancake was baked completely and then thrown away.</p>
<p>For most people the matter was closed with that. Then something happened that is typical of technology. Others asked: do we really have to bake each one to the end? Is it perhaps enough to taste the batter? In a few years the costs fell by a factor of several thousand. This chapter tells you how.</p>
{table(['Part of NAS', 'Question it answers', 'Examples'], [
    ['Search space', 'Which designs are allowed?', 'Depth, width, kernel size, expansion ratio per stage'],
    ['Search strategy', 'How do we pick the next design to try?', 'Random, evolution, reinforcement learning, gradients (DARTS)'],
    ['Evaluation', 'How good is a design, and how fast?', 'Short training, weight sharing, latency lookup tables, real device runs']])}
<p>The three lines are the three questions that every search has to answer. What may be tried at all? How do I choose the next one? And how do I recognise whether it is good without paying the full price? If you remember these three questions, you can sort every paper on this subject.</p>
''', kw=['neural architecture search', 'NAS', 'AutoML', 'search space', 'search strategy', 'Zoph and Le'])

K.lesson('space', 'The search space', f'''
<h3>The menu</h3>
<p>A chef who may use anything at all, including gravel and soap, needs a long time. So you give them a list: these twelve ingredients, in these amounts. The list is called the search space.</p>
<p>For telephones one takes building blocks that have proved themselves, such as the block from MobileNet V2 from the previous chapter. For each section of the network the computer may choose: how many blocks, 1, 2 or 3? How wide, 16, 24 or 32? Which window, 3 or 5? That is 3 × 3 × 2 = 18 possibilities for one section.</p>
{fx('Size of a layer wise search space', 'designs = (choices per stage)<sup>stages</sup>', '18 choices and 20 stages gives about 1.3 &times; 10<sup>25</sup>.', key=True)}
{run('space')}
<p>With three sections it is 18 × 18 × 18 = 5,832. One could still try these if each took a minute, that would be four days. With 20 sections it is 18²⁰, a 1 with 25 zeros. For comparison: the number of grains of sand on all the beaches of the earth is estimated at about a 7 with 18 zeros. You would have more than a million networks for each grain.</p>
<h3>Less is more</h3>
<p>From this follows something that beginners do not expect. The most important decision is not made by the computer. It is made by you when you write the list. If the list contains only sensible things, then even choosing at random gives you something useful. Studies have shown that in well-built search spaces random search is astonishingly close to the clever methods.</p>
<p>So put in what you know. If your NPU does not like windows of 5 by 5, delete them, and half of all the possibilities are gone. If the memory is enough for at most 48 sheets, do not allow 64. Each deleted line halves or thirds the space, without a single minute of computing.</p>
''', kw=['search space', 'blocks', 'stages', 'combinatorial explosion', 'cells'])

K.lesson('latency', 'Searching for speed on a real device', f'''
<h3>The right question</h3>
<p>At first the computers searched for the most accurate network. They found monsters. Then for one with few multiplications. That was better, but you know the problem: few multiplications are not always fast.</p>
<p>In 2019 a team at Google did the obvious thing. It put a row of telephones on a table, ran every candidate on them and used the stopwatch. The name of the project was MnasNet.</p>
<p>But now you have two aims, accuracy and speed. How do you turn them into one mark?</p>
{fx('MnasNet reward', 'reward = ACC(m) &times; ' + '[ ' + frac('LAT(m)', 'T') + ' ]<sup>w</sup>, w = -0.07', 'T is the target latency. Slower than T lowers the reward.', key=True)}
<p>Let us calculate with it. The target T is 2.5 milliseconds. Network A: accuracy 0.76, 2.5 milliseconds. The fraction is 1, and 1 to the power of anything is 1. Mark 0.76. Network B: 0.77 and 5 milliseconds, so twice as slow. 2⁻⁰·⁰⁷ = 0.953. 0.77 × 0.953 = 0.734. B loses although it is more accurate. Network C: 0.75 and 1.25 milliseconds. 0.5⁻⁰·⁰⁷ = 1.050. 0.75 × 1.050 = 0.787. C wins.</p>
<p>So what does the −0.07 mean? It is an exchange rate. Twice as slow costs about 5 per cent of the mark. Whoever is twice as slow must therefore be about 5 per cent more accurate in order to be equally good. You can change the rate. With −0.3 speed is much more expensive, with 0 it is free.</p>
<h3>The price list</h3>
<p>A telephone on the table is honest but slow. Every candidate has to be installed, started, measured fifty times. Then somebody had an idea that you know from the builder&rsquo;s merchant. The customer does not get a complete house as a sample in order to find out the price. There is a price list for each part, and one adds up.</p>
{fx('Latency lookup table', 'LAT(m) &asymp; &Sigma;<sub>blocks</sub> LUT[block type, size]', 'Measured once per device, added up for any candidate.')}
{run('lut')}
<p>You measure each kind of block once on the telephone and write it down. This is called a lookup table. A new network with 12 blocks? Add up 12 numbers, finished, in a millionth of a second. The program does it for three networks: 0.92, 2.28 and 4.68 milliseconds.</p>
<p>This is not completely exact, since the parts influence one another a little. But it is right to within a few per cent, and that is enough for choosing. At the end the best three are measured properly.</p>
{viz('eanas')}
<p>The animation shows a small evolution. In every generation the four best survive, are changed a little, and the next round begins. In generation 0 the best has 76.6 per cent and 3.42 milliseconds, mark 0.7490. In generation 1 there is one with only 75.6 per cent that is much faster, 2.57. Mark 0.7548, so it is ahead. In the end the winner has 77.1 per cent at 2.95 milliseconds.</p>
<p>Notice that it is slower than the target of 2.5. This is not a mistake. The weight of −0.07 only makes being too slow a little more expensive and does not forbid it. Take the second suggestion, w = 0. Now nobody pays for time any more, and the networks grow and grow. Then the third, with a strict target. You will see that the winner is quite a different one each time. So the search finds exactly what you reward. If you reward the wrong thing, you will get a perfect wrong network.</p>
{run('search')}
<p>The program does the same with other random numbers. In generation 0 the best is 2.32 milliseconds fast, in generation 5 it is 4.02 with 78.1 per cent. The mark rose from 0.7553 to 0.7559. This is hardly anything. All of these networks are equally good for the mark. In such a case somebody has to decide: do I prefer the fast one or the accurate one? The computer has narrowed it down. The choice is yours.</p>
''', kw=['MnasNet', 'hardware aware NAS', 'latency lookup table', 'ProxylessNAS', 'NetAdapt', 'reward', 'target latency'])

K.lesson('cheap', 'Making search cheap', f'''
<h3>Not baking every pancake to the end</h3>
<p>The expensive part was the training. Three ideas made it cheap.</p>
<p>The first idea: sharing. Imagine one large kitchen in which all the ingredients for all the recipes are already prepared. If you want to try a new recipe, you take what you need from there. You build one huge network that contains all the possible networks as parts, and train it once. A candidate borrows its weights from it. The result is not as good as if it had been trained by itself. But for comparing &ldquo;is A better than B?&rdquo; it is usually enough.</p>
<p>The second idea: turning a choice into a slider. Instead of deciding &ldquo;3 by 3 or 5 by 5&rdquo;, you take both, with a slider in between: 60 per cent of one, 40 of the other. Sliders can be learned in the same way as weights. At the end you look at which one is pushed further up and delete the other. This is the method DARTS of 2019, and it needed a few days with one graphics card instead of weeks with hundreds.</p>
<p>The third idea goes furthest. In 2020 a team at MIT trained one single network in such a way that all its parts work well by themselves. It is called Once for All. For each new telephone you only pull out the right part, in minutes, without any training.</p>
{table(['Method (year)', 'Strategy', 'Cost'], [
    ['NAS with RL (2017)', 'A controller network proposes designs, rewarded by accuracy', '800 GPUs'],
    ['AmoebaNet (2019)', 'Evolution: mutate the best designs, keep the fittest', 'Hundreds of TPUs'],
    ['DARTS (2019)', 'Continuous relaxation, learn operation weights by gradient', 'A few GPU days'],
    ['ProxylessNAS (2019)', 'Search directly on the target with latency loss', 'About 200 GPU hours'],
    ['Once for All (2020)', 'Train one super network, then pick sub networks per device', 'Train once, specialise in minutes']])}
<h3>What this means in money</h3>
<p>Let us calculate roughly. 800 graphics cards for four weeks are 800 × 672 = 537,600 hours. At 2 dollars an hour that is over a million. DARTS with 4 days: 96 hours, so about 200 dollars. Between them lie two years of thinking. It is one of the nicest examples of how a better idea beats more machines.</p>
{gotcha('Trusting a latency predictor without checking. Lookup tables miss effects such as caching, fusing of layers and thermal throttling. Always time the final pick on the real device.')}
<p>There is a catch with all of them. A cheap assessment is less exact. It can happen that the candidate that came first with borrowed weights is only seventh after real training. This is why nobody blindly takes the first one. You take the first ten, train them properly, and only then decide. You know this from job applications: the file reduces a hundred to five, and then you talk to people.</p>
''', kw=['weight sharing', 'super network', 'DARTS', 'differentiable search', 'Once for All', 'evolution', 'AmoebaNet'])

K.lesson('practice', 'NAS and tuning in your own projects', f'''
<h3>What you will really do</h3>
<p>Now to be honest: you will probably never carry out a large architecture search. You will do its little sister, and that is worth learning.</p>
{steps('A hardware aware search on a budget', [
    'Fix the family, for example MobileNet V3 blocks.',
    'Choose a few knobs: width multiplier, input size, depth per stage.',
    'Measure a latency lookup table on the target phone once.',
    'Run 50 to 200 trials with Optuna, each a short training run, scored with the MnasNet style reward.',
    'Retrain the top 3 fully and time them on the device.',
    'Ship the best, then quantise it.'])}
<p>Three knobs instead of a million possibilities. Suppose width 0.5, 0.75 or 1.0, picture 160, 192 or 224, and depth in two stages. That is 18 combinations. If each training run takes 20 minutes, all of them are done in six hours. Overnight, on one single computer.</p>
<p>With five knobs with four stages each it would be 1,024, so two weeks. Here a tool such as Optuna helps. It begins by chance, and after 20 attempts it has a feeling for where it is worth going on. After 80 attempts it has usually found something that is almost as good as the best of all 1,024.</p>
<h3>A look at the results</h3>
<p>When everything is finished, draw it. Milliseconds to the right, accuracy upwards, one dot for each network. Now you see a cloud with an upper left edge. On this edge lie the networks for which it is true that nobody is both faster and more accurate. This edge is called the Pareto front.</p>
<p>Everything below it can be forgotten at once. On the edge you walk along with your finger and look for the bend. At first each additional millisecond brings a lot, then hardly anything. At the bend is usually the right one. And such a picture has one more advantage: you can show it to your boss, and they understand it without knowing a single word from this chapter. &ldquo;For one millisecond more we get two per cent. After that it brings nothing more.&rdquo;</p>
<h3>Tiny devices</h3>
<p>On a microcontroller there is a special difficulty. There it is not the total size that decides but the fullest moment: at which layer do the most numbers have to be held at the same time? The project MCUNet from MIT therefore searched for two things together, the network and the plan of how the memory is used. For example it calculates the first, large layers piece by piece, as one cleans a large window with a small cloth. In this way something fits in 256 kilobytes that did not fit before.</p>
{see('machine-learning', 'ml-tuning', 'Tuning and calibration', 'The Machine Learning subject explains grid, random and Bayesian search, the same tools used for small scale NAS.')}
''', kw=['Optuna', 'KerasTuner', 'hyperparameter search', 'MCUNet', 'practical NAS', 'trials'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A computer tries many model shapes and keeps the one that is both smart and fast on your phone.</p>',
    '<p>Search space, strategy, evaluation, the MnasNet reward, lookup tables.</p>',
    '<p>Optuna searches over width, depth and resolution with device latency in the score, retraining the top candidates.</p>',
    '<p>Weight sharing super networks, Once for All, joint search of model and memory plan as in MCUNet.</p>')}
{grow('Know what NAS is.', 'Score designs by speed and accuracy.', 'Build super networks.')}
{deep('why w = -0.07', '<p>MnasNet picked w so that doubling the latency costs about 5 percent of the reward: 2<sup>-0.07</sup> &asymp; 0.953. That matched what the authors saw in practice: a model twice as slow is typically about 5 percent more accurate. With this choice the search treats both as equally good, so it explores the trade off curve.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The computer finds the perfect network, so I need no knowledge of my own.&rdquo; It finds the best one on your list, for your mark, on your telephone. All three come from you. A search with a bad list is a very quick way to a bad result.</p>
''', kw=['beginner', 'expert', 'Pareto', 'trade off curve'])

K.lesson('recap', 'Chapter summary', f'''
<p>Calculate the mark for two networks with target 10 milliseconds and w = −0.07. The first: 0.80 at 20 milliseconds. The second: 0.77 at 10. You should get 0.762 and 0.770. So the second one wins, narrowly. Then ask yourself whether you would have decided in the same way. If not, the weight does not suit you, and this is precisely what you must notice before the search begins.</p>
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
