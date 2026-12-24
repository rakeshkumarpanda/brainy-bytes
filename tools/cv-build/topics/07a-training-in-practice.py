# Chapter 5.2: training deep networks in practice. Backpropagation with a tiny worked chain rule example,
# gradient descent, optimisers and learning rate schedules, data augmentation (flip, crop, colour jitter,
# mixup, cutmix, mosaic), transfer learning and fine tuning, overfitting, batch normalisation and a full
# PyTorch training loop.
# Sources: Ioffe and Szegedy 2015 (batch norm), Zhang et al. 2017 (mixup), Yun et al. 2019 (CutMix),
# Bochkovskiy et al. 2020 (YOLOv4, mosaic), Loshchilov and Hutter (SGDR, AdamW), Ribeiro et al. 2016 (LIME),
# docs.pytorch.org torchvision transforms v2 CutMix and MixUp example (torchvision 0.29, checked December 2026).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('chain', r'''
# Backpropagation by hand on a two weight network: h = ReLU(w1 * x), y = w2 * h, L = (y - t)^2
x, t = 2.0, 1.0
w1 = float(input("w1 (try 0.5, then -0.5): "))
w2 = 3.0
lr = 0.01

# forward pass: keep every value, the backward pass needs them
a = w1 * x
h = max(0.0, a)
y = w2 * h
L = (y - t) ** 2
print("forward : h =", h, " y =", y, " L =", L)

# backward pass: chain rule, from the loss back to each weight
dL_dy = 2 * (y - t)
dL_dw2 = dL_dy * h
dL_dh = dL_dy * w2
relu_slope = 1.0 if a > 0 else 0.0
dL_dw1 = dL_dh * relu_slope * x
print("backward: dL/dy =", dL_dy, " dL/dw2 =", dL_dw2, " dL/dw1 =", dL_dw1)

# one step of gradient descent
w1 -= lr * dL_dw1
w2 -= lr * dL_dw2
y_new = w2 * max(0.0, w1 * x)
print("after one step: w1 =", round(w1, 4), " w2 =", round(w2, 4), " new loss =", round((y_new - t) ** 2, 4))
''', stdin='0.5\n')

K.code('bnorm', r'''
# Batch normalisation of one channel over a batch of four values
from math import sqrt

batch = [2.0, 4.0, 6.0, 8.0]
gamma = float(input("gamma (scale, try 1 then 2): "))
beta = 1.0
eps = 1e-5

mean = sum(batch) / len(batch)
var = sum((v - mean) ** 2 for v in batch) / len(batch)
x_hat = [(v - mean) / sqrt(var + eps) for v in batch]
y = [gamma * v + beta for v in x_hat]

print("mean", mean, " variance", var)
print("normalised", [round(v, 3) for v in x_hat])
print("output    ", [round(v, 3) for v in y])
''', stdin='2\n')

K.code('sched', r'''
# Learning rate with a linear warm up, then cosine decay, printed every 5 epochs
from math import cos, pi

base = float(input("base learning rate (try 0.001): "))
warmup, total = 5, 50

def lr_at(epoch):
    if epoch < warmup:
        return base * (epoch + 1) / warmup            # grow from small to base
    progress = (epoch - warmup) / (total - warmup)    # 0 at the end of warm up, 1 at the end
    return base * 0.5 * (1 + cos(pi * progress))

for e in range(0, total + 1, 5):
    print("epoch", e, " lr", round(lr_at(e), 6))
''', stdin='0.001\n')

L_AUG = r'''
# Augmentation with torchvision transforms v2 (pip install torch torchvision)
import torch
from torchvision.transforms import v2

train_tf = v2.Compose([
    v2.RandomResizedCrop(224, scale=(0.5, 1.0)),   # random crop, resized to 224 x 224
    v2.RandomHorizontalFlip(p=0.5),                # mirror half of the photos
    v2.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3),
    v2.ToImage(),
    v2.ToDtype(torch.float32, scale=True),         # 0..255 becomes 0..1
    v2.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),  # ImageNet statistics
])
val_tf = v2.Compose([v2.Resize(256), v2.CenterCrop(224), v2.ToImage(),
                     v2.ToDtype(torch.float32, scale=True),
                     v2.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])])

# CutMix or MixUp work on a whole batch, after the DataLoader
NUM_CLASSES = 10
cutmix_or_mixup = v2.RandomChoice([v2.CutMix(num_classes=NUM_CLASSES), v2.MixUp(num_classes=NUM_CLASSES)])
# for images, labels in train_loader:
#     images, labels = cutmix_or_mixup(images, labels)   # labels become soft, shape (batch, NUM_CLASSES)
'''

L_TRANSFER = r'''
# Transfer learning: a pretrained ResNet-18 with a new head for your own classes
import torch
from torch import nn
from torchvision.models import resnet18, ResNet18_Weights

model = resnet18(weights=ResNet18_Weights.DEFAULT)   # learned on ImageNet

# stage 1: freeze the backbone, train only a new last layer
for p in model.parameters():
    p.requires_grad = False
model.fc = nn.Linear(model.fc.in_features, 10)      # 512 features in, 10 classes out (new layers train)
opt = torch.optim.AdamW(model.fc.parameters(), lr=1e-3)

# stage 2 (after a few epochs): unfreeze the last block with a smaller learning rate
for p in model.layer4.parameters():
    p.requires_grad = True
opt = torch.optim.AdamW([
    {"params": model.layer4.parameters(), "lr": 1e-4},   # gentle for pretrained weights
    {"params": model.fc.parameters(), "lr": 1e-3},       # faster for the new head
], weight_decay=0.05)
'''

L_LOOP = r'''
# A complete image classifier training loop in PyTorch (folders: data/train/<class>/*.jpg, data/val/<class>/*.jpg)
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets
from torchvision.models import resnet18, ResNet18_Weights
from torchvision.transforms import v2

device = "cuda" if torch.cuda.is_available() else "cpu"
norm = v2.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
train_tf = v2.Compose([v2.RandomResizedCrop(224), v2.RandomHorizontalFlip(), v2.ColorJitter(0.3, 0.3, 0.3),
                       v2.ToImage(), v2.ToDtype(torch.float32, scale=True), norm])
val_tf = v2.Compose([v2.Resize(256), v2.CenterCrop(224), v2.ToImage(), v2.ToDtype(torch.float32, scale=True), norm])

train_ds = datasets.ImageFolder("data/train", transform=train_tf)
val_ds = datasets.ImageFolder("data/val", transform=val_tf)
train_dl = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=2)
val_dl = DataLoader(val_ds, batch_size=64, num_workers=2)

model = resnet18(weights=ResNet18_Weights.DEFAULT)
model.fc = nn.Linear(model.fc.in_features, len(train_ds.classes))
model = model.to(device)

EPOCHS = 15
loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)
opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=0.05)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=EPOCHS)
scaler = torch.amp.GradScaler(device, enabled=(device == "cuda"))   # mixed precision on a GPU

best = 0.0
for epoch in range(EPOCHS):
    model.train()                                   # batch norm uses batch statistics, dropout is on
    for x, y in train_dl:
        x, y = x.to(device), y.to(device)
        opt.zero_grad()
        with torch.autocast(device_type=device, enabled=(device == "cuda")):
            loss = loss_fn(model(x), y)             # forward pass
        scaler.scale(loss).backward()               # backward pass: every .grad is filled in
        scaler.step(opt)                            # w <- w - lr * grad (AdamW version)
        scaler.update()
    sched.step()                                    # one schedule step per epoch

    model.eval()                                    # batch norm uses running statistics
    correct = total = 0
    with torch.no_grad():
        for x, y in val_dl:
            pred = model(x.to(device)).argmax(1).cpu()
            correct += (pred == y).sum().item()
            total += y.numel()
    acc = correct / total
    print(f"epoch {epoch + 1}: val accuracy {acc:.3f}, lr {sched.get_last_lr()[0]:.2e}")
    if acc > best:                                  # keep the best checkpoint (early stopping by hand)
        best = acc
        torch.save(model.state_dict(), "best.pt")
'''

K.lesson('backprop', 'Backpropagation in simple words', f'''
<p>A network starts with random weights and makes silly guesses. Training means nudging every weight so the next guess is a little less wrong. The question is: which way should each weight move, and by how much? <b>Backpropagation</b> answers that for millions of weights at once. It sounds like magic, but it is the chain rule from school maths, applied patiently from the end of the network back to the start.</p>
<p>Think of a relay race that was lost by 4 seconds. The coach starts with the last runner and asks how much of the loss was theirs, then passes the remaining blame to the runner before, and so on to the first. Each runner only needs to know how their own time affected the next runner. Backpropagation is that conversation, run backward through the layers.</p>
<h3>A network with two weights</h3>
<p>Take one input <i>x</i> = 2 and a target answer <i>t</i> = 1. The network computes <i>h</i> = ReLU(<i>w</i><sub>1</sub> <i>x</i>), then <i>y</i> = <i>w</i><sub>2</sub> <i>h</i>. The loss is the squared error <i>L</i> = (<i>y</i> − <i>t</i>)². Start with <i>w</i><sub>1</sub> = 0.5 and <i>w</i><sub>2</sub> = 3.</p>
{steps('Forward, then backward', [
    'Forward: <i>h</i> = ReLU(0.5 × 2) = 1. Then <i>y</i> = 3 × 1 = 3. The loss is (3 − 1)² = 4.',
    'Start at the end. If <i>y</i> moves a tiny bit, <i>L</i> moves 2(<i>y</i> − <i>t</i>) = 4 times as much. So d<i>L</i>/d<i>y</i> = 4.',
    'For <i>w</i><sub>2</sub>: <i>y</i> = <i>w</i><sub>2</sub> <i>h</i>, so d<i>y</i>/d<i>w</i><sub>2</sub> = <i>h</i> = 1. Chain rule: d<i>L</i>/d<i>w</i><sub>2</sub> = 4 × 1 = 4.',
    'Pass the blame to <i>h</i>: d<i>y</i>/d<i>h</i> = <i>w</i><sub>2</sub> = 3, so d<i>L</i>/d<i>h</i> = 4 × 3 = 12.',
    'Through the ReLU: its input was 1, which is positive, so its slope is 1. Then d<i>h</i>/d<i>w</i><sub>1</sub> = <i>x</i> = 2. So d<i>L</i>/d<i>w</i><sub>1</sub> = 12 × 1 × 2 = 24.',
    'Update with learning rate 0.01: <i>w</i><sub>1</sub> = 0.5 − 0.24 = 0.26 and <i>w</i><sub>2</sub> = 3 − 0.04 = 2.96. The new loss is about 0.29, down from 4.'])}
{viz('backprop')}
{fxs(
    fx('Chain rule', frac('d<i>L</i>', 'd<i>w</i><sub>1</sub>') + ' = ' + frac('d<i>L</i>', 'd<i>y</i>') + ' · ' + frac('d<i>y</i>', 'd<i>h</i>') + ' · ' + frac('d<i>h</i>', 'd<i>w</i><sub>1</sub>'), 'Multiply the local slopes along the path from the loss back to the weight.', key=True),
    fx('Gradient descent step', '<i>w</i> ← <i>w</i> − η · ' + frac('∂<i>L</i>', '∂<i>w</i>'), 'η (eta) is the learning rate. Move against the gradient, because the gradient points uphill.', key=True))}
{code('chain')}
<p>Two things in this tiny example matter in every real network. First, the forward pass must keep its numbers (<i>h</i>, <i>y</i>), because the backward pass uses them. That stored data is why training needs much more memory than just running a model. Second, the ReLU slope is 0 when its input is negative. Try <i>w</i><sub>1</sub> = −0.5 in the program: no blame reaches <i>w</i><sub>1</sub> at all. A unit stuck like that is called a dead ReLU.</p>
<p>In PyTorch you never write these lines by hand. You call <code>loss.backward()</code>, and the library walks the graph of operations it recorded during the forward pass, applying exactly these chain rule steps. The gradient of every weight lands in its <code>.grad</code> field. Then <code>optimizer.step()</code> does the update.</p>
{note('The gradient tells you the direction, not the distance. The learning rate decides the distance. A perfect gradient with a bad learning rate still trains badly.', 'tip')}
''', kw=['backpropagation', 'chain rule', 'gradient', 'forward pass', 'backward pass', 'loss', 'ReLU', 'dead ReLU', 'loss.backward', 'autograd', 'gradient descent'])

K.lesson('optim', 'Learning rate, optimisers and schedules', f'''
<p>Before going further, three words that every training log uses. An <b>iteration</b> (or step) is one update of the weights using one <b>batch</b> of photos, for example 32 photos. An <b>epoch</b> is one full pass over all the training photos. So with 10,000 photos and batches of 32 you get ⌈10,000 ÷ 32⌉ = 313 iterations per epoch.</p>
<h3>The learning rate is the most important dial</h3>
<p>Imagine walking down a valley in thick fog. You can feel the slope under your feet (the gradient), and you decide how long a stride to take (the learning rate). Tiny strides are safe but you may still be on the hillside at nightfall. Huge strides jump right over the valley floor and up the other side, and can throw you further up each time. In the animation the loss bowl has its bottom at <i>w</i> = 1. Try 0.05, 0.3, 0.95 and 1.05.</p>
{viz('gdstep')}
<h3>Optimisers: smarter strides</h3>
{table(['Optimiser', 'Idea in one line', 'Where you see it'], [
    ['SGD', 'Step against the gradient of the current batch', 'Simple baselines'],
    ['SGD with momentum', 'Keep part of the last step, like a ball that keeps rolling, so small bumps do not stop it', 'Classic ResNet training, many YOLO recipes'],
    ['Adam (2014)', 'Keep a running average of the gradient and of its square, and give each weight its own step size', 'Transformers and quick experiments'],
    ['AdamW', 'Adam with weight decay applied directly to the weights instead of mixed into the gradient', 'The usual default for fine tuning in 2026']])}
<h3>Schedules: change the stride over time</h3>
<p>Big steps help early, when you are far from the bottom. Small steps help late, when you want to settle. A <b>schedule</b> changes the learning rate as training goes on. Step decay divides it by 10 at fixed epochs. <b>Cosine</b> decay glides it smoothly down to almost zero along half a cosine wave. A <b>warm up</b> starts tiny and grows over the first few epochs, which protects pretrained weights and big batches from a violent first step.</p>
{fxs(
    fx('Cosine schedule', 'η<sub><i>t</i></sub> = η<sub>0</sub> · ½ (1 + cos(π <i>t</i> ÷ <i>T</i>))', 'Equal to η<sub>0</sub> at the start, η<sub>0</sub> ÷ 2 halfway, and 0 at the end <i>t</i> = <i>T</i>.', key=True),
    fx('Iterations per epoch', '⌈<i>N</i> ÷ <i>B</i>⌉', '<i>N</i> photos, batch size <i>B</i>. Round up, because the last batch can be smaller.'),
    fx('Momentum', '<i>v</i> ← μ<i>v</i> + ∇<i>L</i>, &nbsp; <i>w</i> ← <i>w</i> − η<i>v</i>', 'μ is often 0.9. Old gradients fade but still push.'))}
{code('sched')}
{deep('the learning rate range test', '<p>A quick way to find a good starting rate: train for a few hundred iterations while raising the learning rate a little every step, from very small to very large, and plot the loss. The loss first falls slowly, then quickly, then shoots up. A good learning rate sits in the steep falling part, often about ten times below where the loss starts to explode. Also remember that the best learning rate grows with batch size. A common rule of thumb when you double the batch is to double the learning rate too, with a warm up to keep the first steps safe.</p>')}
''', kw=['learning rate', 'epoch', 'iteration', 'batch size', 'SGD', 'momentum', 'Adam', 'AdamW', 'weight decay', 'learning rate schedule', 'cosine schedule', 'warm up', 'step decay', 'divergence'])

K.lesson('augment', 'Data augmentation: flips, crops, colour, mixup, cutmix, mosaic', f'''
<p>A child who has seen one photo of a cat, always from the left and always in sunlight, may not know a cat in the shade from the right. Networks are the same, only worse, because they can memorise exact pixels. <b>Data augmentation</b> makes many slightly different copies of each training photo, on the fly, every epoch. The meaning stays the same, but the pixels change, so the network has to learn the meaning.</p>
{viz('augment')}
{table(['Recipe', 'What it does', 'Watch out'], [
    ['Horizontal flip', 'Mirror image', 'Breaks text, number plates and left versus right labels'],
    ['Random resized crop', 'Take a random part of the photo and stretch it to full size', 'A crop can cut the object out entirely'],
    ['Colour jitter', 'Change brightness, contrast, saturation and hue a little', 'Do not jitter hue when colour is the class, for example ripe and unripe fruit'],
    ['Rotation, small shifts', 'Tilt or move the photo', 'Upside down is fine for satellite photos, not for street scenes'],
    ['Mixup (2017)', 'Blend two photos and blend their labels by the same amount', 'Looks strange to people, but helps networks be less overconfident'],
    ['CutMix (2019)', 'Paste a rectangle from one photo onto another, label mixed by area', 'Keeps local textures real, unlike mixup'],
    ['Mosaic (YOLOv4, 2020)', 'Join four training photos in a 2 × 2 grid, with all their boxes', 'Used by YOLO detectors, usually switched off for the last few epochs (the close_mosaic setting in Ultralytics)']])}
{fxs(
    fx('Mixup', 'x̃ = λ <i>x</i><sub>1</sub> + (1 − λ) <i>x</i><sub>2</sub>, &nbsp; ỹ = λ <i>y</i><sub>1</sub> + (1 − λ) <i>y</i><sub>2</sub>', 'λ is drawn at random from a Beta(α, α) distribution for every batch. Labels are one hot vectors.', key=True),
    fx('CutMix label', 'ỹ = (1 − <i>a</i>) <i>y</i><sub>1</sub> + <i>a</i> <i>y</i><sub>2</sub>, &nbsp; <i>a</i> = ' + frac('patch area', 'image area'), 'A 20 × 14 patch on a 48 × 32 photo covers 280 ÷ 1,536 ≈ 0.18 of it.', key=True))}
{scene('the husky that was really snow', '<p>In 2016 researchers at the University of Washington, testing a tool that explains predictions (LIME), deliberately trained a classifier on photos where every wolf stood on snow and every husky did not. The model reached good accuracy on similar photos, and the explanation tool then showed it was looking at the snow, not the animal. It was a trap built on purpose, but real projects fall into it by accident all the time: a hospital scanner\'s label in the corner of an X-ray, a watermark on product photos, the same shop shelf in every training photo. Augmentation helps (random crops make the corner label disappear, colour jitter weakens a white background), but the real cure is to collect photos where the shortcut does not hold, and to check what the model is looking at.</p>')}
{local('Augmentation with torchvision', L_AUG, 'python', 'RandomResizedCrop, flips and ColorJitter run per photo. CutMix and MixUp need a whole batch, so they run after the DataLoader. The ImageNet mean and standard deviation match the pretrained weights.')}
{note('Never augment the validation or test photos (apart from the fixed resize and crop). You want to measure the model on photos that look like the real world, not on photos you scrambled.', 'warn')}
{deep('learned and automatic augmentation', '<p>Choosing the right mix by hand takes time, so researchers search for it. AutoAugment learned a policy with reinforcement learning, RandAugment simplified that to just two numbers (how many operations and how strong), and TrivialAugment picks one random operation per photo. torchvision ships all three as v2.AutoAugment, v2.RandAugment and v2.TrivialAugmentWide. For detection and segmentation, remember that the boxes and masks must move with the pixels. The v2 transforms do this for you when you pass tv_tensors.BoundingBoxes and tv_tensors.Mask alongside the image.</p>')}
''', kw=['data augmentation', 'horizontal flip', 'random crop', 'RandomResizedCrop', 'colour jitter', 'mixup', 'cutmix', 'mosaic', 'close_mosaic', 'RandAugment', 'shortcut learning', 'torchvision transforms v2'])

K.lesson('transfer', 'Transfer learning and fine tuning', f'''
<p>Training a big network from nothing needs a lot of labelled photos, often a million or more, and many GPU days. Most projects have a few hundred or a few thousand. The trick that makes small projects work is <b>transfer learning</b>: start from a network that already learned to see on a huge dataset such as ImageNet, keep what it learned, and teach it only your new task.</p>
<p>Why does this work? The early layers of any vision network learn edges, colours and textures. The middle layers learn parts such as eyes, wheels and leaves. Only the last layers are about the exact classes. A network that learned to tell 1,000 kinds of objects apart already has excellent edge and texture detectors. Your leaf disease classifier needs those too.</p>
<h3>Three levels of fine tuning</h3>
{table(['Method', 'What trains', 'When to use it'], [
    ['Linear probe (feature extraction)', 'Only a new last layer. The backbone is frozen', 'Very few photos, or photos similar to the pretraining data'],
    ['Partial fine tuning', 'The new head plus the last block or two', 'A few thousand photos'],
    ['Full fine tuning', 'Every layer, with a small learning rate', 'Many photos, or photos very different from the pretraining data (X-rays, satellite images)']])}
{fxs(
    fx('New head size', 'parameters = <i>d</i> × <i>C</i> + <i>C</i>', '<i>d</i> features in, <i>C</i> classes out, plus one bias per class. ResNet-18 has <i>d</i> = 512, so 10 classes gives 5,130 new parameters.', key=True),
    fx('Two learning rates', 'η<sub>backbone</sub> ≈ η<sub>head</sub> ÷ 10', 'A common rule: move pretrained weights gently and the new random head faster.'))}
{steps('A safe fine tuning recipe', [
    'Load pretrained weights and replace the last layer with one that has your number of classes.',
    'Freeze the backbone (requires_grad = False) and train only the head for a few epochs. The random head stops sending wild gradients into good weights.',
    'Unfreeze the last block or the whole network. Use a learning rate about ten times smaller for the backbone, and a short warm up.',
    'Use the same input size and normalisation (mean and standard deviation) the pretrained model was trained with.',
    'Watch the validation loss. If it rises while the training loss falls, stop early or add augmentation.'])}
{local('Freeze, replace the head, unfreeze', L_TRANSFER, 'python', 'ResNet18_Weights.DEFAULT loads the best ImageNet weights torchvision has for this model. Parameter groups give each part its own learning rate.')}
<p>The same idea works for detectors. When you train an Ultralytics YOLO model on your own boxes with <code>YOLO("yolo26n.pt").train(data="my.yaml")</code>, you are fine tuning weights that were pretrained on COCO. That is why a few hundred labelled photos can already give a useful detector.</p>
{note('Batch norm layers behave differently when frozen. In model.eval() they use the running averages they learned during pretraining. If you fine tune with very small batches, it is often better to keep the batch norm layers in eval mode so their statistics are not ruined.', 'warn')}
{deep('catastrophic forgetting and how big models changed the picture', '<p>Fine tuning too hard with too high a learning rate can wipe out the general features, which is called catastrophic forgetting. Small learning rates, freezing, and adding a little weight decay toward the pretrained weights all help. Since about 2021 the starting point has shifted from ImageNet classifiers to very large self supervised or image and text models (DINOv2, DINOv3, CLIP style encoders, covered in the next chapters). Their features are so general that a frozen backbone plus a linear probe is often enough, and parameter efficient methods such as LoRA train only small added matrices instead of the whole network.</p>')}
''', kw=['transfer learning', 'fine tuning', 'pretrained', 'ImageNet', 'freeze', 'unfreeze', 'linear probe', 'feature extraction', 'requires_grad', 'new head', 'discriminative learning rate', 'catastrophic forgetting', 'LoRA'])

K.lesson('overfit', 'Overfitting, regularisation and batch norm', f'''
<p><b>Overfitting</b> is when a network does brilliantly on the photos it trained on and badly on new ones. It has memorised instead of learned, like a student who learns last year\'s answers by heart and fails when the questions change. To catch it you need a <b>validation set</b>: photos held back that the network never trains on. Plot both losses after every epoch.</p>
{viz('overfit')}
{table(['What you see', 'What it means', 'What to try'], [
    ['Training loss falls, validation loss rises', 'Overfitting', 'More data, augmentation, weight decay, dropout, early stopping, a smaller model or a pretrained start'],
    ['Both losses stay high', 'Underfitting: the model is too weak or not trained long enough', 'Bigger model, train longer, higher learning rate, check the labels'],
    ['Loss jumps around or turns into NaN', 'Learning rate too high, or bad data', 'Lower the learning rate, add warm up, check for broken images'],
    ['Validation accuracy far above what users see', 'Leakage or a shortcut', 'Check that the same scene is not in both train and validation sets']])}
<h3>Tools against overfitting</h3>
<p><b>Weight decay</b> pulls every weight a little toward zero at each step, so the network prefers simple solutions. <b>Dropout</b> switches off random units during training, so no single unit can be relied on. <b>Early stopping</b> keeps the checkpoint with the best validation score and stops when it has not improved for several epochs. <b>Label smoothing</b> replaces a hard target of 1.0 with something like 0.9, so the network is not pushed to be endlessly confident.</p>
<h3>Batch normalisation</h3>
<p>Ioffe and Szegedy introduced <b>batch normalisation</b> in 2015. For every channel, it takes the values in the current batch, subtracts their mean, divides by their standard deviation, and then applies a learned scale γ and shift β. Every layer then receives inputs of a steady size, which lets you use higher learning rates and train deep networks much faster. The batch to batch noise in the mean also gives a small regularising effect.</p>
{fxs(
    fx('Batch norm', 'x̂ = ' + frac('<i>x</i> − μ<sub>B</sub>', sqrt('σ<sub>B</sub>² + ε')) + ', &nbsp; <i>y</i> = γ x̂ + β', 'μ<sub>B</sub> and σ<sub>B</sub>² are the mean and variance over the batch, for each channel. ε is a tiny number that avoids dividing by zero.', key=True),
    fx('Train and test', 'train: batch statistics, &nbsp; eval: running averages', 'This is why model.train() and model.eval() give different outputs, and why forgetting model.eval() is a classic bug.', key=True))}
{steps('Batch norm on four numbers', [
    'Batch: 2, 4, 6, 8. Mean μ = 20 ÷ 4 = 5.',
    'Variance: ((−3)² + (−1)² + 1² + 3²) ÷ 4 = 20 ÷ 4 = 5. Standard deviation √5 ≈ 2.236.',
    'Normalised: (2 − 5) ÷ 2.236 ≈ −1.342, then −0.447, 0.447 and 1.342. Mean 0, variance 1.',
    'With γ = 2 and β = 1: −1.683, 0.106, 1.894 and 3.683. The network can learn any scale and shift it likes.'])}
{code('bnorm')}
{note('Batch norm needs reasonably big batches (8 or more is a common rule) to estimate the mean well. Detectors and segmenters trained with 1 or 2 photos per GPU often use group norm or a frozen batch norm instead. Transformers use layer norm, which normalises over the features of each token and does not depend on the batch at all.', 'tip')}
''', kw=['overfitting', 'underfitting', 'validation set', 'weight decay', 'dropout', 'early stopping', 'label smoothing', 'batch normalisation', 'batch norm', 'running mean', 'model.eval', 'layer norm', 'group norm'])

K.lesson('loop', 'A full PyTorch training loop', f'''
<p>Now everything comes together in one program you can run on your own computer: data loading with augmentation, a pretrained model with a new head, a loss, an optimiser with a schedule, mixed precision on a GPU, a validation pass, and saving the best checkpoint. Read it once from top to bottom before running it. Each line maps to something in this chapter.</p>
{setup('PyTorch for image training', [
    ('Python', 'Python 3.12 or newer, in a fresh virtual environment (<code>python -m venv cvtrain</code>, then activate it).'),
    ('PyTorch', 'Open pytorch.org, choose your system and CUDA version in the Get Started selector and copy the pip command it shows. On a computer without an NVIDIA GPU, the plain <code>pip install torch torchvision</code> gives the CPU version.'),
    ('Check the GPU', 'Run <code>python -c "import torch; print(torch.cuda.is_available())"</code>. True means training will use your NVIDIA GPU.'),
    ('Data', 'Make folders <code>data/train/cat</code>, <code>data/train/dog</code>, <code>data/val/cat</code>, <code>data/val/dog</code> and so on, one folder per class. Put about one photo in five into val, and never the same scene in both.'),
    ('No GPU at home', 'Google Colab gives a free GPU for short sessions: Runtime, then Change runtime type, then a GPU. Upload your data folder as a zip.')])}
{local('Train an image classifier', L_LOOP, 'python', 'model.train() and model.eval() switch batch norm and dropout between their two modes. torch.no_grad() saves memory during validation because no backward pass is needed.')}
<h3>Reading what it prints</h3>
<p>The first epoch should already beat random guessing by a lot, because the backbone is pretrained. If the accuracy stays at about 1 ÷ (number of classes), check that your labels and folders are right. If it reaches 100% on training data but stalls on validation, you are overfitting: add augmentation, use more data, or freeze more layers.</p>
{lab('break it on purpose', '<p>1. Set the learning rate to 0.1 and watch the loss jump or turn into nan. 2. Remove <code>model.eval()</code> and see the validation accuracy wobble because batch norm now uses validation batches. 3. Put the same photos in train and val and see how a perfect score can lie. 4. Train once without augmentation and once with it, and compare the best validation accuracy.</p>')}
{ladder(
    '<p>A network learns by guessing, seeing how wrong it was, and nudging its numbers to be less wrong next time. Backpropagation tells each number which way to move. Showing it flipped and cropped copies of photos teaches it what really matters in a picture.</p>',
    '<p>Backpropagation applies the chain rule from the loss to every weight, and gradient descent moves each weight by −η times its gradient. Use a validation set to spot overfitting, augmentation and weight decay to fight it, and fine tune pretrained models with a frozen backbone first and a smaller learning rate later.</p>',
    '<p>Mixup and CutMix train on convex combinations of inputs and labels, which smooths the decision boundary and improves calibration. Batch norm reduces sensitivity to initialisation and permits higher learning rates, but its train and test behaviour differ. AdamW decouples weight decay from the adaptive gradient scaling. Warm up plus cosine is the standard schedule for large batch and transformer training.</p>',
    '<p>Open questions include why over parameterised networks generalise at all (double descent and implicit regularisation of SGD), how to choose augmentation automatically for a new domain, and how to fine tune huge foundation models cheaply (LoRA, adapters, prompt tuning) without forgetting. Mixed precision, gradient checkpointing and sharded optimisers make training of billion parameter vision models practical.</p>')}
''', kw=['training loop', 'PyTorch', 'DataLoader', 'ImageFolder', 'CrossEntropyLoss', 'AdamW', 'CosineAnnealingLR', 'mixed precision', 'autocast', 'GradScaler', 'model.train', 'model.eval', 'torch.no_grad', 'checkpoint', 'Colab'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does backpropagation compute?', ['The output of the network', 'The gradient of the loss with respect to every weight', 'The best learning rate', 'The number of epochs'], 1,
       'Which way should each weight move?', 'Backpropagation uses the chain rule to get ∂L/∂w for every weight, from the loss back to the input.')
K.quiz('e', 'One epoch means', ['One weight update', 'Every training photo has been seen once', 'One batch', 'One validation run'], 1,
       'An iteration is one batch.', 'An epoch is a full pass over the training set. With N photos and batch B it has ⌈N ÷ B⌉ iterations.')
K.quiz('e', 'Which augmentation is a bad idea for reading number plates?', ['Small brightness changes', 'Horizontal flip', 'Small crops', 'A little blur'], 1,
       'What happens to letters in a mirror?', 'A mirrored plate shows reversed letters, which never occur in real life. Choose augmentations that keep the meaning.')
K.quiz('m', 'The training loss keeps falling but the validation loss starts rising. What is happening?', ['Underfitting', 'Overfitting', 'The learning rate is too small', 'Nothing, this is ideal'], 1,
       'The network is better on photos it has seen.', 'The network is memorising the training photos. Use early stopping, augmentation, weight decay or more data.')
K.quiz('m', 'In mixup with λ = 0.7, a cat photo is blended with a dog photo. What is the label?', ['cat', '0.7 cat and 0.3 dog', '0.5 cat and 0.5 dog', 'dog'], 1,
       'Labels are mixed like the pixels.', 'ỹ = λy₁ + (1 − λ)y₂ = 0.7 cat + 0.3 dog.')
K.quiz('m', 'Why freeze the backbone for the first epochs of fine tuning?', ['It makes the model bigger', 'The new random head would send large, noisy gradients into good pretrained weights', 'Frozen layers train faster', 'It is required by PyTorch'], 1,
       'The new layer starts random.', 'Training the head first lets it settle. Then the backbone can be unfrozen with a small learning rate.')
K.quiz('m', 'What does model.eval() change for a batch norm layer?', ['Nothing', 'It uses the running mean and variance instead of the current batch statistics', 'It removes the layer', 'It doubles γ'], 1,
       'Training and testing differ.', 'In eval mode batch norm uses the averages it collected in training, so one photo gives the same answer whatever else is in the batch.')
K.quiz('h', 'With a cosine schedule, what is the learning rate exactly halfway through training?', ['η₀', 'η₀ ÷ 2', 'η₀ ÷ 10', '0'], 1,
       '½(1 + cos(π/2)).', 'cos(π ÷ 2) = 0, so the rate is η₀ × ½ × 1 = η₀ ÷ 2.')
K.quiz('h', 'For the network h = ReLU(w₁x), y = w₂h, the input to ReLU is negative. What is ∂L/∂w₁?', ['It equals ∂L/∂w₂', '0, because the ReLU slope is 0 there', 'x', 'It is undefined'], 1,
       'Look at the middle factor of the chain rule.', 'The chain includes dh/da = 0 for a negative input, so the whole product is 0. This is a dead ReLU.')
K.quiz('h', 'In CutMix, a patch covering 25% of the image is pasted from a dog photo onto a cat photo. The label is', ['cat', '0.75 cat and 0.25 dog', '0.5 cat and 0.5 dog', '0.25 cat and 0.75 dog'], 1,
       'Mix by area.', 'The share of each label equals the share of the area: 1 − 0.25 = 0.75 cat and 0.25 dog.')
K.quiz('x', 'Why is AdamW preferred over Adam with L2 regularisation for fine tuning?', ['It uses less memory', 'It applies weight decay directly to the weights instead of through the adaptive gradient scaling, so every weight decays by the intended amount', 'It has no learning rate', 'It removes the need for a schedule'], 1,
       'Decoupled weight decay.', 'In Adam, an L2 term in the gradient is rescaled per weight, so the decay is uneven. AdamW subtracts the decay separately.')
K.quiz('x', 'A team fine tunes a detector with 2 photos per GPU and the results are unstable. Which change most directly addresses a batch norm cause?', ['Use a larger learning rate', 'Freeze the batch norm statistics or switch to group norm', 'Remove augmentation', 'Train fewer epochs'], 1,
       'How well can 2 values estimate a mean?', 'With tiny batches the batch statistics are very noisy. Frozen batch norm or group norm avoid depending on them.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A training set has 10,000 photos and the batch size is 32. How many iterations are in one epoch?', '313', 'Round up N ÷ B.',
       ['10,000 ÷ 32 = 312.5.', 'The last half batch still needs one iteration.', eq('⌈312.5⌉ = 313')], check=313)
K.calc('e', 'With x = 2, w₁ = 0.5 and w₂ = 3, what is y = w₂ · ReLU(w₁x)?', '3', 'Forward pass.',
       ['w₁x = 0.5 × 2 = 1.', 'ReLU(1) = 1.', eq('y = 3 × 1 = 3')], check=3)
K.calc('e', 'The target is t = 1 and the output is y = 3. What is the loss L = (y − t)²?', '4', 'Square the error.',
       ['y − t = 3 − 1 = 2.', 'Square it.', eq('L = 2² = 4')], check=4)
K.calc('m', 'Continue: what is ∂L/∂w₁ when ∂L/∂y = 4, w₂ = 3, the ReLU is open and x = 2?', '24', 'Multiply the local slopes along the path.',
       ['∂L/∂h = ∂L/∂y × w₂ = 4 × 3 = 12.', 'The ReLU slope is 1 because its input was positive.', eq('∂L/∂w₁ = 12 × 1 × 2 = 24')], check=24)
K.calc('m', 'w₁ = 0.5, its gradient is 24 and the learning rate is 0.01. What is the new w₁?', '0.26', 'w ← w − η × gradient.',
       ['η × gradient = 0.01 × 24 = 0.24.', 'Subtract.', eq('0.5 − 0.24 = 0.26')], check=0.26, tol=1e-9)
K.calc('m', 'Mixup with λ = 0.7: a pixel is 200 in photo 1 and 100 in photo 2. What is the mixed pixel?', '170', 'λx₁ + (1 − λ)x₂.',
       ['0.7 × 200 = 140.', '0.3 × 100 = 30.', eq('140 + 30 = 170')], check=170)
K.calc('m', 'CutMix pastes a 20 × 14 patch onto a 48 × 32 photo. What share of the label goes to the pasted class? Give three decimals.', '0.182', 'Patch area ÷ image area.',
       ['Patch: 20 × 14 = 280.', 'Image: 48 × 32 = 1,536.', eq('280 ÷ 1,536 ≈ 0.182')], check=280 / 1536, tol=0.0006)
K.calc('m', 'ResNet-18 ends with 512 features. How many parameters does a new head for 10 classes have?', '5130', 'd × C weights plus C biases.',
       ['Weights: 512 × 10 = 5,120.', 'Biases: 10.', eq('5,120 + 10 = 5,130')], check=5130)
K.calc('h', 'Batch norm on the batch 2, 4, 6, 8 (ignore ε). What is the normalised value of 8? Give three decimals.', '1.342', 'Subtract the mean, divide by the standard deviation.',
       ['Mean = 5. Variance = (9 + 1 + 1 + 9) ÷ 4 = 5.', 'Standard deviation = √5 ≈ 2.2361.', eq('(8 − 5) ÷ 2.2361 ≈ 1.342')], check=3 / 5 ** 0.5, tol=0.0006)
K.calc('h', 'A cosine schedule starts at η₀ = 0.001 over T = 50 epochs (no warm up). What is the learning rate at epoch 25?', '0.0005', 'η = η₀ × ½(1 + cos(πt ÷ T)).',
       ['t ÷ T = 25 ÷ 50 = 0.5, and cos(π × 0.5) = 0.', '½ × (1 + 0) = 0.5.', eq('η = 0.001 × 0.5 = 0.0005')], check=0.0005, tol=1e-12)
K.calc('h', 'Step decay: the rate starts at 0.1 and is divided by 10 at epoch 30 and again at epoch 60. What is it at epoch 70?', '0.001', 'Two divisions by 10.',
       ['Epochs 0 to 29: 0.1.', 'Epochs 30 to 59: 0.01.', eq('From epoch 60: 0.001')], check=0.001, tol=1e-12)
K.calc('x', 'Train on 50,000 photos, batch 256, for 90 epochs. How many weight updates is that?', '17640', 'Iterations per epoch times epochs.',
       ['50,000 ÷ 256 = 195.3, so 196 iterations per epoch.', '196 × 90.', eq('= 17,640 updates'), 'Schedules are often written in iterations, so this number matters when you set them.'], check=17640)

# ---------------------------------------------------------------- assignments
K.assign('backprop2', 'm', 'Gradients of a two weight network',
         '<p>Write <code>grads(x, w1, w2, t)</code> for h = ReLU(w1·x), y = w2·h, L = (y − t)². Return <code>(L, dL_dw1, dL_dw2)</code> as floats, each rounded to 4 decimals. Add 0.0 after rounding so that −0.0 prints as 0.0.</p>',
         '''
def grads(x, w1, w2, t):
    # your code here
    pass
''', [('grads(2, 0.5, 3, 1)', (4.0, 24.0, 4.0)), ('grads(2, -0.5, 3, 1)', (1.0, 0.0, 0.0)), ('grads(1, 1, 1, 1)', (0.0, 0.0, 0.0))],
         '''
def grads(x, w1, w2, t):
    a = w1 * x
    h = max(0.0, a)
    y = w2 * h
    L = (y - t) ** 2
    dy = 2 * (y - t)
    dw2 = dy * h
    dw1 = dy * w2 * (1.0 if a > 0 else 0.0) * x
    return (round(float(L), 4) + 0.0, round(float(dw1), 4) + 0.0, round(float(dw2), 4) + 0.0)
''', 'Do the forward pass first and keep a, h and y. Then go backward from dL/dy.',
         '<p>The second test is a dead ReLU: the loss is 1 but neither weight gets any gradient, because h = 0 and the ReLU slope is 0. The third is a perfect guess, so all gradients vanish.</p>')
K.assign('batchnorm', 'e', 'Batch normalise a list',
         '<p>Write <code>batch_norm(xs, gamma=1.0, beta=0.0, eps=1e-5)</code> that returns γ·(x − μ) ÷ √(σ² + ε) + β for every value, rounded to 3 decimals. Use the population variance (divide by n).</p>',
         '''
def batch_norm(xs, gamma=1.0, beta=0.0, eps=1e-5):
    # your code here
    pass
''', [('batch_norm([2, 4, 6, 8])', [-1.342, -0.447, 0.447, 1.342]), ('batch_norm([2, 4, 6, 8], 2, 1)', [-1.683, 0.106, 1.894, 3.683]), ('batch_norm([5, 5], eps=1)', [0.0, 0.0])],
         '''
from math import sqrt

def batch_norm(xs, gamma=1.0, beta=0.0, eps=1e-5):
    mu = sum(xs) / len(xs)
    var = sum((x - mu) ** 2 for x in xs) / len(xs)
    return [round(gamma * (x - mu) / sqrt(var + eps) + beta, 3) for x in xs]
''', 'Mean first, then the variance, then the formula for each value.',
         '<p>The last test shows why ε exists: two equal values have zero variance, and without ε the division would fail.</p>')
K.assign('warmcos', 'm', 'Warm up then cosine',
         '<p>Write <code>lr_at(epoch, base, warmup, total)</code>. During the first <code>warmup</code> epochs return base·(epoch + 1) ÷ warmup. After that return base·½(1 + cos(π·(epoch − warmup) ÷ (total − warmup))). Round to 6 decimals.</p>',
         '''
from math import cos, pi

def lr_at(epoch, base, warmup, total):
    # your code here
    pass
''', [('lr_at(0, 0.001, 5, 50)', 0.0002), ('lr_at(5, 0.001, 5, 50)', 0.001), ('lr_at(50, 0.001, 5, 50)', 0.0), ('lr_at(27, 0.001, 5, 50)', 0.000517)],
         '''
from math import cos, pi

def lr_at(epoch, base, warmup, total):
    if epoch < warmup:
        return round(base * (epoch + 1) / warmup, 6)
    return round(base * 0.5 * (1 + cos(pi * (epoch - warmup) / (total - warmup))), 6)
''', 'Two cases: before and after the warm up.',
         '<p>At epoch 27.5 the cosine part would be exactly half way. Epoch 27 is just before it, so the rate is a little above base ÷ 2.</p>')
K.assign('mixup', 'e', 'Mix two labels',
         '<p>Write <code>mix_labels(y1, y2, lam)</code> where y1 and y2 are one hot lists of the same length. Return λ·y1 + (1 − λ)·y2 item by item as floats, rounded to 3 decimals.</p>',
         '''
def mix_labels(y1, y2, lam):
    # your code here
    pass
''', [('mix_labels([1, 0, 0], [0, 1, 0], 0.7)', [0.7, 0.3, 0.0]), ('mix_labels([0, 1], [0, 1], 0.4)', [0.0, 1.0]), ('mix_labels([1, 0], [0, 1], 1)', [1.0, 0.0])],
         '''
def mix_labels(y1, y2, lam):
    return [round(float(lam * a + (1 - lam) * b), 3) for a, b in zip(y1, y2)]
''', 'zip the two lists and combine each pair.',
         '<p>Mixing two photos of the same class (second test) leaves the label unchanged. The mixed labels always add up to 1, so cross entropy still works.</p>')

K.must('Backpropagation', 'The chain rule applied from the loss back to every weight. Forward values are stored for the backward pass. Example: x = 2, w₁ = 0.5, w₂ = 3, t = 1 gives L = 4, ∂L/∂w₂ = 4, ∂L/∂w₁ = 24.')
K.must('Learning rate and schedules', 'w ← w − η∇L. Too small is slow, too big diverges. Cosine: η₀·½(1 + cos(πt/T)). Warm up first for pretrained models and big batches. Epoch = full pass, iteration = one batch.')
K.must('Augmentation', 'Flip, random resized crop, colour jitter on single photos. Mixup blends photos and labels by λ, CutMix pastes a patch and mixes labels by area, mosaic joins four photos (YOLO). Never augment validation data.')
K.must('Transfer learning', 'Start from pretrained weights, replace the head (d × C + C parameters), freeze then unfreeze with a smaller backbone learning rate, keep the pretrained normalisation.')
K.must('Overfitting and batch norm', 'Training loss down, validation loss up means overfitting: more data, augmentation, weight decay, early stopping. Batch norm: (x − μ_B) ÷ √(σ_B² + ε), then γ and β. Batch statistics in train mode, running averages in eval mode.')

T = K.topic(
    slug='training-in-practice', topic='training', step=(5, 'Recognising what is in an image', 'cv-recognition', 'From hand made features to learned ones: how convolutional networks classify images and how confident they really are.', 'College'),
    title='Training in practice: backprop, augmentation and fine tuning', short='Training in practice', badge='5.2', minutes=60, added='2026-12-24',
    lead='Follow the gradient by hand through a two weight network, pick a learning rate and a schedule, make many training photos from one with flips, crops, mixup, cutmix and mosaic, fine tune a pretrained ResNet, spot overfitting, and run a full PyTorch training loop.',
    desc='Backpropagation and the chain rule, gradient descent, SGD, momentum, Adam and AdamW, cosine and warm up schedules, data augmentation, mixup, CutMix, mosaic, transfer learning, freezing, overfitting, weight decay, early stopping, batch normalisation and a PyTorch training loop.',
    summary='Backpropagation by hand, learning rates and schedules, augmentation recipes, transfer learning, overfitting and batch norm, and a complete PyTorch loop.',
    keywords=['backpropagation', 'chain rule', 'gradient descent', 'learning rate', 'cosine schedule', 'AdamW', 'data augmentation', 'mixup', 'cutmix', 'mosaic', 'transfer learning', 'fine tuning', 'overfitting', 'batch normalisation', 'PyTorch training loop'],
    recap='<p>Backpropagation is the chain rule run backward, and gradient descent uses it to nudge every weight. The learning rate and its schedule decide how big each nudge is. Augmentation and pretrained weights let small datasets train well, a validation set reveals overfitting, and batch norm keeps every layer\'s inputs steady.</p>')
