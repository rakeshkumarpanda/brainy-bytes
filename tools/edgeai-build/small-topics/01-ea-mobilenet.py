# Small models 1.1: efficient network design. Checked against Iandola et al., SqueezeNet (2016), Howard et al.,
# MobileNets (April 2017: depthwise separable convolutions, width and resolution multipliers, 4.2M parameters, 569M
# mult adds, 70.6 percent ImageNet top 1), Sandler et al., MobileNetV2 (2018: inverted residuals and linear
# bottlenecks, 3.4M parameters, 300M mult adds, 72.0 percent), Howard et al., Searching for MobileNetV3 (2019: h-swish,
# squeeze and excitation, found with MnasNet and NetAdapt), Tan and Le, EfficientNet (2019: compound scaling with
# alpha 1.2, beta 1.1, gamma 1.15, B0 has 5.3M parameters and 77.1 percent), Zhang et al., ShuffleNet (2017), and Qin
# et al., MobileNetV4 (2024: the Universal Inverted Bottleneck and Mobile MQA).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-mobilenet')
K = Kit()

K.code('cost', r'''
# Multiply adds of a normal 3x3 convolution versus a depthwise separable one
def standard(DF, M, N, K=3):
    return DF * DF * M * N * K * K

def separable(DF, M, N, K=3):
    depthwise = DF * DF * M * K * K       # one small filter per input channel
    pointwise = DF * DF * M * N           # a 1x1 convolution mixes the channels
    return depthwise + pointwise

for DF, M, N in [(112, 32, 64), (56, 128, 128), (14, 512, 512)]:
    s, d = standard(DF, M, N), separable(DF, M, N)
    print(f"{DF:3d}x{DF:<3d} {M:3d}->{N:3d}: standard {s/1e6:7.1f} M, separable {d/1e6:6.1f} M, {s/d:4.1f} times less")
''')

K.code('dw', r'''
# A depthwise separable convolution written out in NumPy, on a tiny 5x5 picture with 2 channels
import numpy as np

rng = np.random.default_rng(0)
x = rng.integers(0, 4, size=(2, 5, 5)).astype(float)     # channels, height, width
dw = rng.integers(-1, 2, size=(2, 3, 3)).astype(float)   # one 3x3 filter per channel
pw = np.array([[1.0, -1.0], [0.5, 0.5], [2.0, 0.0]])     # 1x1 mixing: 3 outputs from 2 channels

def depthwise(x, f):
    C, H, W = x.shape
    out = np.zeros((C, H - 2, W - 2))
    for c in range(C):
        for i in range(H - 2):
            for j in range(W - 2):
                out[c, i, j] = (x[c, i:i + 3, j:j + 3] * f[c]).sum()
    return out

d = depthwise(x, dw)
y = np.einsum("oc,chw->ohw", pw, d)            # the pointwise step mixes the channels at every pixel
print("after depthwise:", d.shape, " after pointwise:", y.shape)
print(y[0])
''')

K.code('scale', r'''
# EfficientNet compound scaling: grow depth, width and resolution together by one knob phi
alpha, beta, gamma = 1.2, 1.1, 1.15          # found by a small grid search on the B0 network
print("alpha * beta^2 * gamma^2 =", round(alpha * beta**2 * gamma**2, 3), "(close to 2, so FLOPs double per step)")
for phi in range(0, 4):
    d, w, r = alpha**phi, beta**phi, gamma**phi
    flops = d * w**2 * r**2
    print(f"phi={phi}: depth x{d:.2f}  width x{w:.2f}  resolution x{r:.2f} ({round(224 * r)} px)  FLOPs x{flops:.1f}")
''')

K.lesson('why', 'Why design small models', f'''
<h3>Two ways to a small rucksack</h3>
<p>You are going on a hike. The first way: you pack everything that you have, notice that the rucksack weighs 20 kilos, and then throw things out until you can lift it. The second way: you buy a light tent, a light sleeping bag, a light stove from the beginning. In the end both rucksacks weigh 8 kilos. In the second one is everything that you need. In the first one there is half a heavy tent.</p>
<p>In the same way there are two ways to a small model. One can train a large one and then shrink it. That comes in the section on compression. Or one builds it light from the first layer. This chapter is about the second way. The best teams do both, one after the other.</p>
{wwh('Efficient architectures are neural network designs that reach good accuracy with far fewer operations and weights, such as SqueezeNet, MobileNet, ShuffleNet and EfficientNet.',
     'A phone or camera has a small budget of time, memory and energy. Shrinking a huge model later loses accuracy. A smart design starts small.',
     'Replace expensive layers with cheaper ones that do almost the same job (depthwise separable convolutions, bottlenecks), and scale the network in a balanced way.')}
<h3>How the first ones looked</h3>
<p>In 2014 a network called VGG became famous because it recognised things in photos very well. It had 138 million weights. As 32 bit numbers that is 552 megabytes, for a program that says &ldquo;cat&rdquo;. For a single photo it had to multiply and add 15.3 billion times. On a computer with a large graphics card this was no problem. On the telephones of that time it would have taken many seconds and made the battery hot.</p>
<p>In April 2017 a team at Google published a network with a completely different aim. Its name says it: MobileNet. It was to run on a telephone.</p>
{table(['Model (year)', 'Weights', 'Multiply adds per image', 'ImageNet top 1'], [
    ['VGG-16 (2014)', '138 million', 'about 15.3 billion', 'about 71.5 percent'],
    ['MobileNet V1 (2017)', '4.2 million', '569 million', '70.6 percent'],
    ['MobileNet V2 (2018)', '3.4 million', '300 million', '72.0 percent'],
    ['EfficientNet-B0 (2019)', '5.3 million', 'about 390 million', '77.1 percent']])}
<p>Compare the first two lines. 138 million weights against 4.2 million, that is 33 times fewer. 15.3 billion operations against 569 million, 27 times fewer. And the accuracy? 71.5 against 70.6. So for less than one percentage point one got a rucksack that weighs almost nothing. The third and fourth line show that things then went on: even less work and better results at the same time.</p>
<p>&ldquo;Top 1&rdquo; means that the network has to name the right one among 1,000 kinds of things at the very first attempt. Somebody who guesses is right once in a thousand times. So 72 per cent is a lot, even if it does not sound like it.</p>
<p>How is this possible? Where was all the unnecessary weight? This is the question of the next lesson, and the answer is surprisingly simple.</p>
''', kw=['efficient architecture', 'SqueezeNet', 'MobileNet', 'VGG', 'ImageNet', 'small by design'])

K.lesson('dwsep', 'Depthwise separable convolutions', f'''
<h3>What a convolution really does</h3>
<p>First we need to understand what a layer in such a network does. Imagine a photo as a sheet of squared paper, one number in each square. A filter is a small window of 3 by 3 squares with 9 weights. You lay it on the picture, multiply every number by the weight above it, add everything up and write the result on a new sheet. Then you move the window one square to the right. In this way a filter finds edges, for example: where it is dark on the left and light on the right, the sum becomes large.</p>
<p>But a picture does not have just one sheet. At the beginning there are three, red, green and blue. Deeper in the network there are 64 or 512, and each one shows where a certain pattern was found: here are edges, here is fur, here are round things. These sheets are called channels.</p>
<p>A normal convolution takes a window that goes through all the sheets at once. With 64 sheets one window has 3 × 3 × 64 = 576 weights. And it makes only a single new sheet. If you want 64 new ones, you need 64 such windows.</p>
<h3>Two jobs at once</h3>
<p>So the window does two things in one go. It looks at the neighbours (what is to the left and right of this dot?), and it mixes the sheets (fur and round and ears together makes a cat). Does it have to be one single step?</p>
<p>Think of a kitchen in which 64 cooks each cook one soup from 64 vegetables. Everybody cuts all 64 vegetables for themselves. So each carrot is cut 64 times. Now somebody says: &ldquo;Why don&rsquo;t we cut everything once, and then each of you takes what you need?&rdquo;</p>
<p>This is the entire idea. First step: each sheet gets its own small window, which only looks at neighbours on this one sheet. That is called depthwise. Second step: a window of 1 by 1 dot, which only mixes the sheets at this one place. That is called pointwise. Both together are called a depthwise separable convolution.</p>
{fx('Cost of a standard convolution', 'D<sub>F</sub> &times; D<sub>F</sub> &times; M &times; N &times; D<sub>K</sub> &times; D<sub>K</sub>', 'D<sub>F</sub> picture size, M input channels, N output channels, D<sub>K</sub> filter size.')}
{fx('Cost of a depthwise separable convolution', 'D<sub>F</sub><sup>2</sup> &times; M &times; D<sub>K</sub><sup>2</sup> + D<sub>F</sub><sup>2</sup> &times; M &times; N', 'Depthwise part plus pointwise part.')}
<p>Do not be afraid of the letters. In both formulas you count multiplications. D<sub>F</sub> × D<sub>F</sub> is the number of dots in the picture, and at each of them you do the work once.</p>
{fx('How much cheaper', 'ratio = ' + frac('1', 'N') + ' + ' + frac('1', 'D<sub>K</sub><sup>2</sup>'), 'For 3 by 3 filters and many channels this is about 1/9.', key=True)}
{viz('eadwsep')}
<p>Go through the animation with a pencil. The picture has 56 × 56 = 3,136 dots, 64 sheets go in and 64 come out. The normal way: 3,136 × 64 × 64 × 9 = 115.6 million. The new way: cutting is 3,136 × 64 × 9 = 1.8 million, mixing is 3,136 × 64 × 64 = 12.8 million. Together 14.65. Divide: 115.6 ÷ 14.65 = 7.9.</p>
<p>Look at which part is large now. Cutting makes up only an eighth of the work, and mixing is the rest. This is why almost all later improvements try to make the mixing cheaper.</p>
<p>Then take the second suggestion, a first layer with only 3 sheets at the input. It still saves, but the third example with 512 sheets and larger windows saves far more. The formula tells you why: 1/N + 1/K². With many sheets the first part disappears, and with 3 by 3 windows about 1/9 remains. More than nine times cannot be gained with it. With 5 by 5 windows the limit is 25.</p>
{run('cost')}
<p>The program calculates three layers from a real network. The savings are 7.9, 8.4 and 8.8 times. You see how it approaches the nine as the number of sheets grows, and never reaches it.</p>
{run('dw')}
<p>And here the two steps are written out in full. From 2 sheets of 5 by 5 the first step makes 2 of 3 by 3. They became smaller because the window cannot stand over the edge. The second step makes 3 sheets out of 2. Both programs are only a few lines long. If you want to understand it properly, take the number 4 at the top left of the output, print the two sheets before it and check it by hand: it is the value on the first sheet minus the value on the second, since the first row of the mixing table is 1 and −1.</p>
<h3>Is it really the same</h3>
<p>No. The two small steps together can do less than the large one. A normal window could look for different neighbourhoods on every sheet for each output. The separated one looks for only one pattern per sheet. One gives up some freedom. The measurements showed that hardly anything is lost by this: about 1 per cent of accuracy for eight times less work. That is a deal that one makes with pleasure.</p>
''', kw=['depthwise convolution', 'pointwise convolution', 'depthwise separable', '1x1 convolution', 'multiply adds', 'MobileNet V1'])

K.lesson('knobs', 'Width and resolution knobs', f'''
<h3>A dimmer instead of a switch</h3>
<p>A lamp with a switch can be on or off. One with a dimmer fits every evening. MobileNet had two dimmers from the beginning, so that one need not invent a new network for each device.</p>
<p>The first is called alpha and makes every layer thinner. With alpha 0.5 there are 32 sheets instead of 64. What does that do to the work? In the mixing, which is the large part, both input and output are multiplied: 32 × 32 instead of 64 × 64, that is a quarter. So half the width costs only a quarter.</p>
<p>The second is called rho and makes the picture smaller. 112 instead of 224 dots on each side is a quarter of the dots, so also a quarter of the work. The number of weights stays the same, since the window is the same, it only has to be moved less often.</p>
{fx('Cost with the knobs', 'cost &asymp; &alpha;<sup>2</sup> &times; &rho;<sup>2</sup> &times; full cost', '&alpha; = 0.5 gives about a quarter of the work.', key=True)}
{table(['MobileNet V1 setting', 'Multiply adds', 'Weights', 'ImageNet top 1'], [
    ['1.0, 224 px', '569 million', '4.2 million', '70.6 percent'],
    ['0.75, 224 px', '325 million', '2.6 million', '68.4 percent'],
    ['0.5, 224 px', '149 million', '1.3 million', '63.7 percent'],
    ['1.0, 160 px', '290 million', '4.2 million', '67.2 percent']])}
<p>Let us check the formula with the table. Alpha 0.75: 0.75² = 0.5625, times 569 is 320. In the table it says 325. It fits almost exactly. The small difference comes from the part with the neighbours, which only falls by alpha and not by alpha squared. Resolution 160: (160 ÷ 224)² = 0.51, times 569 = 290. Exactly.</p>
<h3>Which of the two should you turn</h3>
<p>Compare the lines &ldquo;0.75 with 224&rdquo; and &ldquo;1.0 with 160&rdquo;. They cost about the same, 325 and 290 million. The first has 68.4 per cent, the second 67.2. The first needs 2.6 million weights, the second 4.2. So is thinner better than smaller? In this case yes.</p>
<p>But it depends on what you are looking for. If you want to recognise large things, such as &ldquo;is there a person in front of the door?&rdquo;, a small picture is enough. If you are looking for small things, a crack in a workpiece or a bird on a distant branch, then after shrinking there is simply nothing left of it. A bird of 12 dots becomes one of 6. No network in the world can find what is not in the picture. So first look at your pictures in small size with your own eyes. If you cannot recognise it any more, the network cannot either.</p>
''', kw=['width multiplier', 'resolution multiplier', 'alpha', 'rho', 'model family'])

K.lesson('v2v3', 'Inverted residuals, MobileNet V2, V3 and V4', f'''
<h3>Folding up the umbrella</h3>
<p>An umbrella is thin when you carry it, and it is wide when it is doing its work. The second MobileNet of 2018 does the same with its data. Between the blocks it keeps few sheets, for example 24. Inside the block it opens them out to 144, works, and folds them up again to 24.</p>
{steps('One MobileNet V2 inverted residual block', [
    'Input: a thin tensor, for example 24 channels.',
    'Expand with a 1x1 convolution to 6 &times; 24 = 144 channels, then ReLU6.',
    'Depthwise 3x3 convolution on the 144 channels, then ReLU6.',
    'Project back to 24 channels with a 1x1 convolution and no activation (the linear bottleneck).',
    'Add the input to the output (the residual shortcut), when the shapes match.'])}
<p>Why this effort? Between the blocks the data have to be stored, and storage is scarce on small devices. So keep them thin there. In the block one needs room so that the filters can find something. And because the wide part uses the cheap way of looking at neighbours, it costs little. Let us calculate it for one dot: opening out 24 × 144 = 3,456. Looking at neighbours 144 × 9 = 1,296. Folding up 144 × 24 = 3,456. Together 8,208. A normal 3 by 3 layer from 144 to 144 would be 186,624. That is 23 times as much.</p>
<p>The name for this is inverted residual. Older networks did it the other way round, thick outside and thin inside.</p>
<h3>The step without a brake</h3>
<p>After most layers there is an activation, a small rule such as &ldquo;everything negative becomes zero&rdquo;. It gives the network its power. But it also throws something away, namely everything that was below zero. In a wide layer this does not matter, since the information is in many sheets. In a thin one it can be lost for good. That is why there is no activation after folding up. This is called a linear bottleneck. It is a small detail, and without it the accuracy fell noticeably.</p>
{fx('h-swish (MobileNet V3)', 'h-swish(x) = x &times; ' + frac('ReLU6(x + 3)', '6'), 'A cheap version of swish that needs no exponential.')}
<p>The third version of 2019 brought a new activation. Try it with three numbers. x = −4: ReLU6(−1) = 0, so 0. x = 0: 0. x = 4: ReLU6(7) = 6, so 4 × 6 ÷ 6 = 4. And in between, at x = −1: ReLU6(2) = 2, so −1 × 2 ÷ 6 = −0.33. So small negative numbers are let through a little. This helps the learning, and it needs no expensive exponential function.</p>
{note('ReLU6 clips activations at 6. Small, bounded ranges are easier to store in 8 bit integers, which is why mobile networks use it.', 'tip')}
<p>This note is worth understanding, since it leads to the next section. If all the numbers lie between 0 and 6 and you have 256 steps for them, then each step is 6 ÷ 255 = 0.024 wide. That is fine enough. If a single number were 600, each step would have to be 2.35 wide, and all the small numbers would become one and the same. So whoever limits their numbers early on can store them in small form later.</p>
<p>The fourth version of 2024 has another aim: one block that runs well on every kind of chip, CPU, GPU and NPU. That is not self-evident. Some clever tricks are fast on one chip and slow on another.</p>
''', kw=['inverted residual', 'linear bottleneck', 'expansion factor', 'ReLU6', 'h-swish', 'squeeze and excitation', 'MobileNet V3', 'MobileNet V4', 'Universal Inverted Bottleneck'])

K.lesson('efficientnet', 'EfficientNet and compound scaling', f'''
<h3>Growing like a child</h3>
<p>Suppose that your device has more power than expected, and you want a better network. What do you make larger? You could make it deeper, with more layers. Or wider, with more sheets. Or you give it larger pictures.</p>
<p>A child does not grow only at the legs. Everything grows together, in a certain ratio. In 2019 Mingxing Tan and Quoc Le showed that it is the same with networks. If you increase only one of the three, it soon brings nothing more. If you increase all three in a fixed ratio, it goes on for a long time.</p>
<p>This makes sense. A larger picture has more dots, so the network needs more layers in order to see the whole thing. And in a larger picture there are finer details, so it needs more sheets for them.</p>
{fx('Compound scaling', 'depth = &alpha;<sup>&phi;</sup>, width = &beta;<sup>&phi;</sup>, resolution = &gamma;<sup>&phi;</sup>, with &alpha; &middot; &beta;<sup>2</sup> &middot; &gamma;<sup>2</sup> &asymp; 2', 'FLOPs grow by about 2<sup>&phi;</sup>.', key=True)}
{run('scale')}
<p>They tried it out and found the ratios: layers times 1.2, width times 1.1, picture times 1.15. All of this together is one step. How much more work is it? The layers count once. Width counts twice, as you know from the dimmer, and so does the picture. 1.2 × 1.1² × 1.15² = 1.92. So with every step the work roughly doubles.</p>
<p>With two steps the program shows: 1.44 times as deep, 1.21 times as wide, 296 dots instead of 224, and 3.7 times the work. Now you can plan. If your NPU still has room for four times the work, take step 2. If it is only twice, step 1. You need not search for weeks. You turn one single knob.</p>
{gotcha('Judging a model only by FLOPs. Depthwise convolutions have few FLOPs but move a lot of data, so on some GPUs and NPUs a model with more FLOPs and plainer layers runs faster. Always time it on the target device.')}
<h3>A word of caution</h3>
<p>EfficientNet looks excellent if you count multiplications. On some chips it is slower all the same than a network with more of them. How can this be? Looking at neighbours sheet by sheet needs few calculations but many trips to the memory. You remember the cook who waits for the vegetables. A few multiplications for each byte fetched, and the calculators stand idle. This is why there is a version for devices, EfficientNet-Lite, in which the parts that are unpopular with NPUs were taken out. So the number of multiplications is a clue. The stopwatch is the truth.</p>
''', kw=['EfficientNet', 'compound scaling', 'phi', 'depth', 'width', 'resolution', 'FLOPs versus latency'])

K.lesson('choose', 'Choosing a vision backbone for a device', f'''
<h3>You do not have to build it yourself</h3>
<p>After all this theory the practical truth: you will hardly ever design such a network yourself. You take a finished one that somebody has already trained with 1.3 million pictures, and teach it your own thing. This is called fine tuning.</p>
<p>It works because the first layers have learned something that everybody needs: edges, corners, surfaces, colours. Whether it is to tell dog breeds apart or faulty screws, the edges are the same. You replace only the last layer, the one that says &ldquo;cat, dog, car&rdquo;, with one that says &ldquo;fine, scratched, broken&rdquo;. Then you train for an hour with a few hundred pictures of your own.</p>
{table(['Device', 'Good choices', 'Why'], [
    ['Microcontroller', 'MobileNet V1 or V2 at width 0.25 to 0.35, MCUNet', 'Must fit in a few hundred KB of SRAM'],
    ['Phone', 'MobileNet V3 or V4, EfficientNet B0 to B2, EfficientNet-Lite', 'Fast int8 support on NPUs'],
    ['Laptop or AI PC', 'EfficientNet, ConvNeXt small, small vision transformers', 'More memory and bandwidth'],
    ['Jetson or Raspberry Pi with an accelerator', 'YOLO family detectors with efficient backbones', 'Real time video']])}
<h3>An hour with a real choice</h3>
<p>A factory wants to check screws, with a camera on a small board with a simple NPU. 10 screws per second go past. So there are 100 milliseconds for each, and 40 for the model.</p>
<p>You take three candidates and measure them on the real board, still without any training. MobileNet V3 small: 6 milliseconds. EfficientNet B0: 21. A small vision transformer: 180, since the NPU does not know two of its layers. The third is out. Then you fine tune the first two with 600 pictures. The small one finds 96.1 per cent of the faulty screws, the larger one 97.0. Is this 0.9 worth it?</p>
<p>You look at the mistakes. Most of them are scratches that are 4 dots long. So you give the small network a picture of 320 instead of 224. It now needs 12 milliseconds and finds 97.8. The better picture brought more than the better network. That happens often, and one only finds out if one looks at the mistakes instead of at the ranking.</p>
{see('computer-vision', 'cnns', 'Image classification and convolutional networks', 'The Computer Vision subject explains convolutions from the start. This chapter is about making them cheap.')}
{see('deep-learning', 'dl-cnn', 'Convolutional neural networks', 'The Deep Learning subject covers how CNNs are trained.')}
''', kw=['backbone', 'timm', 'model zoo', 'fine tuning', 'EfficientNet-Lite', 'MCUNet', 'transfer learning'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Some AI models are built small, like a compact car, so phones can run them fast.</p>',
    '<p>Depthwise plus pointwise convolutions, the 1/N + 1/9 ratio, width and resolution multipliers.</p>',
    '<p>Inverted residuals, h-swish, compound scaling, picking backbones by measured latency on the device.</p>',
    '<p>Designing blocks for NPU dataflows, memory traffic of depthwise layers, hybrid conv and attention blocks such as Mobile MQA.</p>')}
{grow('Know why small designs exist.', 'Count and compare layer costs.', 'Design blocks for a chip.')}
{deep('why depthwise layers can be slow', '<p>A depthwise layer does about 9 multiply adds per value it reads, so its arithmetic intensity is low. On wide GPUs and some NPUs it is memory bound. That is why later designs such as MobileNet V4 and many detection backbones use some full 3x3 convolutions where the chip is good at them.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;More weights mean a better model.&rdquo; VGG has 33 times as many weights as MobileNet and is hardly better, and EfficientNet B0 beats it clearly with a 26th of them. What counts is whether the weights are in the right place. A thick book is not automatically a good one.</p>
''', kw=['beginner', 'expert', 'arithmetic intensity', 'Mobile MQA'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a layer with 28 × 28 dots, 128 sheets in and 128 out, with 3 by 3 windows. Calculate both ways. You should get 115.6 million and 13.7 million, and a saving of 8.4. Then check it in the animation. If your numbers are right, you can now read every table about mobile networks.</p>
{recap([
    '<b>Small by design</b>: SqueezeNet 2016, MobileNet 2017, V2 2018, V3 2019, EfficientNet 2019, MobileNet V4 2024.',
    '<b>Depthwise separable</b>: depthwise 3x3 per channel plus pointwise 1x1. Cost ratio 1/N + 1/D<sub>K</sub><sup>2</sup>, about 1/9.',
    '<b>Knobs</b>: width &alpha; and resolution &rho;, cost about &alpha;<sup>2</sup> &rho;<sup>2</sup>.',
    '<b>V2 block</b>: expand 6x, depthwise, linear projection, residual. V3 adds h-swish and SE.',
    '<b>EfficientNet</b>: compound scaling 1.2, 1.1, 1.15. FLOPs are not latency: measure on the device.'],
    'Small models 1.2: small language models.')}
{files('Two tasks: count convolution costs and apply compound scaling.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'MobileNet was designed for', ['Big GPUs', 'Phones and small devices', 'Databases', 'Printing'], 1, 'The name says it.', 'Small and fast by design, 2017.')
K.quiz('e', 'A depthwise convolution', ['Mixes all channels', 'Applies one small filter per channel without mixing channels', 'Is a 1x1 filter', 'Has no weights'], 1, 'Per channel.', 'The pointwise step mixes them.')
K.quiz('e', 'A pointwise convolution is', ['A 3x3 filter', 'A 1x1 filter that mixes channels at each pixel', 'A pooling layer', 'An activation'], 1, '1x1.', 'It combines channels.')
K.quiz('m', 'For 3x3 filters and many channels, depthwise separable is about how many times cheaper?', ['2', '8 to 9', '100', '1'], 1, '1/N + 1/9.', 'With large N the 1/9 dominates.')
K.quiz('m', 'Width multiplier 0.5 makes the cost about', ['Half', 'A quarter', 'The same', 'Double'], 1, 'Alpha squared.', 'Input and output channels both shrink.')
K.quiz('m', 'An inverted residual block', ['Goes wide, narrow, wide', 'Goes narrow, expands, then projects back to narrow', 'Has no shortcut', 'Uses only 1x1 filters'], 1, 'Narrow ends.', 'MobileNet V2, 2018.')
K.quiz('m', 'Why ReLU6 in mobile networks?', ['It is newer', 'Bounded activations quantise well to 8 bits', 'It is slower', 'It removes weights'], 1, 'Range.', 'Values stay in 0 to 6.')
K.quiz('h', 'EfficientNet scales', ['Only depth', 'Depth, width and resolution together with fixed ratios', 'Only resolution', 'Nothing'], 1, 'Compound.', 'alpha 1.2, beta 1.1, gamma 1.15.')
K.quiz('h', 'A model with fewer FLOPs runs slower on an NPU. A likely reason?', ['FLOPs are wrong', 'Depthwise layers are memory bound or unsupported, so latency is not set by FLOPs alone', 'The NPU is broken', 'Too many weights'], 1, 'Memory traffic.', 'Measure on the device.')
K.quiz('h', 'MobileNet V1 at width 0.5 and 224 px has about', ['569 M mult adds', '149 M mult adds', '15 B mult adds', '1 M mult adds'], 1, 'About a quarter.', '149 M, 63.7 percent top 1.')
K.quiz('x', 'Interview: you need a plant disease classifier on low end Android phones. Approach?', ['Train VGG', 'Fine tune a pretrained MobileNet V3 or EfficientNet B0 on the plant photos, pick width and input size to meet the latency budget measured on the cheapest target phone, quantise to int8, check NPU op support', 'Use the cloud only', 'Design a new network from scratch'], 1, 'Pick, fine tune, measure.', 'Transfer learning from an efficient backbone.')

K.calc('e', 'A standard 3x3 convolution: 56x56 picture, 64 in, 64 out. How many million multiply adds? (1 decimal)', '115.6', 'DF&sup2; &times; M &times; N &times; 9.', ['56 &times; 56 = 3,136.', '3,136 &times; 64 &times; 64 = 12,845,056.', eq('&times; 9 &asymp; 115.6 million')], check=115.6, tol=0.05)
K.calc('e', 'The depthwise part of the same layer: how many million multiply adds? (2 decimals)', '1.81', 'DF&sup2; &times; M &times; 9.', ['3,136 &times; 64 = 200,704.', '&times; 9 = 1,806,336.', eq('&asymp; 1.81 million')], check=1.81, tol=0.01)
K.calc('m', 'The pointwise part of the same layer: how many million multiply adds? (2 decimals)', '12.85', 'DF&sup2; &times; M &times; N.', ['3,136 &times; 64 = 200,704.', '&times; 64 = 12,845,056.', eq('&asymp; 12.85 million')], check=12.85, tol=0.01)
K.calc('m', 'Using the ratio 1/N + 1/9 with N = 64, how many times cheaper is separable? (1 decimal)', '7.9', 'One over the ratio.', ['1/64 = 0.0156.', '1/9 = 0.1111, sum 0.1267.', eq('1 / 0.1267 &asymp; 7.9')], check=7.9, tol=0.05)
K.calc('h', 'Width 0.75 and resolution 192 of 224. What share of the full cost remains? (2 decimals)', '0.41', '&alpha;&sup2; &rho;&sup2;.', ['&alpha;&sup2; = 0.5625.', '&rho; = 192/224 = 0.857, &rho;&sup2; = 0.735.', eq('0.5625 &times; 0.735 &asymp; 0.41')], check=0.413, tol=0.01)
K.calc('h', 'EfficientNet with phi = 2: by how much is the resolution multiplied? (2 decimals)', '1.32', '1.15 squared.', ['&gamma; = 1.15.', '&gamma;<sup>2</sup> = 1.15 &times; 1.15.', eq('= 1.3225 &asymp; 1.32')], check=1.3225, tol=0.006)

K.assign('separable', 'e', 'Cost of a depthwise separable convolution',
         '<p>Write <code>sep_cost(DF, M, N, K)</code> returning the multiply adds of a depthwise separable convolution: DF&sup2; &times; M &times; K&sup2; plus DF&sup2; &times; M &times; N.</p>',
         '''
def sep_cost(DF, M, N, K):
    # your code here
    pass
''', [('sep_cost(56, 64, 64, 3)', 14651392), ('sep_cost(112, 32, 64, 3)', 29302784), ('sep_cost(7, 1024, 1024, 3)', 51831808)],
         '''
def sep_cost(DF, M, N, K):
    return DF * DF * M * K * K + DF * DF * M * N
''', 'Depthwise part plus pointwise part.', '<p>Compare with DF&sup2; &times; M &times; N &times; K&sup2; to see the saving.</p>')
K.assign('compound', 'm', 'Compound scaling',
         '<p>Write <code>scale(phi)</code> returning a list [depth, width, resolution in pixels] for EfficientNet scaling from B0: depth 1.2<sup>phi</sup> and width 1.1<sup>phi</sup> rounded to 2 decimals, resolution round(224 &times; 1.15<sup>phi</sup>).</p>',
         '''
def scale(phi):
    # your code here
    pass
''', [('scale(0)', [1.0, 1.0, 224]), ('scale(1)', [1.2, 1.1, 258]), ('scale(3)', [1.73, 1.33, 341])],
         '''
def scale(phi):
    return [round(1.2 ** phi, 2), round(1.1 ** phi, 2), round(224 * 1.15 ** phi)]
''', 'Raise each base to the power phi.', '<p>The real B1 to B7 sizes were rounded a little differently by the authors.</p>')

K.must('Why', 'Build small by design: SqueezeNet 2016, MobileNet 2017, V2 2018, V3 2019, EfficientNet 2019, MobileNet V4 2024.')
K.must('Depthwise separable', 'Depthwise D<sub>F</sub>&sup2;MD<sub>K</sub>&sup2; plus pointwise D<sub>F</sub>&sup2;MN. Ratio 1/N + 1/D<sub>K</sub>&sup2;, about 8 to 9 times cheaper for 3x3.')
K.must('Knobs', 'Width multiplier &alpha; and resolution multiplier &rho;: cost about &alpha;&sup2;&rho;&sup2;.')
K.must('Blocks', 'Inverted residual: expand about 6x, depthwise, linear projection, shortcut. ReLU6, h-swish, squeeze and excitation.')
K.must('EfficientNet', 'Compound scaling depth 1.2<sup>&phi;</sup>, width 1.1<sup>&phi;</sup>, resolution 1.15<sup>&phi;</sup>. FLOPs are not latency.')

T = K.topic(
    slug='ea-mobilenet', topic='ea-mobilenet', step=(1, 'Small by design', 'ea-s1', 'Network designs that are fast on devices, for images and for language.', 'Small models'),
    title='Efficient networks: MobileNet, EfficientNet and depthwise separable convolutions', short='MobileNet and EfficientNet', badge='1.1', minutes=55,
    lead='Why build small models by design, depthwise separable convolutions and how much work they save, width and resolution knobs, inverted residual blocks from MobileNet V2 to V4, EfficientNet compound scaling, and choosing a backbone for each device.',
    desc='MobileNet, depthwise separable convolution, pointwise convolution, width multiplier, inverted residual, linear bottleneck, ReLU6, h-swish, EfficientNet, compound scaling, SqueezeNet, MobileNet V4, backbone choice',
    summary='Depthwise separable convolutions, MobileNet V1 to V4 and EfficientNet scaling.',
    keywords=['MobileNet', 'depthwise separable convolution', 'EfficientNet', 'inverted residual'],
    recap='<p>Split a convolution into a per channel filter and a 1x1 mix and you save most of the work. Scale networks in a balanced way, and always time them on the real device.</p>',
    added='2026-12-07')
