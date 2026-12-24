# Chapter 15c: shipping a vision model responsibly. Face recognition bias (Gender Shades, NIST FRVT Part 3), dataset
# bias and per-group fairness metrics, privacy and consent with the EU AI Act and the India DPDP Act, saliency maps,
# Grad-CAM with its maths, occlusion tests, adversarial examples and robustness, and model cards.
# Facts checked (December 2026): Gender Shades error rates up to 34.7% for darker-skinned women and at most 0.8% for
# lighter-skinned men across three commercial systems, IJB-A 79.6% and Adience 86.2% lighter-skinned. NISTIR 8280
# (19 December 2019): 189 algorithms from 99 developers, 18.27 million images of 8.49 million people, false positive
# differentials from a factor of 10 to beyond 100. EU AI Act in force 1 August 2024, prohibitions apply from 2 February
# 2025, Digital Omnibus (EU) 2026/1744 in force 27 July 2026 moves Annex III high-risk duties to 2 December 2027 and
# Annex I to 2 August 2028. India DPDP Act 11 August 2023, Rules notified 14 November 2025 with an 18 month phase in,
# penalty up to 250 crore rupees for failing to keep security safeguards. Robert Williams: wrongful arrest in Detroit
# in January 2020, settlement in June 2024.
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local

K = Kit()

K.code('rates', r'''
# Error rates for each group from a face matcher's results
# Each row: group, the truth (1 = same person), the decision (1 = called a match)
rows = [("A", 1, 1), ("A", 1, 1), ("A", 1, 0), ("A", 0, 0), ("A", 0, 0), ("A", 0, 0), ("A", 0, 0), ("A", 0, 1),
        ("B", 1, 1), ("B", 1, 0), ("B", 1, 0), ("B", 0, 1), ("B", 0, 1), ("B", 0, 0), ("B", 0, 0), ("B", 0, 0)]
group = input("Which group (A, B or all): ").strip()

def rates(rs):
    tp = sum(1 for _, t, d in rs if t == 1 and d == 1)
    fn = sum(1 for _, t, d in rs if t == 1 and d == 0)
    fp = sum(1 for _, t, d in rs if t == 0 and d == 1)
    tn = sum(1 for _, t, d in rs if t == 0 and d == 0)
    return tp / (tp + fn), fp / (fp + tn), (tp + tn) / len(rs)

pick = rows if group == "all" else [r for r in rows if r[0] == group]
tpr, fpr, acc = rates(pick)
print("true match rate:", round(tpr, 3))
print("false match rate:", round(fpr, 3))
print("accuracy:", round(acc, 3))
''', stdin='B\n')

K.code('gradcam', r'''
# Grad-CAM on two tiny 3 x 3 feature maps, with NumPy
import numpy as np

A = np.array([[[0, 1, 2], [1, 3, 1], [0, 1, 0]],        # feature map 1
              [[2, 0, 0], [0, 0, 0], [0, 0, 1]]], float)  # feature map 2
G = np.array([[[0.2, 0.1, 0.3], [0.1, 0.4, 0.2], [0.0, 0.1, 0.2]],    # d score / d map 1
              [[-0.3, 0.0, -0.1], [0.0, -0.2, 0.0], [-0.1, 0.0, -0.2]]])  # d score / d map 2

alpha = G.mean(axis=(1, 2))                  # one weight per map: the average gradient
print("alpha:", np.round(alpha, 3))
cam = np.maximum(0, np.tensordot(alpha, A, axes=1))   # weighted sum of maps, then ReLU
print("heat map:")
print(np.round(cam, 3))
r, c = np.unravel_index(cam.argmax(), cam.shape)
print("hottest cell: row", r, "column", c)
''')

K.code('fgsm', r'''
# The fast gradient sign method on a linear classifier with 100 pixels
import numpy as np

rng = np.random.default_rng(0)
w = rng.normal(0, 1, 100)                    # one weight per pixel
x = rng.uniform(0.2, 0.8, 100)               # the picture, values 0 to 1
b = 0.5 - w @ x                              # chosen so the clean score is 0.5
eps = float(input("epsilon: "))

score = lambda v: w @ v + b
x_adv = np.clip(x - eps * np.sign(w), 0, 1)  # the gradient of the score is w, so step against it
print("clean score:", round(score(x), 3), "->", "cat" if score(x) > 0 else "not cat")
print("attacked score:", round(score(x_adv), 3), "->", "cat" if score(x_adv) > 0 else "not cat")
print("largest pixel change:", round(np.abs(x_adv - x).max(), 3))
print("sum of |w|:", round(np.abs(w).sum(), 2))
''', stdin='0.01\n')

# ---------------------------------------------------------------- lessons
K.lesson('bias', 'When a face system fails some people more', f'''
<p>A model can be accurate on average and still fail one group of people far more often. Face analysis is where this was first measured carefully, and where the harm is easiest to see.</p>
<h3>Gender Shades (2018)</h3>
<p>Joy Buolamwini and Timnit Gebru tested three commercial gender classifiers from Microsoft, IBM and Face++. They built a new benchmark of parliament members' photos, balanced by gender and by skin type on the Fitzpatrick scale, a six point scale dermatologists use. They found that two popular face datasets of the time were mostly lighter-skinned: 79.6% in IJB-A and 86.2% in Adience.</p>
<p>The results split sharply. For lighter-skinned men the error rate was at most 0.8%. For darker-skinned women it reached 34.7%. One average accuracy number would have hidden this completely.</p>
<h3>NIST FRVT Part 3 (2019)</h3>
<p>The US National Institute of Standards and Technology then ran a much larger test of face recognition, the kind that checks whether two photos show the same person. The report, NISTIR 8280 from 19 December 2019, covered 189 algorithms from 99 developers on 18.27 million images of 8.49 million people.</p>
{table(['What NIST found', 'In plain words'], [
    ['False positive rates varied by factors of 10 to beyond 100 between groups', 'Some groups were wrongly matched to strangers 10 to over 100 times more often'],
    ['In one to one matching, false positives were highest for West and East African and East Asian faces', 'The groups that suffer depend on the algorithm and its training data'],
    ['Some algorithms developed in China showed the reverse, with lower false positives for East Asian faces', 'Training data matters more than anything about the faces themselves'],
    ['False negatives varied by factors below 3', 'Missing a true match is less uneven than matching a stranger'],
    ['Some one to many algorithms showed differentials too small to detect', 'Fairer systems are possible, so test the one you buy']])}
{viz('groupfair')}
{note('There are two error types with very different costs. A <b>false match</b> (false positive) says two different people are the same. In a police search this points at an innocent person. A <b>false non-match</b> (false negative) fails to recognise you, so your phone does not unlock. Report both, for every group.', 'warn')}
{scene('a wrongful arrest in Detroit', '<p>In January 2020, police in Detroit arrested Robert Williams at his home in front of his family. A face recognition search had matched a blurry shop camera image to his old driving licence photo, and the officers treated the match as proof. He had not done it. His case, brought with the ACLU, was settled in June 2024, and Detroit police agreed to change their rules: a face recognition match alone can no longer be the reason for an arrest.</p><p>The lesson for engineers is that a system is more than its model. A threshold, a low quality probe image, and people who trust the output too much together turned a known error rate into real harm.</p>')}
{ladder(
    '<p>A face program can be very good for some people and much worse for others. If you only look at the average score, you miss it. So always check how it does for each group.</p>',
    '<p>Split the test set by group, then compute the true match rate and false match rate for each part. Gender Shades found up to 34.7% error for darker-skinned women against at most 0.8% for lighter-skinned men.</p>',
    '<p>Differentials come from training data balance, image quality (exposure, camera, resolution) and the decision threshold. NIST reported false positive ratios of 10 to beyond 100, and that the effect depends on the algorithm. Fixing a single global threshold cannot equalise rates when score distributions differ by group.</p>',
    '<p>Open questions include how to measure fairness without collecting sensitive labels, how intersectional subgroups (for example skin type crossed with gender and age) can be tested when each one has few samples, and how differentials behave in one to many search over large galleries.</p>')}
''', kw=['Gender Shades', 'NIST FRVT', 'NISTIR 8280', 'face recognition bias', 'false match', 'false non-match', 'Fitzpatrick scale', 'Robert Williams', 'demographic differentials'])

K.lesson('fairness', 'Dataset bias and fairness metrics', f'''
<p>Most bias starts in the data. A model learns the world its dataset shows it, so a gap in the data becomes a gap in the model.</p>
<h3>Where dataset bias comes from</h3>
<ul>
<li><b>Who is in the pictures.</b> Face sets scraped from the web over-represent celebrities and lighter skin, as Gender Shades showed.</li>
<li><b>Where the pictures come from.</b> Big photo datasets lean towards North America and Europe. A study in 2019 found that popular object recognisers worked worse on household items from lower income homes, where a soap or a stove looks different.</li>
<li><b>Who wrote the labels.</b> Labellers bring their own ideas about words such as "professional" or "attractive".</li>
<li><b>What the camera saw.</b> Lighting, sensor and resolution differ between groups, so image quality itself can be uneven.</li>
<li><b>Shortcuts.</b> The model can latch onto a background clue that happens to go with the label. You will see a famous example in the Grad-CAM lesson.</li>
</ul>
<h3>Fairness metrics</h3>
<p>A fairness metric compares one number across groups. Write Ŷ for the model's decision, Y for the truth and G for the group. Three metrics are used most.</p>
{fxs(
    fx('Demographic parity', 'P(Ŷ = 1 | G = a) = P(Ŷ = 1 | G = b)', 'Every group is selected at the same rate, whatever the truth. Simple, but it can force wrong decisions when base rates differ.'),
    fx('Equal opportunity', 'TPR<sub>a</sub> = TPR<sub>b</sub>', 'Among people who truly are positive, every group is caught equally often. Hardt and colleagues, 2016.', key=True),
    fx('Equalized odds', 'TPR<sub>a</sub> = TPR<sub>b</sub> and FPR<sub>a</sub> = FPR<sub>b</sub>', 'Equal hit rates and equal false alarm rates. For face search the false match rate is the one to watch.'))}
{fx('The two rates', 'TPR = ' + frac('TP', 'TP + FN') + ', &nbsp; FPR = ' + frac('FP', 'FP + TN') + ', &nbsp; gap = |FPR<sub>a</sub> − FPR<sub>b</sub>|, &nbsp; ratio = FPR<sub>b</sub> ÷ FPR<sub>a</sub>', 'NIST reports the ratio of false match rates, because the rates themselves are tiny numbers like 0.0001.')}
{code('rates')}
{steps('Worked example: is this matcher fair?', [
    'Group A: 3 true pairs, 2 matched, so TPR = 2 ÷ 3 ≈ 0.667. 5 stranger pairs, 1 wrongly matched, so FPR = 1 ÷ 5 = 0.2.',
    'Group B: 3 true pairs, 1 matched, so TPR = 1 ÷ 3 ≈ 0.333. 5 stranger pairs, 2 wrongly matched, so FPR = 2 ÷ 5 = 0.4.',
    'The equal opportunity gap is 0.667 − 0.333 = 0.333. The false match ratio is 0.4 ÷ 0.2 = 2.',
    'Both groups together give TPR = 3 ÷ 6 = 0.5 and FPR = 3 ÷ 10 = 0.3. The overall figures sit in between and hide that B is treated worse on both counts.'])}
{note('You usually cannot satisfy every fairness metric at once. When groups have different base rates, a model that is calibrated for each group cannot also have equal false positive and false negative rates, except in special cases. Chouldechova (2017) and Kleinberg and colleagues (2016) proved versions of this. So pick the metric that matches the harm, and say which one you picked.', 'tip')}
{deep('fixing a gap', '<p>There are three places to act. <b>Before training</b>: collect more data for the weak group, rebalance or reweight the samples. <b>During training</b>: add a penalty for the gap to the loss, or train with group-balanced batches. <b>After training</b>: choose a separate threshold for each group so their false match rates line up. The last one is cheap but needs the group label at decision time, which the law may not allow. Whatever you do, test on a held out set that is balanced by group and large enough. With only 50 examples in a subgroup, a rate of 0.02 means a single mistake.</p>')}
''', kw=['dataset bias', 'fairness metric', 'demographic parity', 'equal opportunity', 'equalized odds', 'true positive rate', 'false positive rate', 'base rate', 'reweighting'])

K.lesson('privacy', 'Privacy, consent and the law', f'''
<p>A face is personal data that you cannot change like a password. That is why laws treat face recognition more strictly than most computer vision.</p>
<h3>Consent and purpose</h3>
<p>Before you collect or reuse images of people, ask three questions. Did they agree, for this purpose? Can they withdraw? Do you keep only what you need, for only as long as you need it? A photo posted publicly is not a free licence to build a face database from it.</p>
<h3>The EU AI Act</h3>
<p>The EU AI Act entered into force on 1 August 2024. It sorts AI systems by risk.</p>
{table(['Risk level', 'Vision examples', 'What it means'], [
    ['Unacceptable (banned)', 'Untargeted scraping of face images from the internet or CCTV to build face recognition databases. Emotion recognition at work and in schools. Biometric categorisation that infers sensitive traits such as religion or sexual orientation. Real time remote biometric identification in public spaces for law enforcement, apart from narrow exceptions.', 'Not allowed in the EU. These bans have applied since 2 February 2025.'],
    ['High risk', 'Remote biometric identification, AI in critical infrastructure, exam proctoring and hiring tools, safety parts of products such as medical devices', 'Risk management, data governance, logging, human oversight, accuracy and robustness, documentation'],
    ['Limited risk', 'Deepfakes and other generated images', 'Transparency: people must be told that content is generated'],
    ['Minimal risk', 'Photo filters, spam filters, game AI', 'No new duties']])}
{note('The dates moved in 2026. The Digital Omnibus, Regulation (EU) 2026/1744, came into force on 27 July 2026. It pushed the high-risk duties for Annex III systems (such as biometrics and hiring) to 2 December 2027, and for Annex I systems (AI inside regulated products) to 2 August 2028. It also adds new bans from 2 December 2026 on AI that makes child sexual abuse material or non-consensual intimate deepfakes. Always check the current text before you rely on a date.', 'warn')}
<p>Fines for using a banned practice reach 35 million euros or 7% of worldwide yearly turnover, whichever is higher. Separately, the EU's GDPR already counts biometric data used to identify a person as a special category that needs a strong legal basis, usually explicit consent.</p>
<h3>India: the DPDP Act</h3>
<p>India's Digital Personal Data Protection Act was enacted on 11 August 2023, and its Rules were notified on 14 November 2025 with an 18 month phase in for most duties. Images of people are digital personal data under it. Consent must be free, specific, informed and given by a clear action, and the person can withdraw it. Processing children's data needs verifiable consent from a parent. A company that fails to keep reasonable security safeguards can be fined up to 250 crore rupees.</p>
{scene('a smart doorbell', '<p>A start-up wants its doorbell camera to recognise family members. Privacy by design here means: recognise faces on the device instead of in the cloud, ask each household member to enrol, never store faces of passers-by, let a person delete their face template, and log every change. The same feature built as a cloud database of every face seen on the street would be a very different product, legally and morally.</p>')}
{deep('privacy tools for vision', '<p><b>Blur or mask</b> faces and number plates before storing video, as street-level map imagery does. <b>On-device processing</b> keeps raw pictures off the server. <b>Federated learning</b> trains on many phones and sends only weight updates. <b>Differential privacy</b> adds calibrated noise to training so no single photo can be recovered. None of these is free: each costs accuracy, compute or engineering time.</p>')}
''', kw=['privacy', 'consent', 'EU AI Act', 'high risk', 'prohibited practices', 'Digital Omnibus', 'GDPR', 'biometric data', 'DPDP Act', 'India', 'privacy by design', 'federated learning'])

K.lesson('explain', 'What did the model look at? Saliency, Grad-CAM and occlusion', f'''
<p>An explanation method draws a heat map over the picture that shows which parts drove the answer. It helps you catch a model that is right for the wrong reason.</p>
<h3>Saliency maps</h3>
<p>The simplest idea: take the gradient of the class score y<sup>c</sup> with respect to every input pixel. A large gradient means a small change there would change the score a lot. Simonyan and colleagues showed these maps in 2014. They are cheap, one backward pass, but noisy and speckled.</p>
<h3>Grad-CAM</h3>
<p>Grad-CAM (Selvaraju and colleagues, 2017) looks at the last convolution layer instead of the pixels. That layer still keeps a rough layout of the picture, and each of its channels has learned a part, such as an ear or a wheel. Write A<sup>k</sup> for the k-th feature map, with cells A<sup>k</sup><sub>ij</sub>.</p>
{fxs(
    fx('Weight of each map', 'α<sub>k</sub><sup>c</sup> = ' + frac('1', 'Z') + ' Σ<sub>i</sub> Σ<sub>j</sub> ' + frac('∂y<sup>c</sup>', '∂A<sup>k</sup><sub>ij</sub>'), 'The average gradient over the map. Z is the number of cells. A big positive α means this channel supports class c.', key=True),
    fx('The heat map', 'L<sup>c</sup> = ReLU(Σ<sub>k</sub> α<sub>k</sub><sup>c</sup> A<sup>k</sup>)', 'A weighted sum of the maps. ReLU keeps only the evidence for the class. Upsample it to the picture size to draw it.', key=True))}
{viz('gradcam')}
{steps('Worked example with two 3 × 3 maps', [
    'The gradients of map 1 add up to 1.6, so α<sub>1</sub> = 1.6 ÷ 9 ≈ 0.178. The gradients of map 2 add up to −0.9, so α<sub>2</sub> = −0.1.',
    'At the centre cell, A<sup>1</sup> = 3 and A<sup>2</sup> = 0, so the sum is 0.178 × 3 + (−0.1) × 0 ≈ 0.533.',
    'At the top left, A<sup>1</sup> = 0 and A<sup>2</sup> = 2, so the sum is −0.2. ReLU makes it 0.',
    'The hottest cell is the centre. The program below does the same sums with NumPy.'])}
{code('gradcam')}
<h3>Occlusion</h3>
<p>Occlusion asks the model directly. Zeiler and Fergus (2014) slid a grey square over the picture and recorded the class score at each position. Where the score drops most, the model needed that part. It needs no gradients, so it works on any model, even one behind an API. The cost is one model run for every position.</p>
{fx('Occlusion importance', 'importance(patch) = score(x) − score(x with the patch greyed out)', 'With an H × W picture, patch size p and stride s, there are ((H − p) ÷ s + 1) × ((W − p) ÷ s + 1) positions.')}
{viz('occlude')}
{scene('the horse that was really a watermark', '<p>Lapuschkin and colleagues (2019) studied a classifier that scored well on horses in the PASCAL VOC dataset. Its heat maps lit up a small copyright tag in the corner, not the horse. Many horse photos in the dataset came from one source that stamped this tag. The model had learned the tag. They called such models Clever Hans predictors, after a horse that seemed to do sums but was reading its trainer. Similar shortcuts have been found in medical images, where a model can pick up clues about which hospital or scanner made the X-ray instead of the disease.</p>')}
{note('A heat map is a hint, not a proof. Adebayo and colleagues (2018) showed that some saliency methods give almost the same map even when the network weights are scrambled, so those maps showed the picture edges more than the model. Grad-CAM passed their main sanity checks better than many methods. Always run such a check before trusting a new method.', 'warn')}
{local('Grad-CAM in PyTorch with hooks', """
import torch, torchvision
from torchvision.models import resnet50, ResNet50_Weights
from PIL import Image

weights = ResNet50_Weights.DEFAULT
model = resnet50(weights=weights).eval()
img = weights.transforms()(Image.open("dog.jpg").convert("RGB")).unsqueeze(0)

store = {}
layer = model.layer4                          # the last conv block, 7 x 7 maps for a 224 x 224 input
layer.register_forward_hook(lambda m, i, o: store.update(A=o))
layer.register_full_backward_hook(lambda m, gi, go: store.update(G=go[0]))

scores = model(img)
c = scores.argmax(1).item()
scores[0, c].backward()                       # gradient of the class score

alpha = store["G"].mean(dim=(2, 3), keepdim=True)          # average gradient per map
cam = torch.relu((alpha * store["A"]).sum(1)).squeeze()     # weighted sum, then ReLU
cam = cam / cam.max()
print(weights.meta["categories"][c], cam.shape)
""", why='The same two formulas, on a real ResNet-50. Libraries such as pytorch-grad-cam wrap this for many models.')}
''', kw=['saliency map', 'Grad-CAM', 'class activation map', 'feature map', 'occlusion', 'explainability', 'heat map', 'Clever Hans', 'shortcut learning', 'sanity checks'])

K.lesson('adversarial', 'Adversarial examples and robustness', f'''
<p>A tiny change to a picture, too small for a person to notice, can make a network give a confident wrong answer. Such a picture is called an adversarial example.</p>
<h3>The fast gradient sign method</h3>
<p>Goodfellow, Shlens and Szegedy (2015) gave the simplest attack. Compute the gradient of the loss with respect to the input pixels, keep only its sign, and step every pixel by ε in that direction.</p>
{fx('FGSM', 'x′ = clip(x + ε · sign(∇<sub>x</sub> J(θ, x, y)))', 'J is the training loss, y the true label, ε the largest change any pixel may make. clip keeps pixels in their valid range.', key=True)}
<p>Why does such a small ε work? Look at a linear score w · x. Changing every pixel by ε against the sign of its weight changes the score by ε × Σ|w<sub>i</sub>|. A photo has about 150,000 numbers (224 × 224 × 3), so even ε = 0.004 can add up to a big push. Goodfellow and colleagues argued that networks behave linearly enough for this to happen.</p>
{viz('fgsm')}
{code('fgsm')}
{steps('Worked example: how far does the score move?', [
    'A linear model has Σ|w<sub>i</sub>| = 12 and a clean score of 0.1, so it says cat.',
    'An attack with ε = 0.01 moves the score by 0.01 × 12 = 0.12.',
    'The new score is 0.1 − 0.12 = −0.02. Below 0, so it now says not cat.',
    'The smallest ε that flips it is 0.1 ÷ 12 ≈ 0.0083.'])}
<h3>Attacks in the physical world</h3>
<p>Eykholt and colleagues (2018) put a few black and white stickers on a real stop sign. A road sign classifier then read it as a speed limit sign from many distances and angles. Printed patches can also hide a person from a detector. Attacks do not need to be digital.</p>
<h3>Robustness beyond attacks</h3>
<p>Everyday changes hurt too: fog, blur, JPEG artefacts, a new camera, night. ImageNet-C (Hendrycks and Dietterich, 2019) applies 15 kinds of corruption at 5 strengths so you can measure this. The project lab in chapter 10.1 measures what blur does to a detector in the same spirit.</p>
{table(['Defence', 'Idea', 'Catch'], [
    ['Adversarial training', 'Train on attacked images, often made with PGD, a repeated FGSM (Madry and colleagues, 2018)', 'Several times the training cost, and clean accuracy often drops'],
    ['Data augmentation', 'Train with blur, noise, colour shifts and crops', 'Helps with natural corruptions more than with attacks'],
    ['Input checks', 'Flag inputs that look unusual', 'Attackers can adapt to a known check'],
    ['Human in the loop', 'Send low confidence or high stakes cases to a person', 'Costs people time, and people may trust the model too much']])}
{note('ε is usually written on the 0 to 255 scale. ε = 8 ÷ 255 ≈ 0.031 is a common budget in research papers on CIFAR-10. A defence is only worth reporting if it holds against an attacker who knows the defence.', 'exam')}
''', kw=['adversarial example', 'FGSM', 'fast gradient sign method', 'PGD', 'adversarial training', 'robustness', 'ImageNet-C', 'stop sign stickers', 'adversarial patch', 'epsilon'])

K.lesson('cards', 'Model cards and a release checklist', f'''
<p>A model card is a short document that ships with a model and says what it is for, how it was tested and where it fails. Mitchell and colleagues proposed it in 2019.</p>
<p>A model card answers the questions a careful user would ask before relying on the model. Its partner for data is the datasheet for datasets (Gebru and colleagues, first shared in 2018), which records how a dataset was collected, labelled and who is in it.</p>
{table(['Section', 'What to write'], [
    ['Model details', 'Who built it, version, architecture, licence, date'],
    ['Intended use', 'The uses it was built for, and uses that are out of scope'],
    ['Factors', 'The groups and conditions you tested: skin type, age, lighting, camera'],
    ['Metrics', 'Which numbers you report and why, such as false match rate per group at a fixed threshold'],
    ['Evaluation and training data', 'Where they came from, with a link to their datasheets'],
    ['Results', 'The numbers, broken down by each factor, not only the average'],
    ['Ethical considerations', 'Risks, sensitive data, possible misuse'],
    ['Caveats and recommendations', 'Known failure cases and what a user should do about them']])}
{steps('A release checklist for a vision model', [
    'Write down the intended use and the people it affects.',
    'Check the data: consent, licence, and who is missing. Write a datasheet.',
    'Test per group with error rates, not only an average. Set the threshold with the costs of each error type in mind.',
    'Look at Grad-CAM or occlusion maps for a sample of right and wrong answers, to catch shortcuts.',
    'Test robustness: blur, noise, lighting, a different camera, and a simple attack such as FGSM.',
    'Check the law for where it will run, for example the EU AI Act risk class or the DPDP consent rules.',
    'Make it small and fast enough for its device. Chapter 9.1 covers export, quantisation and serving.',
    'Publish a model card, and plan how you will watch it after release.'])}
{scene('a camera trap model for a national park', '<p>A conservation team ships an animal detector. Their model card says: built to count deer and wild boar in camera trap images from one region, not for identifying people. Tested on day and infrared night images. Recall at night is lower, so night images get a human check. People who appear in images are blurred before storage. This one page tells the park rangers what they can trust, and tells the next team what to improve.</p>')}
{ladder(
    '<p>A model card is like the label on a medicine box. It tells you what the model is for, how well it works, and when not to use it.</p>',
    '<p>Sections: details, intended use, factors, metrics, data, results by factor, ethics, caveats. The key habit is breaking results down by group and condition.</p>',
    '<p>Pair the card with a datasheet for the data and a monitoring plan. Report confidence intervals per subgroup, the threshold used, and robustness to corruptions. Record what changed between versions.</p>',
    '<p>Research questions include how to audit closed models through an API, how to keep cards honest as models are fine-tuned downstream, and how documentation duties under laws such as the EU AI Act map onto model cards.</p>')}
''', kw=['model card', 'datasheet for datasets', 'intended use', 'release checklist', 'documentation', 'monitoring', 'responsible AI'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Gender Shades found the highest error rates for', ['Lighter-skinned men', 'Darker-skinned women', 'Lighter-skinned women', 'All groups equally'], 1,
       'Look at the intersection of skin type and gender.', 'Errors reached 34.7% for darker-skinned women, against at most 0.8% for lighter-skinned men.')
K.quiz('e', 'A false match in face recognition means', ['The system misses the true person', 'The system says two different people are the same person', 'The photo is blurred', 'The model refused to answer'], 1,
       'It is a false positive.', 'A false match points at the wrong person, which is the dangerous error in a police search.')
K.quiz('e', 'Why report error rates per group instead of one average?', ['It is faster', 'An average can hide a group that fails much more often, especially a small group', 'Averages are always wrong', 'The law forbids averages'], 1,
       'Think of a group that is only 5% of the test set.', 'A small group barely moves the average, so its high error rate disappears from view.')
K.quiz('e', 'A model card is', ['A GPU', 'A short document with a model that says what it is for, how it was tested and where it fails', 'A training trick', 'A type of dataset'], 1,
       'Mitchell and colleagues, 2019.', 'It records intended use, factors, metrics, results by group and caveats.')
K.quiz('m', 'Equal opportunity asks for equal', ['Selection rates', 'True positive rates across groups', 'Accuracy across groups', 'Training set sizes'], 1,
       'Among people who truly are positive.', 'Equal opportunity is TPR<sub>a</sub> = TPR<sub>b</sub>. Equalized odds adds equal false positive rates.')
K.quiz('m', 'In Grad-CAM, the weight α<sub>k</sub> of a feature map is', ['Its largest value', 'The average of the class score gradient over that map', 'Always 1', 'Its number of channels'], 1,
       'Global average pooling of the gradients.', 'α<sub>k</sub><sup>c</sup> = (1 ÷ Z) Σ Σ ∂y<sup>c</sup> ÷ ∂A<sup>k</sup><sub>ij</sub>.')
K.quiz('m', 'Why does Grad-CAM end with a ReLU?', ['To speed it up', 'To keep only the regions that support the class, not those that push its score down', 'To make the map bigger', 'Because CNNs need ReLU'], 1,
       'Negative values mean evidence against.', 'The authors wanted the map to show positive evidence for the chosen class.')
K.quiz('m', 'An advantage of occlusion over Grad-CAM is', ['It is faster', 'It needs no gradients, so it works on any model, even one behind an API', 'It gives sharper maps for free', 'It needs no model runs'], 1,
       'What does it need from the model?', 'Occlusion only calls the model. The cost is one run per patch position.')
K.quiz('m', 'FGSM changes every pixel by', ['A random amount', 'ε times the sign of the loss gradient for that pixel', 'The full gradient', 'Nothing, it changes the label'], 1,
       'Look at the formula x + ε sign(∇).', 'Using only the sign makes every pixel move by exactly ε, the largest change allowed.')
K.quiz('m', 'Under the EU AI Act, untargeted scraping of face images from the internet to build a face recognition database is', ['Minimal risk', 'Limited risk', 'High risk', 'Prohibited'], 3,
       'It is one of the Article 5 practices.', 'It is banned, and the bans have applied since 2 February 2025.')
K.quiz('h', 'A classifier for horses lit up a copyright tag in Grad-CAM. What went wrong?', ['The GPU overheated', 'Shortcut learning: many horse photos carried that tag, so the model learned the tag', 'The ReLU was missing', 'The image was too large'], 1,
       'Clever Hans.', 'The heat map exposed a dataset bias that accuracy alone did not show.')
K.quiz('h', 'Why can a tiny ε fool a network on a 224 × 224 colour image?', ['Networks ignore pixels', 'For a roughly linear score the change is ε × Σ|w|, and with about 150,000 inputs that sum is large', 'Because ε is squared', 'Because the image is compressed'], 1,
       'Many small pushes add up.', 'This is the linearity argument of Goodfellow and colleagues (2015).')
K.quiz('h', 'NIST FRVT Part 3 found that some algorithms developed in China', ['Failed on all faces', 'Had lower false positive rates for East Asian faces, the reverse of many others', 'Were not tested', 'Had no false negatives'], 1,
       'Training data matters.', 'The groups that suffer depend on the algorithm and its training data, not on anything fixed about faces.')
K.quiz('h', 'Why can one global threshold not remove a false match gap between two groups?', ['Thresholds are always 0.5', 'If the score distributions of the groups differ, any single threshold gives them different error rates', 'Thresholds only affect speed', 'It always can'], 1,
       'Try it in the animation.', 'Raising the threshold lowers both rates but keeps them apart. Per-group thresholds or better data are needed.')
K.quiz('x', 'Adebayo and colleagues (2018) showed that some saliency maps', ['Are always perfect', 'Barely change when the network weights are randomised, so they explain the image more than the model', 'Need no image', 'Are illegal'], 1,
       'Sanity checks.', 'A method that ignores the weights cannot be explaining what the model learned.')
K.quiz('x', 'When groups have different base rates, a calibrated classifier generally', ['Satisfies every fairness metric', 'Cannot also have equal false positive and false negative rates across groups', 'Has zero error', 'Needs no threshold'], 1,
       'Chouldechova and Kleinberg.', 'This impossibility result is why you must choose which fairness metric fits the harm.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A matcher finds 90 of 100 true pairs in group A. What is the true match rate?', '0.9', 'TPR = TP ÷ (TP + FN).',
       ['TP is the number of true pairs that were matched: 90.', 'FN is the number of true pairs that were missed: 100 − 90 = 10.', eq('TPR = 90 ÷ (90 + 10) = 0.9')], check=0.9)
K.calc('e', 'Out of 1,000 stranger pairs, 3 are wrongly matched. What is the false match rate?', '0.003', 'FPR = FP ÷ (FP + TN).',
       ['FP is the number of stranger pairs called a match: 3.', 'TN is the number of stranger pairs correctly rejected: 1,000 − 3 = 997.', eq('FPR = 3 ÷ (3 + 997) = 0.003')], check=0.003)
K.calc('e', 'Group A has a false match rate of 0.0012 and group B 0.012. What is the ratio B ÷ A?', '10', 'Divide.',
       ['NIST compares false match rates as a ratio, because the rates are tiny.', eq('0.012 ÷ 0.0012 = 10'), 'Group B is wrongly matched 10 times as often, the low end of what NIST reported.'], check=10)
K.calc('e', 'A model selects 30% of group A and 18% of group B. What is the demographic parity difference?', '0.12', 'Subtract the selection rates.',
       ['The selection rate is the share of a group the model says yes to.', 'Group A: 0.30. Group B: 0.18.', eq('0.30 − 0.18 = 0.12')], check=0.12)
K.calc('m', 'A test set has 900 people from group A with 95% accuracy and 100 from group B with 80% accuracy. What is the overall accuracy? Give three decimals.', '0.935', 'Weight by size.',
       ['Correct in A: 855. Correct in B: 80.', eq('(855 + 80) ÷ 1,000 = 0.935'), 'The average looks good, yet group B errs four times as often.'], check=0.935)
K.calc('m', 'In the worked example, group A has TPR 2 ÷ 3 and group B 1 ÷ 3. What is the equal opportunity gap? Give three decimals.', '0.333', 'Subtract.',
       ['Equal opportunity compares true positive rates.', 'Group A finds 2 of its 3 true pairs and group B finds 1 of 3.', eq('2 ÷ 3 − 1 ÷ 3 = 1 ÷ 3 ≈ 0.333')], check=1 / 3, tol=0.0006)
K.calc('m', 'A 2 × 2 gradient map is (0.2, 0.4, 0.1, 0.3). What is its Grad-CAM weight α?', '0.25', 'Average the four values.',
       ['α is the average gradient over the map.', 'Add the four gradients: 0.2 + 0.4 + 0.1 + 0.3 = 1.0.', eq('α = 1.0 ÷ 4 = 0.25')], check=0.25)
K.calc('m', 'Two maps have weights α = (0.5, −0.2). At one cell A<sup>1</sup> = 2 and A<sup>2</sup> = 3. What is the Grad-CAM value there?', '0.4', 'Weighted sum, then ReLU.',
       ['Multiply each map value by its weight: 0.5 × 2 = 1 and (−0.2) × 3 = −0.6.', eq('1 − 0.6 = 0.4'), 'Positive, so ReLU keeps 0.4.'], check=0.4)
K.calc('m', 'With weights α = (0.1, −0.5) and A<sup>1</sup> = 2, A<sup>2</sup> = 3, what is the Grad-CAM value at that cell?', '0', 'ReLU cuts negatives.',
       ['Multiply each map value by its weight: 0.1 × 2 = 0.2 and (−0.5) × 3 = −1.5.', eq('0.2 − 1.5 = −1.3'), 'The value is negative, so ReLU gives 0.'], check=0)
K.calc('h', 'An occlusion test on a 224 × 224 image uses a 16 × 16 patch with stride 16. How many patch positions are there?', '196', '(224 − 16) ÷ 16 + 1 per side.',
       ['The patch can start at 0, 16, 32 and so on, while it still fits.', eq('(224 − 16) ÷ 16 + 1 = 14 per side'), eq('14 × 14 = 196')], check=196)
K.calc('h', 'The same test with stride 8. How many patch positions?', '729', '(224 − 16) ÷ 8 + 1 per side.',
       [eq('(224 − 16) ÷ 8 + 1 = 27 per side'), eq('27 × 27 = 729'), 'Halving the stride costs nearly four times as many model runs.'], check=729)
K.calc('h', 'A linear model has Σ|w<sub>i</sub>| = 12 and a clean score of 0.1. FGSM with ε = 0.01 lowers the score by how much?', '0.12', 'ε × Σ|w|.',
       ['For a linear score, each pixel moves the score by ε × |w<sub>i</sub>|.', eq('0.01 × 12 = 0.12'), 'The new score is −0.02, so the answer flips.'], check=0.12)
K.calc('h', 'For the same model, what is the smallest ε that flips the answer? Give four decimals.', '0.0083', 'Solve ε × 12 = 0.1.',
       ['The answer flips when the score drop ε × 12 reaches the clean score 0.1.', eq('ε × 12 = 0.1'), eq('ε = 0.1 ÷ 12 ≈ 0.0083')], check=0.1 / 12, tol=0.00006)
K.calc('x', 'An attack budget of 8 on the 0 to 255 scale is what on the 0 to 1 scale? Give three decimals.', '0.031', 'Divide by 255.',
       ['On the 0 to 1 scale, 255 becomes 1.', 'So divide the budget by 255.', eq('8 ÷ 255 ≈ 0.031')], check=8 / 255, tol=0.0006)
K.calc('x', 'FGSM moves all 150,528 numbers of a 224 × 224 × 3 image by ε = 0.01. What is the L2 size of the change? Give two decimals.', '3.88', 'The L2 norm is ε × √n.',
       [eq('√150,528 ≈ 387.98'), eq('0.01 × 387.98 ≈ 3.88'), 'The largest single change is only 0.01, yet the total change is large.'], check=0.01 * 150528 ** 0.5, tol=0.006)
K.calc('x', 'A company with a worldwide yearly turnover of 1 billion euros uses a banned AI practice in the EU. What is the largest fine, in millions of euros?', '70', 'The higher of 35 million euros or 7% of turnover.',
       ['The cap is 35 million euros or 7% of worldwide yearly turnover, whichever is higher.', eq('7% of 1,000 million = 70 million'), 'This is higher than 35 million, so the cap is 70 million euros.'], check=70)

# ---------------------------------------------------------------- assignments
K.assign('grouprates', 'e', 'Error rates for each group',
         '<p>Write <code>group_rates(truth, pred, groups)</code>. All three are lists of the same length. truth and pred hold 0 or 1. Return a dictionary that maps each group to a list <code>[tpr, fpr]</code>, each rounded to 3 decimals. If a group has no positives (or no negatives), use 0.0 for that rate.</p>',
         '''
def group_rates(truth, pred, groups):
    # your code here
    pass
''', [('group_rates([1, 1, 0, 0], [1, 0, 0, 1], ["a", "a", "a", "a"])', {'a': [0.5, 0.5]}),
      ('group_rates([1, 0, 1, 0], [1, 0, 0, 1], ["a", "a", "b", "b"])', {'a': [1.0, 0.0], 'b': [0.0, 1.0]}),
      ('group_rates([0, 0, 1], [0, 1, 1], ["x", "x", "x"])', {'x': [1.0, 0.5]}),
      ('group_rates([0], [0], ["z"])', {'z': [0.0, 0.0]})],
         '''
def group_rates(truth, pred, groups):
    out = {}
    for g in sorted(set(groups)):
        idx = [i for i in range(len(truth)) if groups[i] == g]
        pos = [i for i in idx if truth[i] == 1]
        neg = [i for i in idx if truth[i] == 0]
        tpr = sum(pred[i] for i in pos) / len(pos) if pos else 0.0
        fpr = sum(pred[i] for i in neg) / len(neg) if neg else 0.0
        out[g] = [round(tpr, 3), round(fpr, 3)]
    return out
''', 'Split the indices by group, then by truth, and count the predicted ones.',
         '<p>This is the table every fairness report starts from. The second test shows two groups with opposite failures that would look identical in overall accuracy (50% each).</p>')
K.assign('gradcam', 'm', 'Grad-CAM from lists',
         '<p>Write <code>grad_cam(maps, grads)</code>. Both are lists of K feature maps, each a list of rows. Compute α<sub>k</sub> as the mean of grads[k], then the weighted sum of the maps, then ReLU. Return the heat map as a list of rows, each value rounded to 3 decimals.</p>',
         '''
def grad_cam(maps, grads):
    # your code here
    pass
''', [('grad_cam([[[1, 0], [0, 1]]], [[[1, 1], [1, 1]]])', [[1.0, 0.0], [0.0, 1.0]]),
      ('grad_cam([[[2, 2]], [[1, 3]]], [[[0.5, 0.5]], [[-1, -1]]])', [[0.0, 0.0]]),
      ('grad_cam([[[1, 2]], [[3, 0]]], [[[0.2, 0.4]], [[0.1, -0.1]]])', [[0.3, 0.6]]),
      ('grad_cam([[[4]]], [[[0.25]]])', [[1.0]])],
         '''
def grad_cam(maps, grads):
    alphas = []
    for g in grads:
        cells = [v for row in g for v in row]
        alphas.append(sum(cells) / len(cells))
    h, w = len(maps[0]), len(maps[0][0])
    out = []
    for i in range(h):
        row = []
        for j in range(w):
            s = sum(a * m[i][j] for a, m in zip(alphas, maps))
            row.append(round(max(0.0, s), 3))
        out.append(row)
    return out
''', 'First one α per map, then one weighted sum per cell.',
         '<p>In the second test the second map has a negative weight that outweighs the first, so every cell is cut to 0 by ReLU. In the third, α = (0.3, 0.0), so the map is 0.3 times map 1.</p>')
K.assign('fgsm', 'm', 'Attack a linear model',
         '<p>Write <code>fgsm(x, w, b, eps)</code> for a linear score s = w · x + b where a score above 0 means class 1. Return the attacked picture that lowers the score: each pixel moves by eps against the sign of its weight (a weight of 0 leaves the pixel alone), then is clipped to the range 0 to 1. Round every value to 3 decimals and return a list.</p>',
         '''
def fgsm(x, w, b, eps):
    # your code here
    pass
''', [('fgsm([0.5, 0.5], [1, -1], 0.0, 0.1)', [0.4, 0.6]),
      ('fgsm([0.05, 0.98], [2, -3], 0.2, 0.1)', [0.0, 1.0]),
      ('fgsm([0.3, 0.7, 0.5], [0, 0.5, -0.5], 1.0, 0.2)', [0.3, 0.5, 0.7])],
         '''
def fgsm(x, w, b, eps):
    out = []
    for xi, wi in zip(x, w):
        sign = 1 if wi > 0 else (-1 if wi < 0 else 0)
        v = min(1.0, max(0.0, xi - eps * sign))
        out.append(round(v, 3))
    return out
''', 'The gradient of the score with respect to each pixel is its weight. Step against its sign.',
         '<p>b does not change the direction of the attack, only how big an eps you need. The second test shows clipping at the edges of the valid range.</p>')
K.assign('occpos', 'e', 'Count occlusion runs',
         '<p>Write <code>occlusion_runs(h, w, p, s)</code>. It returns how many times the model is called in an occlusion test on an h × w picture with a p × p patch and stride s: one run for the clean picture plus one per patch position. Count only positions where the patch fits completely.</p>',
         '''
def occlusion_runs(h, w, p, s):
    # your code here
    pass
''', [('occlusion_runs(224, 224, 16, 16)', 197), ('occlusion_runs(224, 224, 16, 8)', 730),
      ('occlusion_runs(12, 12, 4, 4)', 10), ('occlusion_runs(10, 20, 5, 5)', 9)],
         '''
def occlusion_runs(h, w, p, s):
    rows = (h - p) // s + 1
    cols = (w - p) // s + 1
    return rows * cols + 1
''', 'Positions per side are (size − p) // s + 1.',
         '<p>This is why occlusion is slow on big pictures and why Grad-CAM, one forward and one backward pass, is popular.</p>')

# ---------------------------------------------------------------- must know
K.must('Face recognition bias', 'Gender Shades (2018): up to 34.7% error for darker-skinned women, at most 0.8% for lighter-skinned men. NIST FRVT Part 3 (2019): 189 algorithms, false positive differentials from 10 to beyond 100 times, depending on the algorithm. Robert Williams was wrongly arrested in Detroit in 2020.')
K.must('Fairness metrics', 'TPR = TP ÷ (TP + FN), FPR = FP ÷ (FP + TN), per group. Demographic parity: equal selection rates. Equal opportunity: equal TPR. Equalized odds: equal TPR and FPR. You usually cannot meet them all when base rates differ.')
K.must('Privacy and law', 'EU AI Act in force 1 August 2024, bans since 2 February 2025 (untargeted face scraping, emotion recognition at work and school). Omnibus 2026: Annex III high-risk duties from 2 December 2027. Fines up to 35 million euros or 7%. India DPDP Act 2023, Rules November 2025, consent and up to 250 crore rupees.')
K.must('Grad-CAM', 'α<sub>k</sub><sup>c</sup> = mean of ∂y<sup>c</sup> ÷ ∂A<sup>k</sup> over the map, L<sup>c</sup> = ReLU(Σ α<sub>k</sub> A<sup>k</sup>), then upsample. Class specific and as coarse as the last conv layer. Occlusion: score drop per greyed patch, no gradients, one run per position.')
K.must('Adversarial examples', 'FGSM: x′ = x + ε sign(∇<sub>x</sub> J). For a linear score the change is ε Σ|w|. Physical stickers fool sign readers. Defend with adversarial training (PGD) and test natural corruptions with ImageNet-C.')
K.must('Model cards', 'Details, intended use, factors, metrics, data, results per factor, ethics, caveats (Mitchell and colleagues, 2019). Pair with a datasheet for the dataset and a monitoring plan.')

T = K.topic(
    slug='ethics-explainability', topic='ethics', step=(9, 'Ship it responsibly', 'cv-production', 'Take a model out of the notebook: make it small and fast for phones and servers, check that it is fair, and explain what it looked at.', 'Pro'),
    title='Fairness, privacy and explainability', short='Fairness and explainability', badge='9.2', minutes=55, added='2026-12-24',
    lead='Before a vision model meets real people, check who it fails, whose data it uses and what it actually looked at. Learn the evidence on face recognition bias, the fairness metrics, the laws in the EU and India, Grad-CAM and occlusion maps, adversarial attacks and model cards.',
    desc='Gender Shades and NIST FRVT, dataset bias, demographic parity, equal opportunity and equalized odds, consent, the EU AI Act and the India DPDP Act, saliency maps, Grad-CAM with its maths, occlusion tests, FGSM and robustness, model cards and a release checklist.',
    summary='Face recognition bias, fairness metrics, privacy law, Grad-CAM, occlusion, adversarial examples and model cards.',
    keywords=['fairness', 'bias', 'Gender Shades', 'NIST FRVT', 'equalized odds', 'privacy', 'EU AI Act', 'DPDP Act', 'Grad-CAM', 'saliency', 'occlusion', 'adversarial example', 'FGSM', 'robustness', 'model card', 'explainability'],
    recap='<p>Report error rates for every group, because an average hides the group that fails most. Know the law where the model runs and get real consent for faces. Use Grad-CAM or occlusion to see what the model looked at and catch shortcuts. Test against blur, noise and simple attacks, then write it all down in a model card.</p>')
