# Small models 2.1: knowledge distillation. Checked against Bucila, Caruana and Niculescu-Mizil, "Model Compression"
# (KDD 2006), Hinton, Vinyals and Dean, "Distilling the Knowledge in a Neural Network" (2015: soft targets, temperature,
# the T squared factor), Romero et al., FitNets (2015, hint layers), Kim and Rush, "Sequence-Level Knowledge
# Distillation" (2016), Sanh et al., DistilBERT (2019: 40 percent smaller, 60 percent faster, 97 percent of BERT's
# language understanding on GLUE), Jiao et al., TinyBERT (2019), Gemma 2 report (2024, the 2B and 9B models trained with
# distillation), Meta's Llama 3.2 post (logits of 8B and 70B as token level targets), and the DeepSeek-R1 report
# (January 2025, distilled into Qwen and Llama models of 1.5B to 70B).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-distill')
K = Kit()

K.code('soft', r'''
# Soft targets: the teacher's probabilities at different temperatures
import numpy as np

def softmax(z, T=1.0):
    e = np.exp((z - z.max()) / T)
    return e / e.sum()

classes = ["cat", "dog", "fox", "car"]
teacher_logits = np.array([6.0, 4.0, 3.0, -2.0])     # a cat photo: very sure, but a dog is the next best guess
for T in (1, 2, 4, 8):
    p = softmax(teacher_logits, T)
    print(f"T={T}:", "  ".join(f"{c} {v:.3f}" for c, v in zip(classes, p)))
print("Higher T shows the dark knowledge: a cat looks more like a dog or a fox than like a car.")
''')

K.code('loss', r'''
# The distillation loss for one example: a mix of the soft target loss and the normal hard label loss
import numpy as np

def softmax(z, T=1.0):
    e = np.exp((z - z.max()) / T)
    return e / e.sum()

def kd_loss(student, teacher, label, T=4.0, alpha=0.7):
    p_t = softmax(teacher, T)
    p_s = softmax(student, T)
    kl = float((p_t * np.log(p_t / p_s)).sum())          # how far the student is from the teacher
    hard = float(-np.log(softmax(student)[label]))       # normal cross entropy with the true label
    return alpha * T * T * kl + (1 - alpha) * hard, kl, hard

teacher = np.array([6.0, 4.0, 3.0, -2.0])
for name, student in [("good student", np.array([5.0, 3.5, 2.5, -1.0])), ("poor student", np.array([3.0, -1.0, 0.0, 2.0]))]:
    total, kl, hard = kd_loss(student, teacher, label=0)
    print(f"{name}: KL {kl:.4f}  hard {hard:.4f}  total {total:.4f}")
''')

K.code('train', r'''
# Distil a tiny student from a bigger teacher on a toy problem, with plain NumPy
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(600, 2))
y = ((X[:, 0] ** 2 + X[:, 1] ** 2) > 1.2).astype(int)       # inside or outside a circle
Xtr, ytr, Xte, yte = X[:400], y[:400], X[400:], y[400:]

def feats(X):                                                 # the student only gets simple features
    return np.c_[X, X ** 2, np.ones(len(X))]

teacher_p = 1 / (1 + np.exp(-4 * ((Xtr ** 2).sum(1) - 1.2)))  # a strong teacher: smooth, confident probabilities

def train(targets, steps=1500, lr=0.5):
    w = np.zeros(5)
    F = feats(Xtr)
    for _ in range(steps):
        p = 1 / (1 + np.exp(-F @ w))
        w -= lr * F.T @ (p - targets) / len(F)
    return w

for name, t in [("hard labels only", ytr.astype(float)), ("teacher soft labels", teacher_p)]:
    w = train(t)
    acc = (((feats(Xte) @ w) > 0).astype(int) == yte).mean()
    print(f"student trained on {name:20s} test accuracy {acc:.3f}")
''', long=True)

K.lesson('idea', 'A teacher and a student', f'''
{talk('Imagine a top chef who has cooked for thirty years teaching a new cook. The chef does not just say right or wrong. The chef says, this tastes almost right, a little too salty, closer to the other dish. That extra information helps the new cook learn far faster than a plain yes or no. Knowledge distillation does the same with models. A big, accurate model, the teacher, shows a small model, the student, its full set of probabilities for every example, not just the correct answer. The student learns to copy the teacher’s judgement. The idea was first shown by Bucila, Caruana and Niculescu-Mizil in 2006, and in 2015 Geoffrey Hinton, Oriol Vinyals and Jeff Dean gave it its name and its classic form.')}
{wwh('Knowledge distillation trains a small student model to match the outputs of a large teacher model, not just the true labels.',
     'A small model trained alone often learns less than its size allows. Copying a teacher’s soft probabilities gives it much richer signals, so it reaches higher accuracy.',
     'Run the teacher on the training data, soften its probabilities with a temperature, and train the student on a mix of the teacher’s soft targets and the true labels.')}
{table(['Distilled model', 'Teacher', 'Result'], [
    ['DistilBERT (2019)', 'BERT base', '40 percent smaller, 60 percent faster, keeps 97 percent of the language understanding score'],
    ['TinyBERT (2019)', 'BERT base', 'About 7.5 times smaller, distils attention maps and hidden states too'],
    ['Gemma 2 2B and 9B (2024)', 'A larger Gemma model', 'Trained on the teacher’s predicted token probabilities'],
    ['Llama 3.2 1B and 3B (2024)', 'Llama 3.1 8B and 70B', 'Teacher logits used as targets after pruning'],
    ['DeepSeek-R1 distilled models (2025)', 'DeepSeek-R1', 'Reasoning traces taught to 1.5B to 70B Qwen and Llama models']])}
''', kw=['knowledge distillation', 'teacher', 'student', 'Hinton', 'DistilBERT', 'TinyBERT', 'soft targets'])

K.lesson('temperature', 'Soft targets and temperature', f'''
{talk('When a good classifier sees a cat, it might say cat 0.85, dog 0.11, fox 0.04, car almost zero. Those small numbers are precious. They say a cat looks a bit like a dog and nothing like a car. Hinton called this dark knowledge. But the small numbers are so small they barely affect training. So we divide the logits, the raw scores before softmax, by a temperature T bigger than 1. That flattens the probabilities and makes the small ones visible. The student is trained to match these softened probabilities, using the same temperature.')}
{fx('Softmax with temperature', 'p<sub>i</sub> = ' + frac('exp(z<sub>i</sub> / T)', '&Sigma;<sub>j</sub> exp(z<sub>j</sub> / T)'), 'T = 1 is normal softmax. Bigger T makes it softer.', key=True)}
{viz('eadistill')}
{run('soft')}
''', kw=['temperature', 'softmax', 'logits', 'dark knowledge', 'soft labels'])

K.lesson('loss', 'The distillation loss', f'''
{talk('The student’s loss has two parts. The first is the gap between the teacher’s soft probabilities and the student’s soft probabilities, measured with the Kullback Leibler divergence, often called KL. The second is the usual cross entropy with the true label. A weight alpha mixes them. Hinton’s paper noted one detail: softening by T makes the gradients of the soft part T squared times smaller, so that part is multiplied by T squared to keep the balance. Typical values are T between 2 and 5 and alpha between 0.5 and 0.9.')}
{fx('Distillation loss', 'L = &alpha; &middot; T<sup>2</sup> &middot; KL( p<sub>teacher</sub><sup>T</sup> &#8214; p<sub>student</sub><sup>T</sup> ) + (1 - &alpha;) &middot; CE( y, p<sub>student</sub> )', 'KL measures how far the student is from the teacher.', key=True)}
{fx('KL divergence', 'KL(p &#8214; q) = &Sigma;<sub>i</sub> p<sub>i</sub> log ' + frac('p<sub>i</sub>', 'q<sub>i</sub>'), 'Zero when the two match.')}
{run('loss')}
{run('train')}
''', kw=['distillation loss', 'KL divergence', 'cross entropy', 'alpha', 'T squared'])

K.lesson('kinds', 'Kinds of distillation', f'''
{talk('Matching the final probabilities is called response based distillation. There are other kinds. In feature based distillation, the student also copies the teacher’s hidden layers, as FitNets did in 2015 with so called hint layers, and TinyBERT did with attention maps. For language models, sequence level distillation, from Kim and Rush in 2016, simply trains the student on full answers written by the teacher. That is how many small open models learn today: a big model writes millions of high quality examples, and the small one learns from them. You can also distil with no labelled data at all, using the teacher to label raw text or images.')}
{table(['Kind', 'What the student copies', 'Example'], [
    ['Response based', 'The final soft probabilities', 'Hinton 2015, DistilBERT'],
    ['Feature based', 'Hidden layer activations or attention maps', 'FitNets 2015, TinyBERT 2019'],
    ['Token level for LLMs', 'The teacher’s probability for every next token', 'Gemma 2, Llama 3.2'],
    ['Sequence level for LLMs', 'Whole answers generated by the teacher', 'Kim and Rush 2016, DeepSeek-R1 distilled models'],
    ['Self distillation', 'An earlier or larger version of itself', 'Born again networks']])}
{gotcha('Distilling from a model whose licence forbids it. Some commercial model terms do not allow using their outputs to train competing models. Check the teacher’s licence before you start.')}
''', kw=['response based', 'feature based', 'FitNets', 'hint layer', 'sequence level distillation', 'synthetic data', 'licence'])

K.lesson('practice', 'Distillation in practice', f'''
{talk('In practice, you pick a teacher that is accurate on your task, perhaps a big model you fine tuned. You pick a student that fits your device budget. You run the teacher once over a large set of inputs, often more than your labelled data, and save its logits. Then you train the student on the saved logits. The student usually lands between where it would be on its own and the teacher’s level. Combining distillation with quantisation aware training, which you will meet later, gives some of the best small models on phones.')}
{steps('A distillation recipe for a phone classifier', [
    'Fine tune a strong teacher, such as a large vision transformer, on your labelled data.',
    'Choose a student that fits the budget, such as MobileNet V3.',
    'Run the teacher over all training images plus extra unlabelled ones and store its logits.',
    'Train the student with L = &alpha; T&sup2; KL + (1 - &alpha;) CE, for example T = 4 and &alpha; = 0.7.',
    'Compare with a student trained on labels only, on the same test set.',
    'Quantise the student and check the accuracy again.'])}
{see('deep-learning', 'dl-training', 'Training deep networks', 'The Deep Learning subject covers optimisers and regularisation that you use when training the student.')}
''', kw=['recipe', 'teacher logits', 'unlabelled data', 'student training', 'evaluation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands that a big model can teach a small one. A student computes temperature softmax and the KL loss. A professional distils a production model for a device and measures the gain. An expert designs distillation for LLMs at scale, including on policy distillation where the student writes and the teacher grades.')}
{ladder(
    '<p>A big clever model teaches a small model by showing how sure it is about every answer.</p>',
    '<p>Temperature softmax, KL divergence, the &alpha; T&sup2; mix.</p>',
    '<p>Choosing teachers and students, logit caching, feature distillation, combining with quantisation.</p>',
    '<p>Token and sequence level LLM distillation, on policy distillation, capacity gaps between teacher and student.</p>')}
{grow('Know teacher and student.', 'Write the distillation loss.', 'Distil LLMs at scale.')}
{deep('the capacity gap', '<p>A huge teacher is not always the best teacher. When the student is much smaller, it may not be able to follow a very large teacher, and a medium sized teacher assistant can work better. This was shown by Mirzadeh et al. in 2020.</p>')}
''', kw=['beginner', 'expert', 'capacity gap', 'teacher assistant', 'on policy distillation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Distillation</b>: a small student learns to copy a big teacher’s probabilities (Bucila 2006, Hinton 2015).',
    '<b>Temperature</b>: p = softmax(z / T). Bigger T reveals the dark knowledge in small probabilities.',
    '<b>Loss</b>: &alpha; T&sup2; KL(teacher &#8214; student) + (1 - &alpha;) CE(label).',
    '<b>Kinds</b>: response, feature (FitNets, TinyBERT), token and sequence level for LLMs.',
    '<b>Results</b>: DistilBERT 40 percent smaller, 60 percent faster, 97 percent of the score. Llama 3.2 and Gemma 2 used it.'],
    'Small models 2.2: neural architecture search.')}
{files('Two tasks: softmax with temperature and the KL divergence.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In knowledge distillation the small model is called the', ['Teacher', 'Student', 'Judge', 'Server'], 1, 'It learns.', 'The big model is the teacher.')
K.quiz('e', 'Soft targets are', ['The true labels', 'The teacher’s probabilities for every class', 'Random numbers', 'The student’s weights'], 1, 'Probabilities.', 'Richer than a single label.')
K.quiz('e', 'A higher temperature makes the probabilities', ['Sharper', 'Softer and more even', 'Negative', 'Unchanged'], 1, 'Flatter.', 'Small values become visible.')
K.quiz('m', 'Why multiply the soft loss by T squared?', ['To make it bigger for fun', 'Softening shrinks its gradients by about T squared, so this keeps the balance with the hard loss', 'It is a typo', 'To speed up the GPU'], 1, 'Gradient scale.', 'From Hinton 2015.')
K.quiz('m', 'DistilBERT is about', ['10 times bigger than BERT', '40 percent smaller and 60 percent faster with 97 percent of the score', 'The same size', 'Only for images'], 1, 'Sanh 2019.', 'A classic result.')
K.quiz('m', 'KL divergence is zero when', ['The two distributions match', 'The student is bigger', 'T is 1', 'Labels are wrong'], 0, 'No gap.', 'It measures distance between distributions.')
K.quiz('m', 'Training a small LLM on full answers written by a big LLM is', ['Feature based distillation', 'Sequence level distillation', 'Pruning', 'Quantisation'], 1, 'Whole sequences.', 'Kim and Rush 2016.')
K.quiz('h', 'FitNets added', ['Hint layers: the student also matches a teacher hidden layer', 'Temperature', 'Quantisation', 'Pruning'], 0, 'Features.', 'Romero et al., 2015.')
K.quiz('h', 'Why can a medium teacher beat a huge teacher for a tiny student?', ['Huge teachers are wrong', 'The capacity gap: the tiny student cannot follow a far bigger teacher well', 'Licences', 'Speed'], 1, 'Teacher assistant.', 'Mirzadeh et al., 2020.')
K.quiz('h', 'What must you check before distilling from a commercial model’s outputs?', ['The colour scheme', 'Its licence and terms of use', 'Its logo', 'Nothing'], 1, 'Legal.', 'Some terms forbid training competitors.')
K.quiz('x', 'Interview: your MobileNet student reaches 71 percent alone and the ViT teacher 84 percent. How do you close the gap?', ['Give up', 'Distil with T about 4 and alpha about 0.7, add unlabelled images labelled by the teacher, try feature distillation, then quantisation aware training, and compare on the same test set', 'Make the teacher smaller', 'Use float64'], 1, 'Distil plus more data.', 'Measure each step.')

K.calc('e', 'Logits 2 and 0 at T = 1. What is the probability of the first class? (3 decimals)', '0.881', 'e&sup2; over e&sup2; + e&sup0;.', ['e<sup>2</sup> &asymp; 7.389, e<sup>0</sup> = 1.', '7.389 / 8.389.', eq('&asymp; 0.881')], check=0.8808, tol=0.001)
K.calc('e', 'Same logits at T = 2. Probability of the first class? (3 decimals)', '0.731', 'Divide logits by 2 first.', ['Logits become 1 and 0.', 'e / (e + 1) = 2.718 / 3.718.', eq('&asymp; 0.731')], check=0.7311, tol=0.001)
K.calc('m', 'Teacher p = (0.5, 0.5), student q = (0.5, 0.5). What is KL(p &#8214; q)?', '0', 'Same distributions.', ['p<sub>i</sub> / q<sub>i</sub> = 1 for both.', 'log 1 = 0.', eq('KL = 0')], check=0)
K.calc('m', 'p = (0.8, 0.2), q = (0.5, 0.5). KL(p &#8214; q) with natural log? (3 decimals)', '0.193', 'Sum p log p/q.', ['0.8 &times; ln(1.6) = 0.8 &times; 0.470 = 0.376.', '0.2 &times; ln(0.4) = 0.2 &times; -0.916 = -0.183.', eq('0.376 - 0.183 &asymp; 0.193')], check=0.1927, tol=0.001)
K.calc('h', 'KL = 0.05, T = 4, alpha = 0.7, hard loss = 0.3. Total distillation loss? (2 decimals)', '0.65', 'alpha T&sup2; KL + (1 - alpha) hard.', ['0.7 &times; 16 &times; 0.05 = 0.56.', '0.3 &times; 0.3 = 0.09.', eq('0.56 + 0.09 = 0.65')], check=0.65)
K.calc('h', 'BERT base has 110 million parameters. DistilBERT is 40 percent smaller. About how many million parameters?', '66', 'Keep 60 percent.', ['100 - 40 = 60 percent remains.', '110 &times; 0.6.', eq('= 66 million')], check=66)

K.assign('tsoftmax', 'e', 'Softmax with temperature',
         '<p>Write <code>tsoftmax(z, T)</code> for a list of logits z. Return the list of probabilities exp(z<sub>i</sub>/T) / sum, each rounded to 4 decimals. Subtract the max first for safety.</p>',
         '''
import math

def tsoftmax(z, T):
    # your code here
    pass
''', [('tsoftmax([2, 0], 1)', [0.8808, 0.1192]), ('tsoftmax([2, 0], 2)', [0.7311, 0.2689]), ('tsoftmax([1, 1, 1], 5)', [0.3333, 0.3333, 0.3333])],
         '''
import math

def tsoftmax(z, T):
    m = max(z)
    e = [math.exp((v - m) / T) for v in z]
    s = sum(e)
    return [round(v / s, 4) for v in e]
''', 'Divide by T inside the exponential.', '<p>As T grows, every class tends to the same probability.</p>')
K.assign('kl', 'm', 'KL divergence',
         '<p>Write <code>kl(p, q)</code> returning the sum of p<sub>i</sub> &times; ln(p<sub>i</sub> / q<sub>i</sub>) over all i with p<sub>i</sub> above 0, rounded to 4 decimals.</p>',
         '''
import math

def kl(p, q):
    # your code here
    pass
''', [('kl([0.5, 0.5], [0.5, 0.5])', 0.0), ('kl([0.8, 0.2], [0.5, 0.5])', 0.1927), ('kl([1.0, 0.0], [0.25, 0.75])', 1.3863)],
         '''
import math

def kl(p, q):
    return round(sum(a * math.log(a / b) for a, b in zip(p, q) if a > 0), 4)
''', 'Skip terms where p is 0.', '<p>KL is not symmetric: KL(p, q) is usually not KL(q, p).</p>')

K.must('Idea', 'A small student copies a big teacher’s probabilities (Bucila 2006, Hinton, Vinyals and Dean 2015).')
K.must('Temperature', 'p<sub>i</sub> = exp(z<sub>i</sub>/T) / &Sigma; exp(z<sub>j</sub>/T). T of 2 to 5 reveals dark knowledge.')
K.must('Loss', 'L = &alpha; T&sup2; KL(p<sub>t</sub> &#8214; p<sub>s</sub>) + (1 - &alpha;) CE(y, p<sub>s</sub>). KL(p &#8214; q) = &Sigma; p log(p/q).')
K.must('Kinds', 'Response, feature (FitNets, TinyBERT), token level (Gemma 2, Llama 3.2), sequence level (Kim and Rush, DeepSeek-R1 distills).')
K.must('Results', 'DistilBERT: 40 percent smaller, 60 percent faster, 97 percent of BERT. Check teacher licences.')

T = K.topic(
    slug='ea-distill', topic='ea-distill', step=(2, 'Learning to be small', 'ea-s2', 'Teach small models from big ones, and let computers search for good small designs.', 'Small models'),
    title='Knowledge distillation: a big teacher trains a small student', short='Distillation', badge='2.1', minutes=50,
    lead='How a large teacher model passes its judgement to a small student, soft targets and temperature, the distillation loss with KL divergence and the T squared factor, the kinds of distillation for vision and language models, and a practical recipe.',
    desc='knowledge distillation, teacher, student, soft targets, temperature, dark knowledge, KL divergence, distillation loss, DistilBERT, TinyBERT, FitNets, sequence level distillation, Llama 3.2, Gemma 2',
    summary='Teacher and student models, temperature, the KL loss and LLM distillation.',
    keywords=['knowledge distillation', 'temperature', 'KL divergence', 'DistilBERT'],
    recap='<p>A teacher’s soft probabilities carry far more than a label. Soften them with a temperature, train the student to match them plus the labels, and a small model learns much more than it would alone.</p>',
    added='2026-12-07')
