# Chapter 5.4: self supervised learning. Why labels are expensive, pretext tasks, contrastive learning
# (SimCLR and the InfoNCE loss), MoCo, BYOL, DINO, DINOv2 and DINOv3, masked autoencoders, linear probing
# against fine tuning.
# Sources: Chen et al. arXiv 2002.05709 (SimCLR), He et al. arXiv 1911.05722 (MoCo), Grill et al. arXiv 2006.07733
# (BYOL), Caron et al. arXiv 2104.14294 (DINO), Oquab et al. arXiv 2304.07193 (DINOv2), Simeoni et al.
# arXiv 2508.10104 and ai.meta.com/blog/dinov3-self-supervised-vision-model (DINOv3, 14 August 2025),
# He et al. arXiv 2111.06377 (MAE). Checked December 2026.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('labelcost', r'''
# How long does labelling take? A rough planning sketch with numbers you choose
photos = int(input("Photos to label (try 100000): "))
sec_class = 3            # seconds to pick one class for a photo
sec_box = 30             # seconds to draw one tight box
boxes_per_photo = 4
sec_mask = 90            # seconds to trace one object outline

hours = lambda s: round(photos * s / 3600)
print("class labels only :", hours(sec_class), "hours")
print("boxes             :", hours(sec_box * boxes_per_photo), "hours")
print("masks             :", hours(sec_mask * boxes_per_photo), "hours")
print("self supervised   : 0 hours of labelling for pretraining")
''', stdin='100000\n')

K.code('infonce', r'''
# InfoNCE loss for one anchor: one positive and three negatives, all unit vectors
from math import exp, log, sqrt

def unit(v):
    n = sqrt(sum(a * a for a in v))
    return [a / n for a in v]

def cos(a, b):
    return sum(x * y for x, y in zip(a, b))

anchor = unit([1.0, 0.2])
positive = unit([0.9, 0.4])             # another view of the same photo
negatives = [unit([-0.3, 1.0]), unit([-1.0, -0.2]), unit([0.2, -1.0])]
tau = float(input("Temperature tau (try 0.5, then 0.1): "))

sims = [cos(anchor, positive)] + [cos(anchor, n) for n in negatives]
logits = [s / tau for s in sims]
m = max(logits)
p_pos = exp(logits[0] - m) / sum(exp(l - m) for l in logits)
print("similarities:", [round(s, 3) for s in sims])
print("chance of picking the positive:", round(p_pos, 4))
print("InfoNCE loss:", round(-log(p_pos), 4))
''', stdin='0.5\n')

K.code('ema', r'''
# The momentum (EMA) teacher: it follows the student slowly
m = float(input("Momentum m (try 0.9, then 0.99): "))
student = [0.0, 1.0, 0.4, 1.6, 0.9, 1.3, 1.1]    # a noisy student weight over 7 steps
teacher = student[0]
for step, s in enumerate(student[1:], start=1):
    teacher = m * teacher + (1 - m) * s
    print(f"step {step}: student {s:.2f}  teacher {teacher:.4f}")
''', stdin='0.9\n')

L_DINO = r'''
# Frozen DINOv2 features plus a linear probe (pip install torch torchvision scikit-learn pillow)
import torch
from PIL import Image
from torchvision.transforms import v2
from sklearn.linear_model import LogisticRegression

# DINOv2 from torch.hub (the official repository facebookresearch/dinov2). ViT-S/14 is about 21 million parameters.
model = torch.hub.load("facebookresearch/dinov2", "dinov2_vits14").eval()
prep = v2.Compose([v2.Resize(256), v2.CenterCrop(224), v2.ToImage(), v2.ToDtype(torch.float32, scale=True),
                   v2.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])])

def embed(paths):
    with torch.no_grad():
        x = torch.stack([prep(Image.open(p).convert("RGB")) for p in paths])
        return model(x).numpy()                      # one 384 number vector per photo (the class token)

train_paths, train_labels = ["cat1.jpg", "cat2.jpg", "dog1.jpg", "dog2.jpg"], [0, 0, 1, 1]
probe = LogisticRegression(max_iter=1000).fit(embed(train_paths), train_labels)
print(probe.predict(embed(["mystery.jpg"])))         # 0 = cat, 1 = dog
'''

L_DINOV3 = r'''
# DINOv3 through Hugging Face transformers (pip install transformers torch pillow).
# The weights are gated: accept the DINOv3 licence on the model page and log in with huggingface-cli first.
# Look up the exact model id on huggingface.co/facebook, for example a ViT-S/16 distilled checkpoint.
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModel

model_id = "facebook/dinov3-vits16-pretrain-lvd1689m"     # check the current name on the model page
proc = AutoImageProcessor.from_pretrained(model_id)
model = AutoModel.from_pretrained(model_id).eval()
with torch.no_grad():
    out = model(**proc(images=Image.open("leaf.jpg"), return_tensors="pt"))
print(out.pooler_output.shape)                            # one global feature vector per image
'''

K.lesson('labels', 'Why labels are expensive', f'''
<p>Every model you have trained so far learned from <b>labels</b>: a person looked at each photo and wrote cat, or drew a box, or traced an outline. Labels are the most expensive part of computer vision. A class label takes a few seconds. A tight box takes much longer, and a careful outline of every object can take minutes. Medical images need doctors to label them, and a doctor\'s hour is costly. Meanwhile the world produces photos for free: phones, dashcams, satellites and shop cameras record billions every day, and almost none of them are labelled.</p>
<p>Think of how a baby learns. Nobody labels the world for a baby. It watches, touches and notices that things which move together belong together, that objects do not vanish when they go behind a sofa, and that a face looks the same from a slightly different angle. Only later does someone say dog, and by then one word is enough. <b>Self supervised learning</b> tries to give networks that kind of childhood.</p>
{code('labelcost')}
<p>The idea is simple: invent a task where the answer comes from the data itself, train a network to solve it on millions of unlabelled photos, and hope that solving it forces the network to learn useful features. Then, with only a few labels, train a small head on top. The invented task is called a <b>pretext task</b>. The real task you care about later is the <b>downstream task</b>.</p>
{table(['Stage', 'Data', 'Labels', 'What is learned'], [
    ['Self supervised pretraining', 'Millions of unlabelled photos', 'None, made from the data', 'General features: edges, parts, objects, layout'],
    ['Linear probe or fine tuning', 'Hundreds to thousands of photos', 'Your real labels', 'Your classes, boxes or masks']])}
{scene('measuring trees from space with DINOv3', '<p>In August 2025 Meta released DINOv3, a self supervised vision model trained without labels on 1.7 billion images. One of the examples in its announcement came from the World Resources Institute, which maps tree canopy height to track restoration projects. Labelling the height of every tree in satellite photos by hand is impossible at the scale of a country. Using DINOv3 features, the reported average error in a Kenya example fell from 4.1 metres with DINOv2 to 1.2 metres. The labels needed for the final step were few, because the backbone had already learned what trees, shadows and canopies look like from unlabelled images.</p>')}
{note('Self supervised does not mean no labels ever. It means no labels for the expensive pretraining stage. You still need a small labelled set to teach the final task and, always, to test it.', 'warn')}
''', kw=['labels', 'labelling cost', 'annotation', 'self supervised learning', 'unlabelled data', 'pretext task', 'downstream task', 'pretraining', 'DINOv3', 'canopy height'])

K.lesson('pretext', 'Pretext tasks: puzzles that teach', f'''
<p>The first self supervised methods were clever puzzles. Each one hides part of the information in a photo and asks the network to recover it. To solve the puzzle well, the network must understand the scene.</p>
{table(['Pretext task', 'How the answer is made', 'What it forces the network to learn'], [
    ['Rotation prediction (2018)', 'Rotate the photo by 0°, 90°, 180° or 270° and ask which', 'Which way is up: sky above, feet below, faces upright'],
    ['Jigsaw puzzle (2016)', 'Cut the photo into tiles, shuffle them, ask for the order', 'How object parts fit together'],
    ['Colourisation (2016)', 'Remove colour, ask for it back', 'That grass is green and sky is blue, which needs knowing what is grass'],
    ['Relative position (2015)', 'Show two patches, ask where the second sits relative to the first', 'Layout: an eye sits above a nose'],
    ['Masked image modelling (2021 onward)', 'Hide patches, ask for their content', 'Shapes and objects (lesson 5)']])}
<h3>The trap: shortcuts</h3>
<p>Networks are lazy in a clever way. If a puzzle can be solved by a trick, they find the trick. In the jigsaw task, tiles cut next to each other share edge pixels and lens colour fringes, so the network can match edges without understanding anything. Researchers had to leave gaps between tiles and jitter the colours. Designing a good pretext task means closing every shortcut, so that the only way to win is to understand the content.</p>
<h3>From puzzles to comparisons</h3>
<p>Puzzle methods worked, but the features they learned lagged well behind supervised ImageNet features. Around 2019 and 2020 a different idea took over: instead of predicting a hidden detail, compare whole photos. Two views of the same photo should give similar features, and views of different photos should give different features. This family, <b>contrastive learning</b>, was the first to close the gap with supervised learning.</p>
{fx('The shared idea', 'features(view<sub>1</sub>) ≈ features(view<sub>2</sub>)', 'Two augmentations of one photo (crop, colour change, blur) must map to nearby points. Augmentation now defines what the network should ignore.', key=True)}
{note('The augmentations decide what the network learns to ignore. Strong colour jitter teaches it that colour does not matter, which is wrong if you later classify ripe and unripe fruit. Choose augmentations that match your downstream task.', 'tip')}
''', kw=['pretext task', 'rotation prediction', 'jigsaw', 'colourisation', 'relative position', 'shortcut', 'contrastive learning', 'views', 'augmentation invariance'])

K.lesson('contrastive', 'Contrastive learning: SimCLR and the InfoNCE loss', f'''
<p><b>SimCLR</b> (Chen, Kornblith, Norouzi and Hinton, Google, 2020) is the clearest contrastive method, and its recipe fits on one line: take a batch of photos, make two random augmentations of each, pass all of them through the same network, and train so that the two views of each photo end up close together and far from the views of every other photo.</p>
{steps('One SimCLR step with a batch of N photos', [
    'Make two augmented views of each photo: random crop and resize, flip, strong colour jitter, blur. That is 2N views.',
    'A backbone (for example ResNet-50) turns each view into a feature vector. A small projection head maps it to the vector used in the loss.',
    'Normalise every vector to length 1, so the dot product of two vectors is their cosine similarity.',
    'For each view, its partner is the positive. The other 2N − 2 views are negatives.',
    'Apply the InfoNCE loss to every view, average, and backpropagate.'])}
{fx('InfoNCE loss for one anchor', 'ℓ = −log ' + frac('exp(sim(<i>z</i><sub><i>i</i></sub>, <i>z</i><sub><i>j</i></sub>) ÷ τ)', 'Σ<sub><i>k</i> ≠ <i>i</i></sub> exp(sim(<i>z</i><sub><i>i</i></sub>, <i>z</i><sub><i>k</i></sub>) ÷ τ)'), 'sim is cosine similarity, <i>j</i> is the positive, the sum runs over the positive and all negatives, and τ is the temperature.', key=True)}
<p>Read InfoNCE as a multiple choice quiz. The network is shown an anchor and a line up of candidates and must pick the one that came from the same photo. The loss is the cross entropy of that choice, exactly the classification loss from chapter 5.1, where the classes are the candidates.</p>
{viz('infonce')}
{code('infonce')}
<h3>Three things that matter</h3>
<p><b>The temperature τ.</b> Dividing by a small τ (such as 0.1) stretches the differences between similarities, so the loss focuses on the hardest negatives, the ones that look most like the anchor. <b>Many negatives.</b> More negatives make the quiz harder and the features better. SimCLR used very large batches, thousands of photos, which needs many accelerators. <b>Strong augmentation.</b> The paper found that combining random crops with colour distortion was crucial. Without colour jitter, the network can match views by their colour histograms alone, a shortcut.</p>
<p>The result was a turning point. The SimCLR abstract reports that a linear classifier trained on its frozen features reached 76.5% top 1 accuracy on ImageNet, matching a fully supervised ResNet-50. Fine tuned with only 1% of the ImageNet labels, it reached 85.8% top 5 accuracy.</p>
{deep('why the projection head is thrown away', '<p>SimCLR computes the loss on the output of a small MLP head, but uses the features from before the head for downstream tasks. The head is trained to be invariant to the augmentations, so it throws away information such as colour and orientation, which the loss does not reward. The layer before it still keeps that information, which may be useful later. Removing the head after pretraining gave clearly better linear probe results in the paper.</p>')}
''', kw=['SimCLR', 'contrastive learning', 'InfoNCE', 'NT-Xent', 'temperature', 'positive pair', 'negative pairs', 'cosine similarity', 'projection head', 'large batch', 'linear evaluation'])

K.lesson('momentum', 'MoCo, BYOL and DINO: learning from a slow teacher', f'''
<p>SimCLR needs huge batches to get enough negatives. Three famous methods found ways around that, and all three use the same quiet hero: a <b>momentum teacher</b>.</p>
<h3>MoCo: a queue of negatives</h3>
<p><b>MoCo</b> (Momentum Contrast, He and colleagues, Facebook AI, 2019) keeps a long <b>queue</b> of feature vectors from recent batches and uses them as negatives. The batch can stay small while the quiz has tens of thousands of candidates (the paper\'s default queue holds 65,536). But the old features in the queue came from an older version of the network. To keep them consistent, the keys are made by a second encoder that changes slowly: its weights are a moving average of the main encoder\'s weights.</p>
{fx('Momentum (EMA) update', 'θ<sub>teacher</sub> ← <i>m</i> θ<sub>teacher</sub> + (1 − <i>m</i>) θ<sub>student</sub>', '<i>m</i> is close to 1 (MoCo uses 0.999). The teacher gets no gradient. It is only an average of past students.', key=True)}
{viz('emateach')}
{code('ema')}
<h3>BYOL: no negatives at all</h3>
<p><b>BYOL</b> (Bootstrap Your Own Latent, Grill and colleagues, DeepMind, 2020) surprised everyone by dropping negatives completely. An online network sees one view and tries to predict what the momentum teacher outputs for the other view. Why does it not simply output the same constant for every photo, which would make the prediction trivially perfect? That failure is called <b>collapse</b>. In BYOL, an extra predictor on the student side and the slow moving teacher together keep it from collapsing in practice. The abstract reports 74.3% ImageNet linear accuracy with a ResNet-50.</p>
<h3>DINO: self distillation with no labels</h3>
<p><b>DINO</b> (Caron and colleagues, Facebook AI, 2021) turned this into a teacher and student game for Vision Transformers. The teacher sees two large crops of a photo and the student sees those plus several small crops. Both output a probability over a set of learned prototypes, and the student is trained to match the teacher\'s distribution with cross entropy. Two tricks prevent collapse: <b>centering</b> subtracts a running average from the teacher\'s scores, so no prototype can win every photo, and <b>sharpening</b> uses a low teacher temperature, so the teacher\'s answer is never flat.</p>
{viz('dinocs')}
<p>DINO with ViT-Base reached 80.1% ImageNet linear accuracy, and its attention maps showed something new: without any labels, the class token learned to attend to the main object, almost like a segmentation mask. Matching small crops to large crops teaches local to global understanding: a crop of an ear must agree with the whole dog.</p>
{table(['Method', 'Negatives', 'Teacher', 'Collapse prevented by'], [
    ['SimCLR', 'Rest of the large batch', 'None (same network)', 'Negatives'],
    ['MoCo', 'Queue of past keys', 'Momentum encoder', 'Negatives'],
    ['BYOL', 'None', 'Momentum encoder', 'Predictor plus slow teacher'],
    ['DINO', 'None', 'Momentum encoder', 'Centering plus sharpening']])}
''', kw=['MoCo', 'momentum contrast', 'queue', 'momentum encoder', 'EMA', 'exponential moving average', 'BYOL', 'collapse', 'DINO', 'self distillation', 'centering', 'sharpening', 'multi crop', 'prototypes'])

K.lesson('mae', 'Masked autoencoders and the DINOv2 and DINOv3 backbones', f'''
<p>Language models learn by filling in missing words: the cat sat on the ___. <b>Masked autoencoders</b> (MAE, He and colleagues, Meta, 2021) do the same with images. Cut the photo into patches, hide most of them at random, and ask the network to rebuild the hidden patches.</p>
<p>The surprise was how much to hide. Words carry a lot of meaning, so hiding 15% of a sentence is already hard. Image patches are very repetitive: a hidden patch of sky can be guessed from the sky next to it. To make the puzzle require real understanding, MAE hides <b>75%</b> of the patches. And because the encoder only processes the visible 25%, it runs about three or more times faster during pretraining.</p>
{viz('maemask')}
{fxs(
    fx('MAE loss', 'L = ' + frac('1', '|<i>M</i>|') + ' Σ<sub><i>i</i> ∈ <i>M</i></sub> ‖x̂<sub><i>i</i></sub> − <i>x</i><sub><i>i</i></sub>‖²', 'Mean squared pixel error, counted only over the set <i>M</i> of masked patches.', key=True),
    fx('Encoder tokens', 'visible = <i>N</i> (1 − <i>r</i>)', 'For 196 patches and <i>r</i> = 0.75: 49 visible tokens, so attention pairs drop from 38,416 to 2,401.'))}
<p>The encoder is a large ViT. The decoder is small and only used during pretraining. Afterwards it is thrown away and the encoder becomes the backbone. The MAE abstract reports that a ViT-Huge pretrained this way and then fine tuned reached 87.8% on ImageNet-1K, the best among methods using only that data at the time.</p>
<h3>DINOv2 and DINOv3: backbones you can use frozen</h3>
<p><b>DINOv2</b> (Meta, 2023) scaled DINO style training up, combining it with a masked patch objective, a 1 billion parameter ViT, and a carefully curated dataset of 142 million images built by an automatic pipeline. The big model was then distilled into smaller ones. The key result for engineers: DINOv2 features are good enough to use <b>frozen</b>, without any fine tuning, for classification, segmentation, depth estimation and retrieval.</p>
<p><b>DINOv3</b> was released by Meta on 14 August 2025. It scales the model to 7 billion parameters and the training data to 1.7 billion images, and the announcement reports results across 15 visual tasks and more than 60 benchmarks. It adds a technique called Gram anchoring to keep the dense, per patch features sharp during long training. Smaller distilled ViT and ConvNeXt versions are released for everyday use. As of December 2026 DINOv3 is the newest model in this family. Check the licence on the model page before you ship it in a product.</p>
{local('DINOv2 features and a linear probe', L_DINO, 'python', 'torch.hub downloads the code and weights from the official DINOv2 repository the first time. Four photos are only enough to show the code. Use at least a few dozen per class.')}
{local('DINOv3 with Hugging Face transformers', L_DINOV3, 'python', 'Model ids change as new checkpoints appear, so copy the id from the model page. The gated download needs a free Hugging Face account.')}
''', kw=['masked autoencoder', 'MAE', 'masked image modelling', 'mask ratio', 'reconstruction', 'encoder', 'decoder', 'DINOv2', 'DINOv3', 'Gram anchoring', 'frozen backbone', 'distillation', 'LVD-142M', 'torch.hub'])

K.lesson('probe', 'Linear probing or fine tuning: using what was learned', f'''
<p>After pretraining you have a backbone full of good features. There are two ways to use it, and they are also the two ways to judge how good a self supervised method is.</p>
{table(['', 'Linear probe', 'Fine tuning'], [
    ['What trains', 'Only a single linear layer on top. The backbone is frozen', 'Everything, usually with a small learning rate'],
    ['Cost', 'Very cheap. Features can be computed once and stored', 'A full training run for each task'],
    ['Labels needed', 'Few', 'More'],
    ['What it measures', 'How directly usable the features are', 'How good a starting point the weights are'],
    ['Typical winner', 'Contrastive and DINO style features', 'MAE style features close the gap or win']])}
<p>These two measures can disagree. MAE features score lower on linear probes than DINO features, because rebuilding pixels keeps a lot of low level detail that a single linear layer cannot untangle. But when fine tuned, MAE is excellent. If your project can afford fine tuning, both are fine starting points. If you want one frozen backbone that serves many tasks, such as search, clustering and quick classifiers, DINOv2 or DINOv3 style features are the usual choice in 2026.</p>
{fxs(
    fx('Linear probe', 'ŷ = SoftMax(<b>W</b> · <i>f</i>(<i>x</i>) + <b>b</b>)', '<i>f</i> is the frozen backbone. Only <b>W</b> and <b>b</b> learn. For 384 features and 10 classes that is 3,850 numbers.', key=True),
    fx('k nearest neighbours', 'ŷ = majority class of the <i>k</i> closest training features', 'An even simpler test with no training at all. DINO reported 78.3% ImageNet top 1 with k-NN on a small ViT.'))}
{lab('a ten minute experiment', '<p>Take 20 photos each of two things you can find at home, for example mugs and shoes. Run the DINOv2 listing to get a feature vector for each photo, train the linear probe on 15 per class and test on the other 5. Then try the k nearest neighbour rule with k = 3 using cosine similarity. With good self supervised features, both usually work very well even with this tiny dataset.</p>')}
{ladder(
    '<p>Labels are slow to make, but photos are everywhere. Self supervised learning invents games, like matching two crops of the same photo or filling in hidden squares, so a network can learn from photos with no labels. Later, a few labels are enough to teach the real task.</p>',
    '<p>Contrastive methods such as SimCLR pull two augmented views together and push other photos away with the InfoNCE loss, −log of the SoftMax of the positive\'s similarity over τ. MoCo keeps a queue of negatives and a momentum encoder. BYOL and DINO drop negatives and avoid collapse with a slow teacher. MAE hides 75% of patches and rebuilds them.</p>',
    '<p>The temperature sets how strongly hard negatives are weighted. The EMA teacher θ ← mθ + (1 − m)θ<sub>student</sub> gives stable targets. DINO avoids collapse with centring (against one dominant prototype) and sharpening (against a uniform output). Linear probes and fine tuning measure different things: MAE is weaker under a linear probe but strong after fine tuning.</p>',
    '<p>Frontier work scales data curation and model size (DINOv2 with 1 billion parameters, DINOv3 with 7 billion and 1.7 billion images), keeps dense features sharp over long training (Gram anchoring), and mixes self supervision with weak text supervision as in CLIP and SigLIP. Open questions: what makes a dataset good for self supervision, how to evaluate features beyond ImageNet, and how to learn from video, where time itself gives free supervision.</p>')}
''', kw=['linear probe', 'linear evaluation', 'fine tuning', 'frozen features', 'k nearest neighbours', 'k-NN', 'feature quality', 'downstream evaluation', 'retrieval', 'clustering'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What makes self supervised learning different from supervised learning?', ['It uses no data', 'It creates its training targets from the data itself, so no human labels are needed for pretraining', 'It only works on text', 'It never needs a test set'], 1,
       'Where do the answers come from?', 'A pretext task such as matching two views or filling hidden patches gives free targets from unlabelled photos.')
K.quiz('e', 'In contrastive learning, what is a positive pair?', ['Two photos of different classes', 'Two augmented views of the same photo', 'A photo and its label', 'Two identical pixels'], 1,
       'Same photo, different crops.', 'The two views come from the same source image, so their features should agree.')
K.quiz('e', 'What fraction of patches does MAE usually hide?', ['15%', '50%', '75%', '100%'], 2,
       'Much more than language models hide.', 'MAE masks 75% because image patches are very redundant, and hiding fewer makes the puzzle too easy.')
K.quiz('m', 'What does a low temperature τ do in InfoNCE?', ['Makes all candidates equal', 'Stretches the similarity differences so the loss focuses on hard negatives', 'Removes the positive', 'Has no effect'], 1,
       'Dividing by a small number.', 'sim ÷ τ grows when τ is small, so SoftMax becomes sharp and the closest negatives dominate the loss.')
K.quiz('m', 'Why does MoCo use a momentum encoder for its queue?', ['To make the model bigger', 'So the stored keys from past batches stay consistent with each other as the network changes slowly', 'To remove negatives', 'To speed up the GPU'], 1,
       'Old keys came from older weights.', 'A slowly moving key encoder makes the features in the queue comparable, which lets the queue be large.')
K.quiz('m', 'What is collapse in self supervised learning?', ['The GPU runs out of memory', 'The network outputs the same features for every image, which trivially satisfies "views agree"', 'Training finishes early', 'The loss becomes negative'], 1,
       'The lazy perfect answer.', 'If all images map to one point, any two views agree. Negatives, predictors, centring and sharpening are ways to prevent this.')
K.quiz('m', 'Which method uses no negative pairs?', ['SimCLR', 'MoCo', 'BYOL', 'All three use negatives'], 2,
       'Bootstrap your own latent.', 'BYOL predicts the momentum teacher\'s output for another view, without any negatives.')
K.quiz('h', 'In DINO, what does centring the teacher output prevent?', ['Overfitting', 'One prototype winning for every image', 'Small crops', 'Slow training'], 1,
       'Subtract a running average.', 'Centring removes a bias toward any dimension that is high for all images. Sharpening handles the opposite risk of a flat output.')
K.quiz('h', 'An MAE encoder sees 196 patches with a 75% mask. How many tokens does it process?', ['147', '98', '49', '196'], 2,
       'Only the visible ones.', '196 × 0.25 = 49. The hidden patches are not sent to the encoder at all, which is why MAE is fast.')
K.quiz('h', 'Why can MAE score lower than DINO on a linear probe but well after fine tuning?', ['MAE is smaller', 'Pixel reconstruction keeps low level detail that one linear layer cannot separate, but fine tuning can reshape it', 'MAE has no encoder', 'Linear probes are broken'], 1,
       'What does rebuilding pixels reward?', 'MAE features are rich but not linearly organised by class. Fine tuning adapts them.')
K.quiz('x', 'Why does SimCLR need strong colour jitter?', ['To make photos prettier', 'Without it, views of the same photo can be matched by their colour histograms alone, a shortcut that teaches little', 'To reduce batch size', 'Because ResNet needs colour'], 1,
       'What is the cheapest way to tell two crops come from one photo?', 'Crops of one photo share colour statistics. Colour distortion removes this cue so the network must use shape and content.')
K.quiz('x', 'Which statement about DINOv3 (August 2025) matches Meta\'s announcement?', ['It needs labelled data', 'A self supervised model scaled to 7 billion parameters and 1.7 billion images, with smaller distilled versions', 'It is a text model', 'It only works on satellite images'], 1,
       'Scale of model and data.', 'Meta reports scaling to 7B parameters and 1.7B images, evaluation on 15 tasks and over 60 benchmarks, and release of distilled ViT and ConvNeXt models.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Labelling one box takes 30 seconds. How many hours to label 100,000 photos with 4 boxes each? Round to a whole number.', '3333', 'seconds = photos × boxes × 30.',
       ['100,000 × 4 = 400,000 boxes.', '400,000 × 30 = 12,000,000 seconds.', eq('12,000,000 ÷ 3,600 ≈ 3,333 hours'), 'That is well over a year of full time work for one person.'], check=round(12000000 / 3600))
K.calc('e', 'MAE hides 75% of 196 patches. How many patches stay visible?', '49', 'visible = N × (1 − r).',
       ['1 − 0.75 = 0.25.', '196 × 0.25.', eq('= 49')], check=49)
K.calc('e', 'Two unit vectors are 60° apart. What is their cosine similarity?', '0.5', 'cos of the angle.',
       ['For unit vectors, similarity = cos θ.', 'θ = 60°.', eq('cos 60° = 0.5')], check=0.5, tol=1e-9)
K.calc('m', 'A batch of N = 256 photos gives 2N views in SimCLR. How many negatives does each view have?', '510', '2N − 2.',
       ['2N = 512 views.', 'Remove the view itself and its positive.', eq('512 − 2 = 510')], check=510)
K.calc('m', 'Similarities: positive 0.9, negatives 0.1 and 0.1. With τ = 1, what is the chance of picking the positive? Give three decimals.', '0.527', 'e^0.9 ÷ (e^0.9 + 2e^0.1).',
       ['e^0.9 ≈ 2.4596, e^0.1 ≈ 1.1052.', 'Denominator: 2.4596 + 2.2103 = 4.6699.', eq('2.4596 ÷ 4.6699 ≈ 0.527')], check=2.718281828 ** 0.9 / (2.718281828 ** 0.9 + 2 * 2.718281828 ** 0.1), tol=0.0006)
K.calc('m', 'Continue: what is the InfoNCE loss −ln(p) for that chance? Give three decimals.', '0.641', 'Natural logarithm.',
       ['ln 0.5267 ≈ −0.6411.', 'Take the negative.', eq('loss ≈ 0.641')], check=0.6411, tol=0.0015)
K.calc('m', 'Same similarities but τ = 0.1. What is the chance of picking the positive? Give four decimals.', '0.9993', 'Divide every similarity by 0.1 first.',
       ['Logits: 9, 1, 1.', 'e⁹ ≈ 8,103.08, e¹ ≈ 2.718.', eq('8,103.08 ÷ (8,103.08 + 5.437) ≈ 0.9993'), 'The same similarities give a much sharper choice at low temperature.'], check=2.718281828 ** 9 / (2.718281828 ** 9 + 2 * 2.718281828), tol=0.00006)
K.calc('m', 'EMA teacher: teacher 1.0, student 2.0, m = 0.9. What is the new teacher value?', '1.1', 'm × teacher + (1 − m) × student.',
       ['0.9 × 1.0 = 0.9.', '0.1 × 2.0 = 0.2.', eq('0.9 + 0.2 = 1.1')], check=1.1, tol=1e-9)
K.calc('h', 'The student stays at 2.0 and the teacher starts at 0 with m = 0.99. What is the teacher after 100 steps? Give three decimals.', '1.268', 'Teacher = 2 × (1 − m^steps).',
       ['After k steps the gap to 2 shrinks by a factor m each time.', '0.99^100 ≈ 0.3660.', eq('2 × (1 − 0.3660) ≈ 1.268')], check=2 * (1 - 0.99 ** 100), tol=0.0006)
K.calc('h', 'Encoder attention pairs for MAE on 196 patches at 75% masking, against no masking. By what factor do they drop?', '16', '(N ÷ visible)².',
       ['Without masking: 196² = 38,416 pairs.', 'With masking: 49² = 2,401 pairs.', eq('38,416 ÷ 2,401 = 16')], check=16)
K.calc('h', 'A linear probe on 384 features for 10 classes. How many numbers does it learn?', '3850', '384 × 10 weights plus 10 biases.',
       ['Weights: 384 × 10 = 3,840.', 'Biases: 10.', eq('3,840 + 10 = 3,850')], check=3850)
K.calc('x', 'DINOv3 used 1.7 billion images against DINOv2\'s curated 142 million. Roughly how many times more images is that? Give one decimal.', '12.0', '1,700 ÷ 142.',
       ['1.7 billion = 1,700 million.', '1,700 ÷ 142 ≈ 11.97.', eq('≈ 12.0 times'), 'This matches Meta\'s description of a dataset about 12 times larger.'], check=1700 / 142, tol=0.06)

# ---------------------------------------------------------------- assignments
K.assign('info_nce', 'm', 'InfoNCE for one anchor',
         '<p>Write <code>info_nce(sims, tau)</code>. <code>sims[0]</code> is the similarity to the positive and the rest are negatives. Return −ln(e<sup>s₀/τ</sup> ÷ Σ e<sup>s/τ</sup>) rounded to 4 decimals. Subtract the largest logit before exp.</p>',
         '''
from math import exp, log

def info_nce(sims, tau):
    # your code here
    pass
''', [('info_nce([0.9, 0.1, 0.1], 1.0)', 0.6411), ('info_nce([0.5, 0.5], 1.0)', 0.6931), ('info_nce([0.9, 0.1, 0.1], 0.1)', 0.0007)],
         '''
from math import exp, log

def info_nce(sims, tau):
    logits = [s / tau for s in sims]
    m = max(logits)
    total = sum(exp(l - m) for l in logits)
    return round(-(logits[0] - m - log(total)), 4)
''', '−log p = −(logit₀ − m) + log Σ exp(logit − m).',
         '<p>The second test, a positive no closer than the negative, gives ln 2: the network has a coin flip chance. The third shows how a small temperature drives the loss toward zero once the positive is clearly closest.</p>')
K.assign('ema_update', 'e', 'The momentum teacher',
         '<p>Write <code>ema(teacher, students, m)</code> that applies teacher ← m·teacher + (1 − m)·s for each value in <code>students</code> in order and returns the final teacher rounded to 4 decimals.</p>',
         '''
def ema(teacher, students, m):
    # your code here
    pass
''', [('ema(1.0, [2.0], 0.9)', 1.1), ('ema(0.0, [1.0, 1.0, 1.0], 0.5)', 0.875), ('ema(3.0, [10.0, -10.0], 1.0)', 3.0)],
         '''
def ema(teacher, students, m):
    for s in students:
        teacher = m * teacher + (1 - m) * s
    return round(teacher, 4)
''', 'Loop over the students and update the teacher each time.',
         '<p>With m = 1 the teacher never moves, and with m = 0 it copies the student. Real methods use values such as 0.99 to 0.999.</p>')
K.assign('mask_count', 'e', 'Patches seen by an MAE encoder',
         '<p>Write <code>mae_visible(size, patch, ratio)</code> that returns how many patches stay visible: N − round(N · ratio) where N = (size // patch)².</p>',
         '''
def mae_visible(size, patch, ratio):
    # your code here
    pass
''', [('mae_visible(224, 16, 0.75)', 49), ('mae_visible(224, 14, 0.75)', 64), ('mae_visible(224, 16, 0.0)', 196)],
         '''
def mae_visible(size, patch, ratio):
    n = (size // patch) ** 2
    return n - round(n * ratio)
''', 'Count the patches, then remove the hidden ones.',
         '<p>With patch 14 there are 256 patches and 64 stay visible. Fewer visible tokens means a much cheaper encoder.</p>')
K.assign('knn_probe', 'h', 'A k nearest neighbour classifier on features',
         '<p>Write <code>knn(train, labels, query, k)</code>. <code>train</code> is a list of feature vectors, <code>labels</code> their classes. Use cosine similarity, take the k most similar training vectors, and return the most common label among them (on a tie, the label of the single most similar vector).</p>',
         '''
from math import sqrt

def knn(train, labels, query, k):
    # your code here
    pass
''', [('knn([[1, 0], [0.9, 0.1], [0, 1], [0.1, 0.9]], ["cat", "cat", "dog", "dog"], [0.8, 0.3], 3)', 'cat'),
      ('knn([[1, 0], [0, 1]], ["a", "b"], [0.2, 1.0], 1)', 'b'),
      ('knn([[1, 0], [0, 1]], ["a", "b"], [1, 0.9], 2)', 'a')],
         '''
from math import sqrt

def knn(train, labels, query, k):
    def cos(a, b):
        return sum(x * y for x, y in zip(a, b)) / (sqrt(sum(x * x for x in a)) * sqrt(sum(y * y for y in b)))
    order = sorted(range(len(train)), key=lambda i: cos(train[i], query), reverse=True)[:k]
    votes = {}
    for i in order:
        votes[labels[i]] = votes.get(labels[i], 0) + 1
    best = max(votes.values())
    for i in order:
        if votes[labels[i]] == best:
            return labels[i]
''', 'Sort the indices by similarity, keep k, count the labels.',
         '<p>The last test is a tie between a and b, broken by the closest vector. k-NN on frozen DINO features is a quick way to test a backbone with no training at all.</p>')

K.must('Why self supervision', 'Labels are slow and costly, unlabelled photos are free. A pretext task makes targets from the data. Pretrain without labels, then use a few labels for the downstream task.')
K.must('Contrastive learning', 'Two augmented views of a photo are pulled together, others pushed apart. InfoNCE = −log(e^(sim⁺/τ) ÷ Σe^(sim/τ)). Small τ focuses on hard negatives. SimCLR: big batches and strong colour jitter.')
K.must('Momentum teacher', 'θ_t ← mθ_t + (1 − m)θ_s with m near 1. MoCo uses it for a queue of negatives, BYOL and DINO for targets without negatives. Collapse = same output for every image.')
K.must('DINO and MAE', 'DINO: student matches a centred and sharpened teacher over prototypes, multi crop. MAE: hide 75% of patches, encode only the visible ones, rebuild the hidden ones with MSE.')
K.must('Using the backbone', 'Linear probe trains only a linear head on frozen features. Fine tuning trains everything. DINOv2 (1B parameters, 142M curated images) and DINOv3 (7B, 1.7B images, August 2025) are strong frozen backbones.')

T = K.topic(
    slug='self-supervised', topic='ssl', step=(5, 'Recognising what is in an image', 'cv-recognition', 'From hand made features to learned ones: how convolutional networks classify images and how confident they really are.', 'College'),
    title='Self supervised learning: SimCLR, MoCo, DINO and MAE', short='Self supervised learning', badge='5.4', minutes=55, added='2026-12-24',
    lead='Learn features from photos with no labels. Compute the InfoNCE loss by hand, see why a slow momentum teacher keeps training stable, how DINO avoids collapse, why MAE hides three quarters of an image, and how to use DINOv2 and DINOv3 features with a linear probe.',
    desc='Labelling cost, pretext tasks, contrastive learning, SimCLR, InfoNCE and temperature, MoCo, BYOL, momentum teachers and collapse, DINO centring and sharpening, masked autoencoders, DINOv2, DINOv3, linear probing, k-NN and fine tuning.',
    summary='Why labels are expensive, pretext tasks, SimCLR and InfoNCE, MoCo, BYOL and DINO, MAE, DINOv2 and DINOv3, linear probing against fine tuning.',
    keywords=['self supervised learning', 'pretext task', 'contrastive learning', 'SimCLR', 'InfoNCE', 'temperature', 'MoCo', 'BYOL', 'DINO', 'DINOv2', 'DINOv3', 'masked autoencoder', 'MAE', 'linear probe', 'collapse'],
    recap='<p>Self supervised learning turns unlabelled photos into training signal. Contrastive methods pull two views of a photo together with InfoNCE, momentum teachers give stable targets, DINO avoids collapse with centring and sharpening, and MAE learns by rebuilding hidden patches. The resulting backbones, such as DINOv2 and DINOv3, can be used frozen with only a few labels.</p>')
