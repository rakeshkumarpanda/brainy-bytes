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
<h3>The cook and the apprentice</h3>
<p>An apprentice cook has made a soup. The examiner tastes it and says, &ldquo;Wrong.&rdquo; That is all. The apprentice goes home and knows as much as before.</p>
<p>A good master says, &ldquo;This is almost a goulash. The pepper is right. It lacks caraway, and it is a little too thin, so it is more like a stew at the moment. It has nothing at all in common with a fish soup.&rdquo; The same soup, the same judgement, and the apprentice has learned ten times as much.</p>
<p>A normal training is like the examiner. For every picture there is one correct word: &ldquo;cat&rdquo;. Knowledge distillation is like the master. A large, clever model, the teacher, looks at the same picture and says, &ldquo;85 per cent cat, 11 per cent dog, 4 per cent fox, car practically impossible.&rdquo; A small model, the student, learns from this full answer.</p>
{wwh('Knowledge distillation trains a small student model to match the outputs of a large teacher model, not just the true labels.',
     'A small model trained alone often learns less than its size allows. Copying a teacher’s soft probabilities gives it much richer signals, so it reaches higher accuracy.',
     'Run the teacher on the training data, soften its probabilities with a temperature, and train the student on a mix of the teacher’s soft targets and the true labels.')}
<h3>An idea with a history</h3>
<p>In 2006 three researchers showed for the first time that one can put the knowledge of a large group of models into a small one. In 2015 Geoffrey Hinton, Oriol Vinyals and Jeff Dean made it popular and gave it the name. Distilling means driving off the unnecessary with heat and catching what is essential, as with perfume or brandy.</p>
{table(['Distilled model', 'Teacher', 'Result'], [
    ['DistilBERT (2019)', 'BERT base', '40 percent smaller, 60 percent faster, keeps 97 percent of the language understanding score'],
    ['TinyBERT (2019)', 'BERT base', 'About 7.5 times smaller, distils attention maps and hidden states too'],
    ['Gemma 2 2B and 9B (2024)', 'A larger Gemma model', 'Trained on the teacher’s predicted token probabilities'],
    ['Llama 3.2 1B and 3B (2024)', 'Llama 3.1 8B and 70B', 'Teacher logits used as targets after pruning'],
    ['DeepSeek-R1 distilled models (2025)', 'DeepSeek-R1', 'Reasoning traces taught to 1.5B to 70B Qwen and Llama models']])}
<p>Take the first line and calculate. BERT, a model that understands language, had 110 million parameters. The distilled version has 66. It is 60 per cent faster and keeps 97 per cent of the ability. If you train a model of the same small size without a teacher, it ends up clearly lower. So the size was not the only problem. It was also the way of teaching.</p>
<p>The last three lines show that this has long since become the normal case. Almost every small language model that you can download today had a larger one as a teacher.</p>
''', kw=['knowledge distillation', 'teacher', 'student', 'Hinton', 'DistilBERT', 'TinyBERT', 'soft targets'])

K.lesson('temperature', 'Soft targets and temperature', f'''
<h3>What is hidden in the small numbers</h3>
<p>Look at the answer of the teacher once more: cat 0.844, dog 0.114, fox 0.042, car 0.000. The large number is what everybody sees. The treasure is in the small ones. They say: this cat has something of a dog about it, and a little of a fox, and nothing of a car. Nobody ever told the student that. In the list of right answers there was only &ldquo;cat&rdquo;. Hinton called it dark knowledge.</p>
<p>But there is a difficulty. When learning, a mistake at 0.042 hardly counts compared with one at 0.844. The whisper is drowned by the loud voice.</p>
<h3>Turning up the temperature</h3>
<p>A model does not produce percentages at first but raw scores, the logits. Here 6 for the cat, 4 for the dog, 3 for the fox, −2 for the car. The softmax function turns them into percentages. In doing so it exaggerates the distances, since it uses the exponential function.</p>
<p>The trick is to divide all the scores by the same number first. This number is called temperature, T.</p>
{fx('Softmax with temperature', 'p<sub>i</sub> = ' + frac('exp(z<sub>i</sub> / T)', '&Sigma;<sub>j</sub> exp(z<sub>j</sub> / T)'), 'T = 1 is normal softmax. Bigger T makes it softer.', key=True)}
<p>Let us do it by hand for T = 1. e⁶ = 403.4, e⁴ = 54.6, e³ = 20.1, e⁻² = 0.14. The sum is 478.2. 403.4 ÷ 478.2 = 0.844. Correct.</p>
<p>Now with T = 4. The scores become 1.5, 1, 0.75 and −0.5. e¹·⁵ = 4.48, e¹ = 2.72, e⁰·⁷⁵ = 2.12, e⁻⁰·⁵ = 0.61. The sum is 9.92. 4.48 ÷ 9.92 = 0.452. The dog now has 0.274, the fox 0.213, the car 0.061. The order is the same. But now one can hear all the voices.</p>
{viz('eadistill')}
<p>The animation takes the first steps with the teacher, first sharp, then soft. Then the student comes with its own scores. It is softened too, with the same T, for otherwise one would be comparing apples with pears. At T = 4 it says 0.409 for the cat, and the teacher 0.452. It is already close. You can type in your own scores. Give the student the same ones as the teacher, and the difference becomes 0. Then exchange dog and car for the student and watch how strongly it is punished, although &ldquo;cat&rdquo; is still right.</p>
{run('soft')}
<p>In the output you see four temperatures one below the other. At 8 everything is nearly equal: 0.353 to 0.130. If you go on turning, in the end all four have 0.25, and then the teacher says nothing more. Too cold, and one hears only the loudest voice. Too hot, and there is only noise. Between 2 and 5 is usually good.</p>
''', kw=['temperature', 'softmax', 'logits', 'dark knowledge', 'soft labels'])

K.lesson('loss', 'The distillation loss', f'''
<h3>Two teachers and one mark</h3>
<p>The student gets two assessments. The first asks: how similar is your answer to that of the teacher? The second asks: did you get the right word? Why the second at all? Because the teacher is sometimes wrong. Then the true label pulls the student back in the right direction.</p>
{fx('Distillation loss', 'L = &alpha; &middot; T<sup>2</sup> &middot; KL( p<sub>teacher</sub><sup>T</sup> &#8214; p<sub>student</sub><sup>T</sup> ) + (1 - &alpha;) &middot; CE( y, p<sub>student</sub> )', 'KL measures how far the student is from the teacher.', key=True)}
<p>Take the formula apart. Alpha is the mixing. With 0.7, 70 per cent of the mark comes from the teacher and 30 from the true label. KL is the distance between the two soft answers. CE is the ordinary mistake compared with the true label. And T² is a correction that we will look at in a moment.</p>
{fx('KL divergence', 'KL(p &#8214; q) = &Sigma;<sub>i</sub> p<sub>i</sub> log ' + frac('p<sub>i</sub>', 'q<sub>i</sub>'), 'Zero when the two match.')}
<p>KL looks frightening and does something simple. For each class it asks: how much does the student deviate, and how important was this class to the teacher? Then it adds everything up. If both are the same, every fraction is 1, the logarithm of 1 is 0, and the sum is 0.</p>
{run('loss')}
<p>Let us calculate the good student. KL is 0.0080. Times T² = 16 is 0.128. Times 0.7 is 0.0896. The second part: the student said 0.765 for the cat, −ln(0.765) = 0.268. Times 0.3 is 0.0805. Together 0.170. The bad one has a KL of 0.198, 25 times as much, and ends up at 2.33. Now look at the column &ldquo;hard&rdquo;: 0.268 against 0.362. If one had looked only at the right word, both would have seemed about equally good. Only the comparison with the teacher shows that one of them has understood the thing and the other has not.</p>
<p>Why T²? If you divide the scores by 4, all the differences become smaller, and with them the push that the student gets while learning. It becomes about 16 times weaker. So one multiplies by 16, and the mixing with alpha remains what it was, no matter which temperature you choose.</p>
{run('train')}
<p>The program trains two identical small students. One sees only the right words, the other sees the soft answers of a teacher. 0.995 against 1.000. That is a tiny difference, since the example is easy. Please do not read more into it than it says. In real tasks with few examples the difference is often 1 to 5 percentage points, and sometimes nothing at all. It is a good habit always to train the student without a teacher as well. Otherwise you will not know whether the effort was worth it.</p>
''', kw=['distillation loss', 'KL divergence', 'cross entropy', 'alpha', 'T squared'])

K.lesson('kinds', 'Kinds of distillation', f'''
<h3>What can one learn from a master</h3>
<p>One can copy the finished dish from a master. One can also watch how they hold the knife. And one can have them write down recipes and practise with those.</p>
<p>The first is what you have seen so far: the student copies the final answer. This is simple, and it works even if the teacher is built quite differently.</p>
<p>The second is about intermediate steps. The student is to have similar numbers in its middle layers to those of the teacher. That is a stronger help, and it is laborious. The teacher has perhaps 768 numbers in a layer and the student only 312. So one needs a small translator between them.</p>
<p>The third is the most important one for language models today. The large model writes a million questions with good answers, with explanations of the steps in between. The small one reads them like a textbook. For this one does not even need access to the inside of the teacher. The text is enough.</p>
{table(['Kind', 'What the student copies', 'Example'], [
    ['Response based', 'The final soft probabilities', 'Hinton 2015, DistilBERT'],
    ['Feature based', 'Hidden layer activations or attention maps', 'FitNets 2015, TinyBERT 2019'],
    ['Token level for LLMs', 'The teacher’s probability for every next token', 'Gemma 2, Llama 3.2'],
    ['Sequence level for LLMs', 'Whole answers generated by the teacher', 'Kim and Rush 2016, DeepSeek-R1 distilled models'],
    ['Self distillation', 'An earlier or larger version of itself', 'Born again networks']])}
<h3>An example of the third kind</h3>
<p>A company wants a small model that turns customers&rsquo; letters into five fields: name, order number, problem, urgency, wish. It has 200 examples by hand, which is far too few. So it takes 20,000 old letters without labels and has a large model fill in the fields. In 300 of them somebody checks by hand: 96 per cent correct. The wrong ones are often recognisable, for example an order number with too few digits, and a small program throws these out.</p>
<p>With the remaining 19,000 the small model is trained. It then gets 94 per cent right, runs on the company&rsquo;s own computer and costs nothing per letter. A few hundred examples by hand, a good teacher, a careful look at them, and one saves half a year of work.</p>
{gotcha('Distilling from a model whose licence forbids it. Some commercial model terms do not allow using their outputs to train competing models. Check the teacher’s licence before you start.')}
<p>One more point about rights. The terms of use of some large models forbid training competing models with their answers. So read them before you begin. This is not a matter of technology, and it has already led to disputes between companies.</p>
''', kw=['response based', 'feature based', 'FitNets', 'hint layer', 'sequence level distillation', 'synthetic data', 'licence'])

K.lesson('practice', 'Distillation in practice', f'''
<h3>A recipe</h3>
{steps('A distillation recipe for a phone classifier', [
    'Fine tune a strong teacher, such as a large vision transformer, on your labelled data.',
    'Choose a student that fits the budget, such as MobileNet V3.',
    'Run the teacher over all training images plus extra unlabelled ones and store its logits.',
    'Train the student with L = &alpha; T&sup2; KL + (1 - &alpha;) CE, for example T = 4 and &alpha; = 0.7.',
    'Compare with a student trained on labels only, on the same test set.',
    'Quantise the student and check the accuracy again.'])}
<p>Let us go through it with numbers. The teacher is a large network with 90 per cent accuracy, and it needs 800 milliseconds on the telephone. The student is a MobileNet V3. Trained by itself it reaches 84 per cent.</p>
<p>Step three is the one with the best value for money. You have 5,000 pictures with labels. Beyond that you can find 50,000 without labels. For a normal training these would be worthless. The teacher, however, can say something about each of them. It runs through them once, that takes one night, and the scores are stored. So you need the teacher only once and not in every round of training.</p>
<p>Then the student is trained with T = 4 and alpha = 0.7. Result: 87 per cent. So of the 6 points of difference it caught up 3. This is a typical result. In exchange it needs 9 milliseconds instead of 800. After making the numbers smaller to int8 it is 86.6 per cent and 3 milliseconds.</p>
<h3>When it is not worth it</h3>
<p>If the student is large enough to learn the task by itself, the teacher brings nothing. If the teacher is hardly better than the student, it cannot teach it anything. If the student is far too small, it will not manage to follow, just as a first former learns nothing from a lecture at a university. In this case an intermediate stage helps: the large one teaches a medium one, and this one teaches the small one.</p>
<p>And be careful with inherited faults. If the teacher is worse with dark pictures, the student will be too, and nobody will see it in the average. So test the student on the same groups on which you would test the teacher.</p>
{see('deep-learning', 'dl-training', 'Training deep networks', 'The Deep Learning subject covers optimisers and regularisation that you use when training the student.')}
''', kw=['recipe', 'teacher logits', 'unlabelled data', 'student training', 'evaluation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A big clever model teaches a small model by showing how sure it is about every answer.</p>',
    '<p>Temperature softmax, KL divergence, the &alpha; T&sup2; mix.</p>',
    '<p>Choosing teachers and students, logit caching, feature distillation, combining with quantisation.</p>',
    '<p>Token and sequence level LLM distillation, on policy distillation, capacity gaps between teacher and student.</p>')}
{grow('Know teacher and student.', 'Write the distillation loss.', 'Distil LLMs at scale.')}
{deep('the capacity gap', '<p>A huge teacher is not always the best teacher. When the student is much smaller, it may not be able to follow a very large teacher, and a medium sized teacher assistant can work better. This was shown by Mirzadeh et al. in 2020.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Distilling makes a large model smaller.&rdquo; The large one remains as it is. A new, small one is trained, which learns from it. This is not like squeezing out a sponge. It is like school: the teacher does not shrink by it, and the student does not become a copy.</p>
''', kw=['beginner', 'expert', 'capacity gap', 'teacher assistant', 'on policy distillation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the scores 3, 1 and 0. Calculate the percentages for T = 1 and for T = 2 with a calculator. You should get about 0.84, 0.11, 0.04 and 0.63, 0.23, 0.14. Then say in one sentence what the second row tells you that the first one hardly shows. This sentence is the heart of the chapter.</p>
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
