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
{talk('The first deep networks that won the ImageNet contest, such as VGG in 2014, had over a hundred million weights and needed billions of operations per photo. They were built for big GPUs. In 2016 SqueezeNet showed AlexNet level accuracy with fifty times fewer weights. In April 2017 Google published MobileNets, designed from the start for phones. The idea of this chapter is simple: instead of shrinking a big model after training, build a model that is small and fast by design. Most of the phone camera features you use today run on descendants of MobileNet.')}
{wwh('Efficient architectures are neural network designs that reach good accuracy with far fewer operations and weights, such as SqueezeNet, MobileNet, ShuffleNet and EfficientNet.',
     'A phone or camera has a small budget of time, memory and energy. Shrinking a huge model later loses accuracy. A smart design starts small.',
     'Replace expensive layers with cheaper ones that do almost the same job (depthwise separable convolutions, bottlenecks), and scale the network in a balanced way.')}
{table(['Model (year)', 'Weights', 'Multiply adds per image', 'ImageNet top 1'], [
    ['VGG-16 (2014)', '138 million', 'about 15.3 billion', 'about 71.5 percent'],
    ['MobileNet V1 (2017)', '4.2 million', '569 million', '70.6 percent'],
    ['MobileNet V2 (2018)', '3.4 million', '300 million', '72.0 percent'],
    ['EfficientNet-B0 (2019)', '5.3 million', 'about 390 million', '77.1 percent']])}
''', kw=['efficient architecture', 'SqueezeNet', 'MobileNet', 'VGG', 'ImageNet', 'small by design'])

K.lesson('dwsep', 'Depthwise separable convolutions', f'''
{talk('A normal convolution does two jobs at once. It looks at a small neighbourhood of pixels, and it mixes all the input channels into each output channel. MobileNet splits these two jobs. First a depthwise convolution: one small 3 by 3 filter per channel, which only looks at neighbours and does not mix channels. Then a pointwise convolution: a 1 by 1 filter that only mixes channels at each pixel. Together they do nearly the same job, for about eight or nine times less work with 3 by 3 filters. It is like a kitchen where one cook chops every vegetable separately and a second cook mixes them, instead of every cook doing both for every dish.')}
{fx('Cost of a standard convolution', 'D<sub>F</sub> &times; D<sub>F</sub> &times; M &times; N &times; D<sub>K</sub> &times; D<sub>K</sub>', 'D<sub>F</sub> picture size, M input channels, N output channels, D<sub>K</sub> filter size.')}
{fx('Cost of a depthwise separable convolution', 'D<sub>F</sub><sup>2</sup> &times; M &times; D<sub>K</sub><sup>2</sup> + D<sub>F</sub><sup>2</sup> &times; M &times; N', 'Depthwise part plus pointwise part.')}
{fx('How much cheaper', 'ratio = ' + frac('1', 'N') + ' + ' + frac('1', 'D<sub>K</sub><sup>2</sup>'), 'For 3 by 3 filters and many channels this is about 1/9.', key=True)}
{viz('eadwsep')}
{run('cost')}
{run('dw')}
''', kw=['depthwise convolution', 'pointwise convolution', 'depthwise separable', '1x1 convolution', 'multiply adds', 'MobileNet V1'])

K.lesson('knobs', 'Width and resolution knobs', f'''
{talk('MobileNet V1 also gave two simple knobs. The width multiplier, called alpha, makes every layer thinner, for example 0.75 or 0.5 of the channels. Cost falls with alpha squared, because both the input and output channels shrink. The resolution multiplier, called rho, feeds smaller pictures, such as 160 by 160 pixels instead of 224. Cost falls with rho squared. So a team can pick one network family and dial it to the exact budget of each device.')}
{fx('Cost with the knobs', 'cost &asymp; &alpha;<sup>2</sup> &times; &rho;<sup>2</sup> &times; full cost', '&alpha; = 0.5 gives about a quarter of the work.', key=True)}
{table(['MobileNet V1 setting', 'Multiply adds', 'Weights', 'ImageNet top 1'], [
    ['1.0, 224 px', '569 million', '4.2 million', '70.6 percent'],
    ['0.75, 224 px', '325 million', '2.6 million', '68.4 percent'],
    ['0.5, 224 px', '149 million', '1.3 million', '63.7 percent'],
    ['1.0, 160 px', '290 million', '4.2 million', '67.2 percent']])}
''', kw=['width multiplier', 'resolution multiplier', 'alpha', 'rho', 'model family'])

K.lesson('v2v3', 'Inverted residuals, MobileNet V2, V3 and V4', f'''
{talk('MobileNet V2 in 2018 added the inverted residual block. A normal residual block is wide, then narrow, then wide. V2 does the opposite: it starts narrow, expands the channels about six times, does the cheap depthwise filter in the wide space, then squeezes back down with a linear layer and no activation, called a linear bottleneck. A shortcut connects the narrow ends, so little data is stored between blocks, which suits phones with little memory. MobileNet V3 in 2019 was found partly by an automatic search and added h-swish, a cheap smooth activation, and squeeze and excitation, which re weights channels. MobileNet V4 in 2024 added the Universal Inverted Bottleneck, one block design that runs well on CPUs, GPUs, DSPs and NPUs alike.')}
{steps('One MobileNet V2 inverted residual block', [
    'Input: a thin tensor, for example 24 channels.',
    'Expand with a 1x1 convolution to 6 &times; 24 = 144 channels, then ReLU6.',
    'Depthwise 3x3 convolution on the 144 channels, then ReLU6.',
    'Project back to 24 channels with a 1x1 convolution and no activation (the linear bottleneck).',
    'Add the input to the output (the residual shortcut), when the shapes match.'])}
{fx('h-swish (MobileNet V3)', 'h-swish(x) = x &times; ' + frac('ReLU6(x + 3)', '6'), 'A cheap version of swish that needs no exponential.')}
{note('ReLU6 clips activations at 6. Small, bounded ranges are easier to store in 8 bit integers, which is why mobile networks use it.', 'tip')}
''', kw=['inverted residual', 'linear bottleneck', 'expansion factor', 'ReLU6', 'h-swish', 'squeeze and excitation', 'MobileNet V3', 'MobileNet V4', 'Universal Inverted Bottleneck'])

K.lesson('efficientnet', 'EfficientNet and compound scaling', f'''
{talk('If you need more accuracy you can make a network deeper, wider, or feed it bigger pictures. In 2019 Mingxing Tan and Quoc Le showed that growing all three together, in a fixed ratio, works much better than growing one. They found a small base network, B0, by automatic search, then scaled it with one knob, phi, into B1 to B7. B0 has 5.3 million weights and reaches 77.1 percent on ImageNet. The scaling numbers were alpha 1.2 for depth, beta 1.1 for width and gamma 1.15 for resolution, chosen so that each step of phi roughly doubles the work.')}
{fx('Compound scaling', 'depth = &alpha;<sup>&phi;</sup>, width = &beta;<sup>&phi;</sup>, resolution = &gamma;<sup>&phi;</sup>, with &alpha; &middot; &beta;<sup>2</sup> &middot; &gamma;<sup>2</sup> &asymp; 2', 'FLOPs grow by about 2<sup>&phi;</sup>.', key=True)}
{run('scale')}
{gotcha('Judging a model only by FLOPs. Depthwise convolutions have few FLOPs but move a lot of data, so on some GPUs and NPUs a model with more FLOPs and plainer layers runs faster. Always time it on the target device.')}
''', kw=['EfficientNet', 'compound scaling', 'phi', 'depth', 'width', 'resolution', 'FLOPs versus latency'])

K.lesson('choose', 'Choosing a vision backbone for a device', f'''
{talk('Today you rarely design a backbone yourself. You pick one from a library such as timm or Keras applications, or a ready made model from the vendor’s model zoo, then fine tune it on your data. The right pick depends on the device. Microcontrollers need tiny models such as MobileNet V1 at width 0.25. Phones handle MobileNet V3 or V4 or EfficientNet B0 to B2 easily. Laptops and Jetson boards can run small vision transformers. Many teams also check which layers the target NPU supports before choosing.')}
{table(['Device', 'Good choices', 'Why'], [
    ['Microcontroller', 'MobileNet V1 or V2 at width 0.25 to 0.35, MCUNet', 'Must fit in a few hundred KB of SRAM'],
    ['Phone', 'MobileNet V3 or V4, EfficientNet B0 to B2, EfficientNet-Lite', 'Fast int8 support on NPUs'],
    ['Laptop or AI PC', 'EfficientNet, ConvNeXt small, small vision transformers', 'More memory and bandwidth'],
    ['Jetson or Raspberry Pi with an accelerator', 'YOLO family detectors with efficient backbones', 'Real time video']])}
{see('computer-vision', 'cnns', 'Image classification and convolutional networks', 'The Computer Vision subject explains convolutions from the start. This chapter is about making them cheap.')}
{see('deep-learning', 'dl-cnn', 'Convolutional neural networks', 'The Deep Learning subject covers how CNNs are trained.')}
''', kw=['backbone', 'timm', 'model zoo', 'fine tuning', 'EfficientNet-Lite', 'MCUNet', 'transfer learning'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows some networks are built small on purpose. A student can count the work of a depthwise separable convolution. A professional picks and fine tunes the right backbone for a device and times it. An expert designs new blocks that suit a specific NPU.')}
{ladder(
    '<p>Some AI models are built small, like a compact car, so phones can run them fast.</p>',
    '<p>Depthwise plus pointwise convolutions, the 1/N + 1/9 ratio, width and resolution multipliers.</p>',
    '<p>Inverted residuals, h-swish, compound scaling, picking backbones by measured latency on the device.</p>',
    '<p>Designing blocks for NPU dataflows, memory traffic of depthwise layers, hybrid conv and attention blocks such as Mobile MQA.</p>')}
{grow('Know why small designs exist.', 'Count and compare layer costs.', 'Design blocks for a chip.')}
{deep('why depthwise layers can be slow', '<p>A depthwise layer does about 9 multiply adds per value it reads, so its arithmetic intensity is low. On wide GPUs and some NPUs it is memory bound. That is why later designs such as MobileNet V4 and many detection backbones use some full 3x3 convolutions where the chip is good at them.</p>')}
''', kw=['beginner', 'expert', 'arithmetic intensity', 'Mobile MQA'])

K.lesson('recap', 'Chapter summary', f'''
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
