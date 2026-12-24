# Chapter 5.3: Vision Transformers and efficient CNNs. Patches and patch embedding, self attention for images,
# ViT, DeiT, Swin, DETR and RT-DETR, MobileNet depthwise separable convolution, EfficientNet compound scaling,
# ConvNeXt, and when to choose a CNN or a ViT.
# Sources: Dosovitskiy et al. arXiv 2010.11929 (ViT), Touvron et al. arXiv 2012.12877 (DeiT), Liu et al. 2021 (Swin),
# Carion et al. 2020 (DETR), Lv et al. arXiv 2304.08069 (RT-DETR), Howard et al. 2017 (MobileNet),
# Tan and Le arXiv 1905.11946 (EfficientNet), Liu et al. arXiv 2201.03545 (ConvNeXt),
# docs.ultralytics.com/models/rtdetr (checked December 2026).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('patches', r'''
# How many tokens does a Vision Transformer see, and how many attention pairs is that?
size = int(input("Image size in pixels (try 224, then 384): "))
for patch in (32, 16, 8):
    side = size // patch
    tokens = side * side + 1               # + 1 for the class token
    pairs = tokens * tokens                # every token looks at every token
    print(f"patch {patch:2d}: {side} x {side} patches, {tokens} tokens, {pairs:,} attention pairs")

# parameters of the patch embedding for ViT-B/16 (D = 768)
D, P = 768, 16
print("patch embedding weights:", P * P * 3 * D + D)
''', stdin='224\n')

K.code('attention', r'''
# Scaled dot product attention for one query over four tokens
from math import exp, sqrt

tokens = {"sky": [0.9, 0.1, 0.0], "roof": [0.1, 0.9, 0.3],
          "wall": [0.2, 0.8, 0.5], "grass": [0.0, 0.2, 0.9]}
name = input("Query token (sky, roof, wall or grass): ").strip()
q = tokens[name]
d = len(q)

scores = {k: sum(a * b for a, b in zip(q, v)) / sqrt(d) for k, v in tokens.items()}
m = max(scores.values())
e = {k: exp(s - m) for k, s in scores.items()}         # subtract the max for safety
total = sum(e.values())
weights = {k: v / total for k, v in e.items()}

for k in tokens:
    print(f"{k:6s} score {scores[k]:.3f}  weight {weights[k]:.3f}")
out = [sum(weights[k] * tokens[k][i] for k in tokens) for i in range(d)]
print("output:", [round(v, 3) for v in out])
''', stdin='roof\n')

K.code('dwflops', r'''
# MobileNet arithmetic and EfficientNet compound scaling
k, cin, cout, hw = 3, 128, 256, 56
normal = k * k * cin * cout * hw * hw
depthwise = k * k * cin * hw * hw
pointwise = cin * cout * hw * hw
print("normal conv     :", normal)
print("depthwise + 1x1 :", depthwise + pointwise)
print("saving          :", round(normal / (depthwise + pointwise), 2), "times")

# EfficientNet: depth alpha^phi, width beta^phi, resolution gamma^phi
alpha, beta, gamma = 1.2, 1.1, 1.15
phi = int(input("Compound coefficient phi (try 1, 2, 3): "))
print("depth x", round(alpha ** phi, 3), " width x", round(beta ** phi, 3), " resolution x", round(gamma ** phi, 3))
print("FLOPs grow by about", round((alpha * beta ** 2 * gamma ** 2) ** phi, 2), "(close to 2 ** phi =", 2 ** phi, ")")
''', stdin='1\n')

L_VIT = r'''
# Classify a photo with a pretrained ViT-B/16 from torchvision (pip install torch torchvision pillow)
import torch
from PIL import Image
from torchvision.models import vit_b_16, ViT_B_16_Weights

weights = ViT_B_16_Weights.DEFAULT
model = vit_b_16(weights=weights).eval()
prep = weights.transforms()                    # resize, crop and normalise exactly as in training

img = prep(Image.open("dog.jpg").convert("RGB")).unsqueeze(0)   # shape (1, 3, 224, 224)
with torch.no_grad():
    probs = model(img).softmax(dim=1)[0]
top = probs.topk(3)
for p, i in zip(top.values, top.indices):
    print(weights.meta["categories"][i], round(p.item(), 3))
'''

L_TIMM = r'''
# Try many backbones with timm (pip install timm). Names can be listed with timm.list_models("convnext*")
import timm, torch

for name in ["resnet50", "convnext_tiny", "vit_small_patch16_224", "mobilenetv3_large_100"]:
    m = timm.create_model(name, pretrained=True, num_classes=5)   # a fresh 5 class head
    n = sum(p.numel() for p in m.parameters())
    print(f"{name:28s} {n / 1e6:6.1f} M parameters")
'''

L_RTDETR = r'''
# A transformer detector with no NMS step: RT-DETR in Ultralytics (pip install ultralytics)
from ultralytics import RTDETR

model = RTDETR("rtdetr-l.pt")                  # also rtdetr-x.pt
results = model("https://ultralytics.com/images/bus.jpg")
for b in results[0].boxes:
    print(results[0].names[int(b.cls)], round(float(b.conf), 2), [round(v) for v in b.xyxy[0].tolist()])
'''

K.lesson('patches', 'An image as a sentence of patches', f'''
<p>The transformer was invented in 2017 for translating sentences. It reads a list of word tokens and lets every word look at every other word to work out its meaning. In 2020 a team at Google asked a bold question: what if we treat an image the same way, as a sentence? Their paper had a memorable title, An Image is Worth 16x16 Words. The model is called the <b>Vision Transformer</b>, or ViT.</p>
<p>The trick is in how you make the words. A photo of 224 × 224 pixels is cut into square <b>patches</b> of 16 × 16 pixels, like cutting a chocolate bar into squares. That gives 14 rows and 14 columns, so 196 patches. Each patch is flattened into one long list of 16 × 16 × 3 = 768 numbers (red, green and blue for every pixel). One shared weight matrix then maps each list to a <b>token</b> of <i>D</i> numbers. That step is the <b>patch embedding</b>, and in code it is simply a convolution with kernel 16 and stride 16.</p>
{viz('patchify')}
{fxs(
    fx('Number of patches', '<i>N</i> = ' + frac('<i>H</i>', '<i>P</i>') + ' × ' + frac('<i>W</i>', '<i>P</i>'), 'For 224 × 224 and <i>P</i> = 16: 14 × 14 = 196. With the class token the sequence has 197 tokens.', key=True),
    fx('Patch embedding', '<b>z</b><sub>0</sub> = [<b>x</b><sub>cls</sub>, <b>x</b><sub>1</sub><b>E</b>, ..., <b>x</b><sub><i>N</i></sub><b>E</b>] + <b>E</b><sub>pos</sub>', '<b>E</b> has <i>P</i>² · 3 rows and <i>D</i> columns. <b>E</b><sub>pos</sub> is a learned position for each token.', key=True))}
<h3>Two extra ingredients</h3>
<p>Cutting the image into a bag of patches throws away where each patch was. So each token gets a <b>position embedding</b> added to it, a learned list of numbers for position 1, position 2 and so on. Then a special <b>class token</b> (CLS) is put at the front. It belongs to no patch. Its job is to collect a summary of the whole image as it passes through the layers, and at the end a small linear layer reads the class from it.</p>
{code('patches')}
{note('Smaller patches see finer detail but cost much more. Halving the patch size gives four times as many tokens, and because attention compares every pair, about sixteen times as much attention work.', 'tip')}
{table(['ViT size', 'Layers', 'D (width)', 'Heads', 'Parameters'], [
    ['ViT-B/16 (Base)', '12', '768', '12', 'about 86 million'],
    ['ViT-L/16 (Large)', '24', '1024', '16', 'about 307 million'],
    ['ViT-H/14 (Huge)', '32', '1280', '16', 'about 632 million']])}
<p>The /16 and /14 in the names are the patch sizes. These sizes come from the original paper and are still the names you will see in model zoos in 2026.</p>
''', kw=['Vision Transformer', 'ViT', 'patch', 'patch embedding', 'token', 'class token', 'CLS token', 'position embedding', 'ViT-B/16', 'tokens', 'transformer'])

K.lesson('attention', 'Self attention for images', f'''
<p>Inside a ViT, every layer does two things. First, <b>self attention</b> lets each token look at all the other tokens and pull in what it needs. Then a small two layer network (an MLP) works on each token on its own. Both parts are wrapped with layer norm and a skip connection, like the residual blocks of ResNet.</p>
<p>Self attention works like a meeting where everyone asks a question at once. Each token makes three vectors from itself with three learned matrices: a <b>query</b> (what am I looking for?), a <b>key</b> (what do I contain?) and a <b>value</b> (what will I pass on?). The query of one token is compared with the keys of all tokens by a dot product. Big dot product, good match. The scores become weights with SoftMax, and the token's new value is the weighted mix of everybody\'s values.</p>
{fx('Scaled dot product attention', 'Attention(<i>Q</i>, <i>K</i>, <i>V</i>) = SoftMax(' + frac('<i>Q K</i><sup>T</sup>', sqrt('<i>d</i>')) + ') <i>V</i>', '<i>Q</i>, <i>K</i>, <i>V</i> hold one row per token. Dividing by √<i>d</i> keeps the scores from growing with the vector size.', key=True)}
{viz('attnmap')}
{code('attention')}
<h3>Why this is different from a convolution</h3>
<p>A 3 × 3 convolution only ever looks at its eight neighbours. To connect the left edge of the photo with the right edge, a CNN needs many layers stacked up. In self attention, the patch with a dog\'s ear can look at the patch with its tail in the very first layer. That global view is the big strength of transformers. The cost is that the work grows with the square of the number of tokens.</p>
{fxs(
    fx('Attention cost', '≈ <i>N</i>² · <i>D</i>', '<i>N</i> tokens. 197 tokens give 38,809 pairs per head. 785 tokens give 616,225.', key=True),
    fx('Multi head attention', 'head<sub><i>i</i></sub> = Attention(<i>Q W</i><sub><i>i</i></sub><sup><i>Q</i></sup>, <i>K W</i><sub><i>i</i></sub><sup><i>K</i></sup>, <i>V W</i><sub><i>i</i></sub><sup><i>V</i></sup>)', 'ViT-B runs 12 heads of size 64 side by side and joins their outputs. Each head can learn a different kind of relation.'))}
<h3>Inductive bias, and why ViT needs more data</h3>
<p>A CNN is built with two strong hints: nearby pixels matter most (locality), and a pattern means the same thing wherever it is (weight sharing). These hints are called <b>inductive biases</b>, and they help a CNN learn from fewer photos. A ViT has almost none. It must learn from data that neighbouring patches are related. The ViT paper found that trained on ImageNet alone (about 1.3 million photos), ViT did worse than ResNets of a similar size, but pretrained on 300 million photos (Google\'s JFT-300M) it did better. More data beats built in hints, if you have it.</p>
{deep('what attention maps show', '<p>You can read the attention weights from the class token to every patch, and draw them over the image. In trained models these maps often light up the main object, which is a cheap way to see what the model looks at. Be careful though. Attention weights are only one part of the computation, and the MLP and skip connections also move information, so the map is a hint, not a proof. Methods such as attention rollout combine the maps of all layers for a cleaner picture.</p>')}
''', kw=['self attention', 'query', 'key', 'value', 'dot product', 'SoftMax', 'scaled dot product attention', 'multi head attention', 'inductive bias', 'locality', 'JFT-300M', 'attention map', 'quadratic cost'])

K.lesson('vitfamily', 'ViT, DeiT and Swin', f'''
<p>The first ViT worked, but it was hungry. It needed a huge private dataset to beat CNNs. Two follow ups made transformers practical for everyone.</p>
<h3>DeiT: a transformer trained on ImageNet alone</h3>
<p>DeiT (Data efficient image Transformers, Touvron and colleagues at Facebook AI, late 2020) showed that a ViT can be trained well on ImageNet with no extra data. The secret was a strong training recipe: heavy augmentation (RandAugment, mixup, CutMix, random erasing), long training and careful regularisation. They also added a <b>distillation token</b>: a second special token that learns to copy the predictions of a teacher network, which works best when the teacher is a CNN. The paper reports 83.1% top 1 accuracy on ImageNet for its 86 million parameter model, rising to 85.2% with distillation, trained on a single computer in under three days.</p>
<h3>Swin: windows and a pyramid</h3>
<p>For detection and segmentation you need high resolution, and there global attention becomes far too expensive. The <b>Swin Transformer</b> (Liu and colleagues, Microsoft, 2021) fixed this with two ideas. First, attention only happens inside small <b>windows</b> of 7 × 7 tokens, so the cost grows in line with the image area instead of its square. Second, the windows <b>shift</b> by half a window in every other layer, so information can still cross window borders. Between stages, neighbouring tokens are merged, so the map gets smaller and deeper like a CNN. This gives the multi scale feature pyramid that detectors such as FPN expect.</p>
{viz('swinwin')}
{fxs(
    fx('Global self attention', 'Ω = 4<i>hw</i><i>C</i>² + 2(<i>hw</i>)²<i>C</i>', '<i>h</i> × <i>w</i> tokens of <i>C</i> channels. The second term is quadratic in the number of tokens.', key=True),
    fx('Window attention', 'Ω = 4<i>hw</i><i>C</i>² + 2<i>M</i>²<i>hw</i><i>C</i>', 'Windows of <i>M</i> × <i>M</i> tokens. For 56 × 56 tokens and <i>M</i> = 7 the attention part is 64 times cheaper.', key=True))}
{table(['Model', 'Year', 'Big idea', 'Good for'], [
    ['ViT', '2020', 'Patches as tokens, plain transformer', 'Classification with huge pretraining data'],
    ['DeiT', '2020', 'Strong recipe and distillation token', 'Training transformers on ImageNet only'],
    ['Swin', '2021', 'Shifted windows and a hierarchy', 'Detection and segmentation backbones'],
    ['DINOv2 and DINOv3 backbones', '2023 and 2025', 'Self supervised ViTs used as frozen feature extractors', 'Almost any task with little labelled data (next chapter)']])}
{note('ViT in its plain form gives one feature map at one scale (for example 14 × 14 for a 224 image). Detection heads usually want several scales. Swin makes them by design. A plain ViT can still be used for detection with a light adapter that builds a small pyramid from its last map.', 'exam')}
''', kw=['DeiT', 'distillation token', 'knowledge distillation', 'Swin Transformer', 'shifted windows', 'window attention', 'patch merging', 'hierarchical', 'feature pyramid', 'linear complexity'])

K.lesson('detr', 'Transformers that detect: DETR and RT-DETR', f'''
<p>Classic detectors predict thousands of boxes from anchors and then delete the duplicates with non maximum suppression (NMS). <b>DETR</b> (DEtection TRansformer, Carion and colleagues at Facebook AI, 2020) threw that machinery away. It asks a fixed set of learned <b>object queries</b>, 100 of them in the paper, to each find at most one object. A CNN backbone makes features, a transformer encoder lets them talk, and a transformer decoder lets each query attend to the image and output one box and one class, or no object.</p>
<h3>Set prediction with Hungarian matching</h3>
<p>How do you train 100 guesses when the photo has only 3 objects? DETR treats the output as a <b>set</b>. During training it uses the Hungarian method, the same assignment solver you met in tracking, to pair each true object with exactly one query, the pairing with the lowest total cost of class error plus box error. The other 97 queries are trained to say no object. Because each object is matched to only one query, the network learns not to produce duplicates, and NMS is not needed.</p>
{steps('One DETR training step, simplified', [
    'The image has 3 labelled objects. The decoder outputs 100 predictions.',
    'Build a 100 × 3 cost table: for each prediction and object, the class mistake plus the box distance (L1 and generalised IoU).',
    'Hungarian matching picks the 3 predictions with the lowest total cost, one per object.',
    'Those 3 are trained toward their objects. The other 97 are trained toward the no object class.'])}
<h3>The problem, and the fix</h3>
<p>DETR was beautiful but slow to train (hundreds of epochs) and weak on small objects. Many follow ups fixed this, for example Deformable DETR, which lets each query look at only a few sampling points. <b>RT-DETR</b> (Lv and colleagues, Baidu, 2023) then made a real time version with an efficient hybrid encoder and a smarter way to choose the starting queries. The paper reports 53.1% AP on COCO at 108 frames per second on an NVIDIA T4 GPU for its ResNet-50 version, in the same speed range as YOLO detectors. As of December 2026 Ultralytics ships it as <code>RTDETR("rtdetr-l.pt")</code> and <code>rtdetr-x.pt</code>, and newer DETR style real time detectors such as D-FINE and RF-DETR appear on the same leaderboards.</p>
{local('Run RT-DETR', L_RTDETR, 'python', 'The output looks like a YOLO result, but there was no NMS step inside. YOLO26 is also NMS free, by a different route: it trains with one to one label assignment.')}
{fxs(
    fx('Hungarian matching in DETR', 'σ̂ = argmin<sub>σ</sub> Σ<sub><i>i</i></sub> L<sub>match</sub>(<i>y</i><sub><i>i</i></sub>, ŷ<sub>σ(<i>i</i>)</sub>)', 'σ is a one to one pairing of objects with predictions.', key=True),
    fx('Queries', 'outputs = number of queries', 'A fixed number such as 100 or 300, so the network can find at most that many objects per image.'))}
{deep('why one to one matching removes duplicates', '<p>With anchors, every anchor near an object is a positive and learns to fire, so several boxes fire together and NMS must clean up. With one to one matching, only one query is rewarded per object, and any second query that also fires is punished as a false positive. The decoder\'s self attention between queries lets them coordinate: once one query claims the dog, the others learn to stay quiet. The price is slower and noisier training at first, because the matching keeps changing while the predictions are poor.</p>')}
''', kw=['DETR', 'object queries', 'set prediction', 'Hungarian matching', 'bipartite matching', 'no object', 'NMS free', 'Deformable DETR', 'RT-DETR', 'D-FINE', 'RF-DETR', 'end to end detection'])

K.lesson('efficient', 'Small and fast CNNs: MobileNet, EfficientNet, ConvNeXt', f'''
<p>While transformers grew, CNNs did not stand still. A large part of real computer vision runs on phones, cameras and drones, where every millisecond and every milliwatt counts. Three families shaped how efficient networks are built.</p>
<h3>MobileNet: split the convolution</h3>
<p>A normal 3 × 3 convolution does two jobs at once: it looks at the neighbourhood (space) and it mixes the channels. MobileNet (Howard and colleagues, Google, 2017) splits these jobs. A <b>depthwise</b> convolution gives each channel its own small filter, looking at space only. Then a <b>pointwise</b> 1 × 1 convolution mixes channels at each pixel. The result is nearly as good and much cheaper.</p>
{fxs(
    fx('Normal convolution cost', '<i>k</i>² · <i>C</i><sub>in</sub> · <i>C</i><sub>out</sub> · <i>H</i> · <i>W</i>', 'Multiply adds for one layer with <i>k</i> × <i>k</i> kernels on an <i>H</i> × <i>W</i> map.', key=True),
    fx('Depthwise separable cost', '<i>k</i>² · <i>C</i><sub>in</sub> · <i>H</i> · <i>W</i> + <i>C</i><sub>in</sub> · <i>C</i><sub>out</sub> · <i>H</i> · <i>W</i>', 'Depthwise part plus pointwise part.', key=True),
    fx('Saving', frac('separable', 'normal') + ' = ' + frac('1', '<i>C</i><sub>out</sub>') + ' + ' + frac('1', '<i>k</i>²'), 'For <i>k</i> = 3 and 256 output channels: 0.0039 + 0.111 ≈ 0.115, about 8.7 times fewer.', key=True))}
{viz('dwsep')}
<p>Later versions kept the idea. MobileNetV2 (2018) added inverted residual blocks that widen, filter, then narrow again. MobileNetV3 (2019) was partly designed by an automatic search. The depthwise plus pointwise block is now everywhere, inside EfficientNet, ConvNeXt and many YOLO versions.</p>
<h3>EfficientNet: scale everything together</h3>
<p>If you have more compute, should you make the network deeper, wider or feed it bigger images? EfficientNet (Tan and Le, Google, 2019) showed that scaling all three together in a fixed ratio works best. One number φ, the compound coefficient, sets them all.</p>
{fx('Compound scaling', 'depth = α<sup>φ</sup>, width = β<sup>φ</sup>, resolution = γ<sup>φ</sup>, &nbsp; α · β² · γ² ≈ 2', 'The paper found α = 1.2, β = 1.1, γ = 1.15. Each step of φ roughly doubles the compute. Width and resolution are squared because they enter the cost twice.', key=True)}
<p>The abstract reports that the largest model, EfficientNet-B7, reached 84.3% top 1 on ImageNet while being 8.4 times smaller and 6.1 times faster at inference than the best CNN before it.</p>
{code('dwflops')}
<h3>ConvNeXt: a CNN dressed as a transformer</h3>
<p>In 2022 a team at Meta asked whether transformers were really better, or just trained better. In A ConvNet for the 2020s they modernised a ResNet step by step with transformer habits: a patchify first layer (4 × 4 with stride 4), large 7 × 7 depthwise kernels, fewer activations, layer norm instead of batch norm, GELU, and the training recipe of DeiT and Swin. The pure CNN ConvNeXt matched or beat Swin, reaching 87.8% top 1 on ImageNet in its largest version. The lesson for engineers: architecture matters less than many people thought, and the training recipe matters a lot.</p>
''', kw=['MobileNet', 'depthwise convolution', 'pointwise convolution', '1x1 convolution', 'depthwise separable', 'FLOPs', 'multiply adds', 'MobileNetV2', 'inverted residual', 'EfficientNet', 'compound scaling', 'ConvNeXt', 'efficient CNN'])

K.lesson('choose', 'CNN or ViT: how to choose in 2026', f'''
<p>Beginners often ask which one is better. The honest answer is: it depends on your data, your hardware and your deadline. Here is a practical guide.</p>
{table(['Situation', 'Good first choice', 'Why'], [
    ['A few hundred labelled photos', 'A pretrained backbone with a linear probe or light fine tuning (ConvNeXt, or a DINOv2 or DINOv3 ViT)', 'Pretrained features matter far more than the architecture'],
    ['Phone or microcontroller, real time', 'MobileNet style CNN, or a small YOLO', 'Depthwise convolutions are cheap and well supported by phone chips'],
    ['Detection at video speed on a GPU', 'YOLO (for example YOLO26) or RT-DETR', 'Both are real time. Try both on your own data'],
    ['High resolution segmentation', 'Swin or a ConvNeXt backbone, or a ViT with an adapter', 'Hierarchical features at several scales'],
    ['Very large data and compute', 'Plain ViT', 'Scales smoothly and shares tooling with language models'],
    ['Images plus text', 'ViT based encoders (CLIP and SigLIP style)', 'The text side is a transformer too']])}
{scene('a crop disease app for a farm with weak mobile signal', '<p>Picture a farmer in a village who photographs a tomato leaf to check for blight. The phone has no reliable internet in the field, so the model must run on the phone. A big ViT is out: it is slow and heavy. A MobileNet style network, fine tuned on a few thousand labelled leaf photos from pretrained ImageNet weights, can run in a fraction of a second on a cheap phone. Back at the lab, the team uses a big ViT as a teacher to label more photos and distil its knowledge into the small model (you will meet distillation again in the deployment chapter). Small model on the device, big model in the training room: this split is common across real products.</p>')}
{setup('trying backbones yourself', [
    ('Install', '<code>pip install torch torchvision timm pillow ultralytics</code> in a fresh virtual environment.'),
    ('A test photo', 'Save any photo of a dog or a car as <code>dog.jpg</code> in the same folder.'),
    ('Weights', 'The first run of each model downloads its pretrained weights, a few hundred megabytes in total. After that it works offline.'),
    ('GPU', 'Optional. Every listing here also runs on a laptop CPU, a little slower.')])}
{local('A pretrained ViT from torchvision', L_VIT, 'python', 'weights.transforms() gives the exact preprocessing the model was trained with. Using the wrong mean, size or crop is the most common reason a good model seems bad.')}
{local('Compare backbone sizes with timm', L_TIMM, 'python', 'timm (PyTorch Image Models) holds hundreds of pretrained CNNs and ViTs behind one function. num_classes replaces the head for you.')}
{lab('measure, do not guess', '<p>Pick two backbones from the timm listing, for example convnext_tiny and vit_small_patch16_224. Fine tune both on the same small dataset with the training loop from the last chapter, same epochs, same augmentation. Record the validation accuracy and the time per epoch. Then run 100 photos through each on your own computer and time it. Your own numbers beat any leaderboard for your problem.</p>')}
{ladder(
    '<p>A Vision Transformer cuts a picture into little squares and lets every square look at every other square to decide what the picture shows. A CNN looks through small windows and builds up the big picture layer by layer. Both work well, and small CNNs are great for phones.</p>',
    '<p>ViT: patches of P × P become tokens through a linear embedding, plus position embeddings and a class token, then transformer blocks of multi head self attention and MLPs. Attention is SoftMax(QKᵀ ÷ √d)V with cost growing as N². MobileNet cuts convolution cost by 1/C<sub>out</sub> + 1/k². DETR predicts a set of boxes and uses Hungarian matching instead of NMS.</p>',
    '<p>ViTs have weak inductive bias and need large pretraining or strong recipes (DeiT). Swin restores locality and hierarchy with shifted window attention, which is linear in image area. EfficientNet scales depth, width and resolution with α·β²·γ² ≈ 2. ConvNeXt shows that a modernised CNN with a transformer era recipe can match Swin, so recipes and scale explain much of the gap.</p>',
    '<p>Research directions include efficient attention (windowed, linear and sparse), token pruning and merging to skip uninformative patches, hybrid CNN and transformer designs for edge chips, very large self supervised ViT backbones (DINOv2 with 1 billion parameters, DINOv3 with 7 billion) used frozen, and real time DETR variants that now compete with YOLO on speed and accuracy.</p>')}
''', kw=['CNN vs ViT', 'choosing a backbone', 'timm', 'torchvision vit_b_16', 'weights.transforms', 'pretrained backbone', 'edge deployment', 'distillation', 'benchmarking'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'How does a Vision Transformer turn an image into tokens?', ['One token per pixel', 'It cuts the image into square patches and maps each patch to a vector', 'It uses edge detection', 'It reads the image as text'], 1,
       'Think of a chocolate bar.', 'ViT splits the image into P × P patches, flattens each one and maps it with a shared matrix to a D dimensional token.')
K.quiz('e', 'A 224 × 224 image is cut into 16 × 16 patches. How many patches are there?', ['16', '196', '224', '256'], 1,
       '224 ÷ 16 per side.', '224 ÷ 16 = 14, and 14 × 14 = 196. With the class token the sequence has 197 tokens.')
K.quiz('e', 'Why does a ViT add position embeddings?', ['To make the model bigger', 'Because attention alone does not know where each patch came from', 'To remove the class token', 'To speed up training'], 1,
       'A bag of patches has no order.', 'Self attention treats its inputs as a set. Position embeddings tell the model which patch was where.')
K.quiz('m', 'In attention, why are the scores divided by √d?', ['To make them positive', 'To keep the dot products from growing with the vector size, so SoftMax does not become too extreme', 'To save memory', 'Because d is always 4'], 1,
       'Dot products of long vectors get large.', 'With bigger d the dot products grow, and SoftMax would put almost all weight on one token. Scaling by √d keeps it balanced.')
K.quiz('m', 'What problem did DeiT solve?', ['It made ViT work on video', 'It trained ViTs well on ImageNet alone with a strong recipe and a distillation token', 'It removed attention', 'It added anchors'], 1,
       'Data efficient image Transformers.', 'The original ViT needed huge private data. DeiT reached strong accuracy with ImageNet only, in under three days on one machine.')
K.quiz('m', 'Why does Swin use shifted windows?', ['To add colour', 'So information can cross window borders, since attention happens only inside windows', 'To make windows bigger', 'To remove the MLP'], 1,
       'What can a token in one window never see?', 'Without the shift, tokens in different windows could never exchange information. Shifting by half a window in alternate layers connects them.')
K.quiz('m', 'How does DETR avoid needing NMS?', ['It uses bigger anchors', 'It matches each true object to exactly one prediction with the Hungarian method during training', 'It predicts only one box', 'It runs NMS inside the network'], 1,
       'One to one.', 'Set prediction with bipartite matching rewards only one query per object, so duplicate boxes are punished and never learned.')
K.quiz('h', 'A 3 × 3 convolution goes from 128 to 256 channels. Roughly how many times cheaper is the depthwise separable version?', ['2', 'about 8.7', '128', '256'], 1,
       '1/C_out + 1/k².', '1/256 + 1/9 ≈ 0.115, so about 1 ÷ 0.115 ≈ 8.7 times fewer multiplications.')
K.quiz('h', 'In EfficientNet compound scaling, why are β and γ squared in α · β² · γ² ≈ 2?', ['By convention', 'Compute grows with the square of width and the square of resolution, but only linearly with depth', 'Because there are two of each', 'To keep the numbers small'], 1,
       'Double the width of a layer: what happens to its multiplications?', 'Doubling channels in and out multiplies the work by about 4, and doubling the image side multiplies the pixels by 4. Depth adds layers linearly.')
K.quiz('h', 'Why did the original ViT need much more pretraining data than a ResNet?', ['It had fewer parameters', 'It has weak inductive biases such as locality, so it must learn them from data', 'It cannot use GPUs', 'It only works on 16 × 16 images'], 1,
       'What does a CNN know before it sees any data?', 'Convolutions build in locality and weight sharing. A ViT has to learn those regularities, which takes more data.')
K.quiz('x', 'For 56 × 56 tokens and window size 7, by how much does window attention cut the quadratic attention term?', ['7 times', '49 times', '64 times', '3,136 times'], 2,
       'Ratio = hw ÷ M².', '2(hw)²C ÷ (2M²hwC) = hw ÷ M² = 3,136 ÷ 49 = 64.')
K.quiz('x', 'Which statement about ConvNeXt is supported by its paper?', ['It uses self attention in every block', 'A pure CNN modernised with transformer era design choices and training can match or beat Swin', 'It needs 16 × 16 patches', 'It works only on small images'], 1,
       'A ConvNet for the 2020s.', 'ConvNeXt keeps convolutions but adopts large depthwise kernels, layer norm, GELU and modern recipes, and outperforms Swin on several benchmarks.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many 16 × 16 patches does a 224 × 224 image have?', '196', '(224 ÷ 16)².',
       ['224 ÷ 16 = 14 patches per side.', 'Rows times columns.', eq('14 × 14 = 196')], check=196)
K.calc('e', 'Each 16 × 16 colour patch is flattened. How many numbers does it hold?', '768', 'P × P × 3.',
       ['16 × 16 = 256 pixels.', 'Three colour values per pixel.', eq('256 × 3 = 768')], check=768)
K.calc('e', 'A 384 × 384 image uses 16 × 16 patches plus one class token. How many tokens is that?', '577', '(384 ÷ 16)² + 1.',
       ['384 ÷ 16 = 24.', '24 × 24 = 576 patches.', eq('576 + 1 = 577 tokens')], check=577)
K.calc('m', 'How many attention pairs does one head compute for 197 tokens?', '38809', 'Every token with every token.',
       ['Pairs = N × N.', 'N = 197.', eq('197 × 197 = 38,809')], check=38809)
K.calc('m', 'Patch size goes from 16 to 8 on the same image. By what factor does the number of patches grow?', '4', 'Each side has twice as many patches.',
       ['224 ÷ 8 = 28 per side, against 14.', '28² ÷ 14² = 784 ÷ 196.', eq('= 4'), 'Attention pairs grow by about 4² = 16.'], check=4)
K.calc('m', 'How many weights and biases does the ViT-B/16 patch embedding have (D = 768)?', '590592', 'A (P²·3) × D matrix plus D biases.',
       ['P² · 3 = 768 inputs.', '768 × 768 = 589,824 weights.', eq('589,824 + 768 = 590,592')], check=590592)
K.calc('m', 'Scores for one query are 2.0, 1.0 and 0.0 after scaling. What SoftMax weight does the first token get? Give three decimals.', '0.665', 'eˢ ÷ Σ eˢ.',
       ['e² ≈ 7.389, e¹ ≈ 2.718, e⁰ = 1.', 'Sum ≈ 11.107.', eq('7.389 ÷ 11.107 ≈ 0.665')], check=2.718281828 ** 2 / (2.718281828 ** 2 + 2.718281828 + 1), tol=0.0006)
K.calc('h', 'A normal 3 × 3 conv from 128 to 256 channels on a 56 × 56 map. How many multiply adds?', '924844032', 'k² × Cin × Cout × H × W.',
       ['9 × 128 = 1,152.', '1,152 × 256 = 294,912.', eq('294,912 × 3,136 = 924,844,032')], check=9 * 128 * 256 * 56 * 56)
K.calc('h', 'The same layer as a depthwise separable conv. How many multiply adds?', '106373120', 'k² × Cin × H × W + Cin × Cout × H × W.',
       ['Depthwise: 9 × 128 × 3,136 = 3,612,672.', 'Pointwise: 128 × 256 × 3,136 = 102,760,448.', eq('Total = 106,373,120'), 'That is about 8.7 times fewer than the normal conv.'], check=9 * 128 * 3136 + 128 * 256 * 3136)
K.calc('h', 'EfficientNet with φ = 2: by what factor does the depth grow (α = 1.2)?', '1.44', 'depth = α^φ.',
       ['α = 1.2.', 'Raise to the power 2.', eq('1.2² = 1.44')], check=1.44, tol=1e-9)
K.calc('h', 'Check the EfficientNet constraint: what is α × β² × γ² for α = 1.2, β = 1.1, γ = 1.15? Give two decimals.', '1.92', 'Multiply.',
       ['β² = 1.21 and γ² = 1.3225.', '1.2 × 1.21 = 1.452.', eq('1.452 × 1.3225 ≈ 1.92'), 'Close to 2, so each step of φ roughly doubles the compute.'], check=1.2 * 1.21 * 1.3225, tol=0.006)
K.calc('x', 'Global attention on 56 × 56 tokens with C = 96: what is the quadratic term 2(hw)²C in billions? Give two decimals.', '1.89', 'hw = 3,136.',
       ['(hw)² = 3,136² = 9,834,496.', '2 × 9,834,496 × 96 = 1,888,223,232.', eq('≈ 1.89 billion'), 'With 7 × 7 windows the same term is 64 times smaller, about 0.03 billion.'], check=2 * 3136 ** 2 * 96 / 1e9, tol=0.006)

# ---------------------------------------------------------------- assignments
K.assign('vit_tokens', 'e', 'Count ViT tokens',
         '<p>Write <code>vit_tokens(size, patch, cls=True)</code> that returns the number of tokens a ViT sees for a square image: (size // patch)² plus 1 if there is a class token.</p>',
         '''
def vit_tokens(size, patch, cls=True):
    # your code here
    pass
''', [('vit_tokens(224, 16)', 197), ('vit_tokens(384, 16)', 577), ('vit_tokens(224, 14, False)', 256), ('vit_tokens(224, 32)', 50)],
         '''
def vit_tokens(size, patch, cls=True):
    return (size // patch) ** 2 + (1 if cls else 0)
''', 'Integer division gives the patches per side.',
         '<p>ViT-B/32 sees only 50 tokens for a 224 image, which is why it is fast but coarse. DINOv2 models use patch 14, giving 256 patch tokens at 224.</p>')
K.assign('attend', 'm', 'Scaled dot product attention for one query',
         '<p>Write <code>attend(q, keys, values)</code>. Compute s<sub>i</sub> = q · k<sub>i</sub> ÷ √d, turn the scores into SoftMax weights, and return <code>(weights, output)</code> where output is Σ w<sub>i</sub> v<sub>i</sub>. Round every number to 3 decimals.</p>',
         '''
from math import exp, sqrt

def attend(q, keys, values):
    # your code here
    pass
''', [('attend([1, 0], [[1, 0], [0, 1]], [[10, 0], [0, 10]])', ([0.67, 0.33], [6.698, 3.302])),
      ('attend([0, 0], [[1, 0], [0, 1]], [[2, 0], [0, 2]])', ([0.5, 0.5], [1.0, 1.0]))],
         '''
from math import exp, sqrt

def attend(q, keys, values):
    d = len(q)
    s = [sum(a * b for a, b in zip(q, k)) / sqrt(d) for k in keys]
    m = max(s)
    e = [exp(v - m) for v in s]
    t = sum(e)
    w = [v / t for v in e]
    out = [sum(w[i] * values[i][j] for i in range(len(values))) for j in range(len(values[0]))]
    return ([round(v, 3) for v in w], [round(v, 3) for v in out])
''', 'Subtract the largest score before exp, so big numbers cannot overflow.',
         '<p>A zero query gives equal weights, so the output is the plain average of the values. That is what attention does when nothing stands out.</p>')
K.assign('dwsep', 'm', 'Normal against depthwise separable cost',
         '<p>Write <code>conv_costs(k, cin, cout, h, w)</code> that returns <code>(normal, separable, saving)</code>: the multiply adds of a normal k × k conv, of depthwise plus pointwise, and normal ÷ separable rounded to 2 decimals.</p>',
         '''
def conv_costs(k, cin, cout, h, w):
    # your code here
    pass
''', [('conv_costs(3, 128, 256, 56, 56)', (924844032, 106373120, 8.69)), ('conv_costs(1, 64, 64, 10, 10)', (409600, 416000, 0.98))],
         '''
def conv_costs(k, cin, cout, h, w):
    normal = k * k * cin * cout * h * w
    sep = k * k * cin * h * w + cin * cout * h * w
    return (normal, sep, round(normal / sep, 2))
''', 'Write the two formulas, then divide.',
         '<p>The second test shows the trick does nothing for a 1 × 1 kernel: there is no space to separate, and the extra depthwise step only adds work.</p>')
K.assign('compound', 'h', 'EfficientNet compound scaling',
         '<p>Write <code>scale(phi, base_depth, base_width, base_res)</code> using α = 1.2, β = 1.1, γ = 1.15. Return <code>(depth, width, res)</code> where depth = round(base_depth · α<sup>φ</sup>), width = round(base_width · β<sup>φ</sup>) and res = round(base_res · γ<sup>φ</sup>).</p>',
         '''
def scale(phi, base_depth, base_width, base_res):
    # your code here
    pass
''', [('scale(0, 16, 32, 224)', (16, 32, 224)), ('scale(1, 16, 32, 224)', (19, 35, 258)), ('scale(3, 16, 32, 224)', (28, 43, 341))],
         '''
def scale(phi, base_depth, base_width, base_res):
    return (round(base_depth * 1.2 ** phi), round(base_width * 1.1 ** phi), round(base_res * 1.15 ** phi))
''', 'Raise each constant to the power φ and multiply.',
         '<p>The real EfficientNet B1 to B7 sizes were rounded to friendly numbers by hand, so they differ a little from this formula, but they follow the same rule of growing all three together.</p>')

K.must('ViT tokens', 'Patches of P × P become tokens: N = (H ÷ P)(W ÷ P), plus a class token and position embeddings. ViT-B/16 at 224: 196 patches, 197 tokens, D = 768, about 86 million parameters.')
K.must('Self attention', 'SoftMax(QKᵀ ÷ √d)V. Every token attends to every token, so the cost grows as N². Multi head attention runs several heads in parallel. ViTs have weak inductive bias and need big data or strong recipes.')
K.must('DeiT and Swin', 'DeiT: ImageNet only, strong augmentation and a distillation token. Swin: attention inside M × M windows, shifted every other layer, with patch merging into a pyramid. Window cost is M² ÷ hw of global attention.')
K.must('DETR and RT-DETR', 'Object queries predict a set of boxes. Hungarian matching pairs each object with one query during training, so no NMS is needed. RT-DETR makes this real time.')
K.must('Efficient CNNs', 'Depthwise separable conv saves 1/C_out + 1/k² (about 8 to 9 times for 3 × 3). EfficientNet scales depth, width and resolution with α·β²·γ² ≈ 2. ConvNeXt is a modernised CNN that matches Swin.')

T = K.topic(
    slug='vision-transformers', topic='vit', step=(5, 'Recognising what is in an image', 'cv-recognition', 'From hand made features to learned ones: how convolutional networks classify images and how confident they really are.', 'College'),
    title='Vision Transformers and efficient CNNs', short='ViT and efficient CNNs', badge='5.3', minutes=60, added='2026-12-24',
    lead='Cut a photo into patches and watch them become tokens, follow self attention by hand, see how DeiT, Swin and DETR made transformers practical, then count the multiplications MobileNet saves and choose between a CNN and a ViT for a real project.',
    desc='Patches and patch embedding, position embeddings and the class token, scaled dot product and multi head attention, ViT, DeiT, Swin shifted windows, DETR set prediction, RT-DETR, MobileNet depthwise separable convolution, EfficientNet compound scaling, ConvNeXt and choosing a backbone.',
    summary='Patches as tokens, self attention, DeiT and Swin, DETR and RT-DETR without NMS, MobileNet, EfficientNet and ConvNeXt, and how to choose.',
    keywords=['Vision Transformer', 'ViT', 'patch embedding', 'self attention', 'DeiT', 'Swin Transformer', 'DETR', 'RT-DETR', 'MobileNet', 'depthwise separable convolution', 'EfficientNet', 'compound scaling', 'ConvNeXt', 'timm'],
    recap='<p>A ViT treats an image as a sentence of patches and lets every patch attend to every other one. DeiT made it trainable on ImageNet, Swin made it affordable at high resolution with shifted windows, and DETR used it to detect objects without NMS. Meanwhile MobileNet, EfficientNet and ConvNeXt kept CNNs fast and strong, so the right choice depends on data and hardware.</p>')
