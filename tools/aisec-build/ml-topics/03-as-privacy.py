# Securing ML models 1.3: privacy attacks and differential privacy. Checked against Shokri et al. "Membership Inference
# Attacks Against Machine Learning Models" (2017), Fredrikson et al. (2015, model inversion), Carlini et al. "Membership
# Inference Attacks From First Principles" (2022, judge attacks by true positive rate at low false positive rate),
# Carlini et al. (2021, training data extraction), Dwork et al. (2006, differential privacy), Abadi et al. "Deep
# Learning with Differential Privacy" (2016, DP-SGD), the US Census Bureau's use of differential privacy for the 2020
# Census, the documentation of Opacus, TensorFlow Privacy and ML Privacy Meter, the OWASP ML Top 10 (ML03 Model
# Inversion, ML04 Membership Inference), GDPR Article 17 and India's DPDP Act 2023. Defence only: the programs audit a
# toy model you own.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, sandbox

chapter('as-privacy')
K = Kit()

K.code('gap', r'''
# The first privacy check: the gap between training and test loss. A big gap means the model remembers its data.
train_loss = {"epoch 5": 0.42, "epoch 20": 0.18, "epoch 60": 0.03}
test_loss = {"epoch 5": 0.45, "epoch 20": 0.31, "epoch 60": 0.52}
for e in train_loss:
    gap = test_loss[e] - train_loss[e]
    print(f"{e}: train {train_loss[e]:.2f}  test {test_loss[e]:.2f}  gap {gap:.2f}  {'RISK: memorising' if gap > 0.2 else 'ok'}")
''')

K.code('audit', r'''
# A membership inference audit of your own model: can a simple loss threshold tell members from non members?
members = [0.02, 0.05, 0.04, 0.10, 0.03, 0.08, 0.06, 0.01, 0.12, 0.07]       # losses on training records
others = [0.35, 0.12, 0.50, 0.28, 0.09, 0.61, 0.40, 0.22, 0.31, 0.47]        # losses on records never trained on

t = 0.11                                         # guess "member" when the loss is below t
tpr = sum(l < t for l in members) / len(members)  # members correctly spotted
fpr = sum(l < t for l in others) / len(others)    # non members wrongly called members
print(f"true positive rate {tpr:.0%}, false positive rate {fpr:.0%}, advantage {tpr - fpr:.0%}")
print("Advantage near 0 means the model does not reveal who was in the training data.")
''')

K.code('dpsgd', r'''
# The two steps that make DP-SGD private: clip each example's gradient, then add Gaussian noise to the sum
import numpy as np

rng = np.random.default_rng(0)
grads = np.array([[0.2, 0.1], [5.0, -4.0], [0.3, 0.2]])     # one example (a rare record) has a huge gradient
C, sigma = 1.0, 1.1                                        # clip norm and noise multiplier

norms = np.linalg.norm(grads, axis=1, keepdims=True)
clipped = grads * np.minimum(1, C / norms)                 # no single record can push more than C
noisy_sum = clipped.sum(axis=0) + rng.normal(0, sigma * C, size=2)
print("norms before clipping:", norms.ravel().round(2))
print("norms after clipping: ", np.linalg.norm(clipped, axis=1).round(2))
print("noisy average gradient:", (noisy_sum / len(grads)).round(3))
''')

K.lesson('what', 'How models leak their training data', f'''
{talk('A trained model is a summary of its training data, and sometimes it remembers too much. Researchers have shown several kinds of privacy attack. Membership inference, shown by Shokri and colleagues in 2017, guesses whether a person’s record was in the training data, which can itself be sensitive, for example for a model trained on hospital patients with one disease. Model inversion, shown in 2015, rebuilds typical features of a class, such as a face. Training data extraction, shown on GPT-2 in 2021, gets a model to repeat rare text it saw, such as a phone number. OWASP’s machine learning list includes model inversion as ML03 and membership inference as ML04.')}
{wwh('Privacy attacks on models try to learn who or what was in the training data, or to recover the data itself.',
     'Models are trained on medical records, messages, photos and financial data, and laws require that personal data stays protected.',
     'Collect less, remove duplicates and personal data, reduce overfitting, train with differential privacy where needed, limit outputs and queries, and audit models before release.')}
{risk('A leaky model can reveal that a person was a patient in a study, recover parts of private messages, or let someone rebuild a face or other personal features from a model’s answers.')}
{see('cyber-security', 'cy-dp', 'Differential privacy', 'The Cybersecurity subject teaches the maths of differential privacy from randomised response to DP-SGD. This chapter applies it to protecting models.')}
''', kw=['privacy attacks', 'membership inference', 'model inversion', 'training data extraction', 'OWASP ML03', 'OWASP ML04', 'memorisation'])

K.lesson('overfit', 'Overfitting is the root cause', f'''
{talk('A model that memorises its training data behaves differently on records it has seen. Its loss, the measure of error, is much lower on training records than on new ones. That difference is exactly what membership inference uses. So the first privacy defence is plain good machine learning: enough data, regularisation, early stopping and data augmentation. Watch the gap between training and test loss. A growing gap is a privacy warning as well as an accuracy warning.')}
{run('gap')}
{note('Rare records leak most. A person who appears once with unusual values is easier to spot than a typical one. Check privacy for outliers, not only on average.', 'warn')}
''', kw=['overfitting', 'generalisation gap', 'loss', 'regularisation', 'early stopping', 'outliers'])

K.lesson('audit', 'Audit your model before release', f'''
{talk('Before releasing a model trained on personal data, run a privacy audit on it. The simplest audit tries a membership inference attack with a loss threshold on records you know were in or out. The true positive rate is the share of members it spots. The false positive rate is the share of non members it wrongly flags. The difference is the attack’s advantage. Carlini and colleagues argued in 2022 that the true positive rate at a very low false positive rate is the fairest measure, because an attack that is confident about even a few people is a real harm. Tools such as ML Privacy Meter run these audits for you. Use the animation to see how overfitting and differential privacy change the advantage.')}
{fx('Membership advantage', 'advantage = TPR &minus; FPR', 'TPR is members correctly flagged, FPR is non members wrongly flagged. Near 0 is good.', key=True)}
{viz('asmia')}
{run('audit')}
{sandbox('Privacy audits run on your own models with your own held out data, by your team, in a secure environment. The goal is a number in the model card, not exposing any real person.')}
''', kw=['privacy audit', 'membership advantage', 'true positive rate', 'false positive rate', 'low FPR', 'ML Privacy Meter', 'LiRA'])

K.lesson('dp', 'Differential privacy for training', f'''
{talk('Differential privacy, defined by Dwork and colleagues in 2006, is a mathematical promise: the result barely changes whether or not any one person’s record is included, so nobody can tell from the result if you were in it. The budget epsilon measures how strong the promise is, and smaller is more private. DP-SGD, from Abadi and colleagues in 2016, makes training private with two steps on every batch: clip each example’s gradient so no single record can push the model too far, and add random noise. The US Census Bureau used differential privacy for the 2020 Census. Libraries such as Opacus for PyTorch and TensorFlow Privacy make DP training practical.')}
{fx('Differential privacy', 'P[ M(D) in S ] &le; e<sup>&epsilon;</sup> &middot; P[ M(D&prime;) in S ] + &delta;', 'D and D&prime; differ by one person. Smaller epsilon and delta mean stronger privacy.')}
{run('dpsgd')}
{setup('Opacus (DP training in PyTorch)', [
    ('Install', '<code>pip install opacus</code> alongside PyTorch. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'),
    ('Wrap', 'create a <code>PrivacyEngine</code> and call <code>make_private</code> with your model, optimiser and data loader.'),
    ('Choose', 'a noise multiplier and a maximum gradient norm, or a target epsilon and delta.'),
    ('Train', 'as usual. The engine clips, adds noise and tracks the privacy budget spent.'),
    ('Report', 'the final epsilon and delta in the model card, next to accuracy.')])}
''', kw=['differential privacy', 'epsilon', 'delta', 'DP-SGD', 'gradient clipping', 'noise multiplier', 'Opacus', 'TensorFlow Privacy', 'US Census 2020'])

K.lesson('more', 'More privacy defences', f'''
{talk('Differential privacy is the strongest tool, and others help too. Collect only the data you need and remove direct identifiers. Deduplicate, because repeated records are memorised most. Return only labels or rounded scores instead of full probabilities, which gives attackers less signal. Limit and monitor queries. Federated learning keeps raw data on users’ devices, though it still needs differential privacy to be truly private. And when a person asks for their data to be deleted, under laws such as GDPR Article 17, you need a plan: retrain without them or use machine unlearning methods, and record what you did.')}
{controls([
    ['Data minimisation', 'Train only on what is needed, drop identifiers', 'Data pipeline'],
    ['Deduplication', 'Repeated records are memorised most', 'Data pipeline'],
    ['DP training', 'Mathematical limit on what one record can reveal', 'Training'],
    ['Coarse outputs', 'Labels or rounded scores, not full probabilities', 'Serving API'],
    ['Query limits', 'Slows attacks that need many questions', 'Gateway'],
    ['Deletion plan', 'Retrain or unlearn when a person asks', 'Governance']])}
{see('cyber-security', 'cy-fedlearn', 'Federated learning in full', 'Keeping data on devices and the attacks on federated learning are covered in the Cybersecurity subject.')}
''', kw=['data minimisation', 'deduplication', 'output rounding', 'federated learning', 'machine unlearning', 'right to erasure', 'GDPR Article 17'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows models can remember personal data. A student measures overfitting and runs a simple audit. A professional trains with DP where needed, audits every release and handles deletion requests. An expert designs privacy accounting and new attacks and defences.')}
{ladder(
    '<p>A model can remember the people in its data, so be careful what you train on.</p>',
    '<p>Membership inference, overfitting gaps, advantage = TPR minus FPR.</p>',
    '<p>DP-SGD with Opacus, epsilon in model cards, audits at low FPR, deletion plans.</p>',
    '<p>Privacy accounting, auditing DP implementations, unlearning research.</p>')}
{grow('Know models remember.', 'Audit and add DP.', 'Lead privacy for ML.')}
{deep('choosing epsilon', '<p>There is no single right epsilon. Values below 1 are a strong promise, values up to around 10 are common in deployed systems. Always report epsilon, delta, and what one record means, such as one message or one user, because the promise depends on that unit.</p>')}
''', kw=['beginner', 'expert', 'choosing epsilon'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Attacks</b>: membership inference (2017), model inversion (2015), extraction (2021). OWASP ML03 and ML04.',
    '<b>Root cause</b>: overfitting. Watch the train and test loss gap, especially for rare records.',
    '<b>Audit</b>: advantage = TPR minus FPR, judge at low FPR, tools like ML Privacy Meter, own models only.',
    '<b>DP</b>: Dwork 2006, DP-SGD clip plus noise (2016), Opacus, report epsilon and delta.',
    '<b>More</b>: minimise, deduplicate, coarse outputs, query limits, federated learning, deletion plans.'],
    'Securing ML models 2.1: model extraction and protecting model IP.')}
{files('Two tasks: compute audit advantage and clip gradients.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Membership inference tries to learn', ['The model size', 'Whether a record was in the training data', 'The GPU type', 'The price'], 1, 'In or out.', 'That fact can itself be sensitive.')
K.quiz('e', 'What makes membership inference easier?', ['More data', 'Overfitting', 'Regularisation', 'Smaller models'], 1, 'Memorising.', 'The loss gap gives it away.')
K.quiz('e', 'A smaller epsilon in differential privacy means', ['Weaker privacy', 'Stronger privacy', 'Faster training', 'No change'], 1, 'Smaller is stronger.', 'It limits what one record can change.')
K.quiz('m', 'DP-SGD does two things to each batch', ['Sorts and shuffles', 'Clips each example’s gradient and adds noise', 'Deletes and copies', 'Encrypts and compresses'], 1, 'Abadi 2016.', 'Clipping bounds one record’s effect.')
K.quiz('m', 'Membership advantage is', ['TPR plus FPR', 'TPR minus FPR', 'Accuracy', 'Loss'], 1, 'Better than guessing by how much.', 'Near 0 is good.')
K.quiz('m', 'Returning only labels instead of full probabilities', ['Leaks more', 'Gives attackers less signal', 'Is illegal', 'Changes accuracy'], 1, 'Coarse outputs.', 'A cheap extra layer.')
K.quiz('m', 'Which body used differential privacy for its 2020 count?', ['A bank', 'The US Census Bureau', 'A football club', 'A school'], 1, 'Census.', 'A big real deployment.')
K.quiz('h', 'Why judge attacks by TPR at a low FPR?', ['It is easier', 'Being confident about even a few people is a real harm', 'It hides results', 'It is required by GPUs'], 1, 'Carlini 2022.', 'Averages can hide risk to individuals.')
K.quiz('h', 'Federated learning alone', ['Guarantees privacy', 'Keeps raw data on devices but still needs DP for strong privacy', 'Is the same as DP', 'Removes the need for audits'], 1, 'Updates can leak.', 'Combine with DP and secure aggregation.')
K.quiz('h', 'Why deduplicate training data for privacy?', ['To save disk only', 'Repeated records are memorised most', 'Duplicates are illegal', 'For colour'], 1, 'Repetition.', 'Also improves quality.')
K.quiz('x', 'Interview: you must release a model trained on patient records. What privacy steps do you take?', ['Just release it', 'Minimise and de identify data, deduplicate, regularise, train with DP-SGD and report epsilon, audit membership inference at low FPR, return coarse outputs, limit queries, document in a model card, and have a deletion plan', 'Only encrypt the file', 'Train longer'], 1, 'Layers plus audit.', 'Health data needs the strongest care.')

K.calc('e', 'Train loss 0.03, test loss 0.52. What is the gap?', '0.49', 'Subtract.', ['0.52 - 0.03.', '= 0.49.', eq('0.49, a privacy warning')], check=0.49)
K.calc('e', 'An audit spots 9 of 10 members. What is the TPR in percent?', '90', 'Divide.', ['9 / 10.', '= 0.9.', eq('90 percent')], check=90)
K.calc('m', 'It also flags 2 of 10 non members. What is the advantage in percentage points?', '70', 'TPR minus FPR.', ['FPR = 20 percent.', '90 - 20.', eq('70 points')], check=70)
K.calc('m', 'A gradient (3, 4) is clipped to norm 1. What is its first component after clipping? Give 1 decimal.', '0.6', 'Divide by the norm.', ['Norm = 5.', '3 / 5.', eq('0.6')], check=0.6)
K.calc('h', 'With epsilon = 1, the result can be at most how many times more likely with you than without you? Give 2 decimals.', '2.72', 'e to the epsilon.', ['e<sup>1</sup>.', '&asymp; 2.718.', eq('about 2.72 times')], check=2.72, tol=0.005)
K.calc('h', 'With epsilon = 0.1, what is that factor? Give 3 decimals.', '1.105', 'e to the 0.1.', ['e<sup>0.1</sup>.', '&asymp; 1.10517.', eq('about 1.105')], check=1.105, tol=0.0005)

K.assign('adv', 'e', 'Audit advantage',
         '<p>Write <code>advantage(members, others, t)</code>. A loss below t is guessed as a member. Return TPR minus FPR rounded to 2 decimals.</p>',
         '''
def advantage(members, others, t):
    # your code here
    pass
''', [('advantage([0.1, 0.2], [0.5, 0.05], 0.3)', 0.5), ('advantage([0.5], [0.5], 0.3)', 0.0), ('advantage([0.01, 0.02], [0.9, 0.8], 0.1)', 1.0)],
         '''
def advantage(members, others, t):
    tpr = sum(l < t for l in members) / len(members)
    fpr = sum(l < t for l in others) / len(others)
    return round(tpr - fpr, 2)
''', 'Two shares, then subtract.', '<p>Report this number for every model trained on personal data.</p>')
K.assign('clip', 'm', 'Clip gradients',
         '<p>Write <code>clip(grads, C)</code>. grads is a list of gradient lists. Scale each one so its length is at most C (leave shorter ones unchanged). Round every number to 3 decimals.</p>',
         '''
import math

def clip(grads, C):
    # your code here
    pass
''', [('clip([[3, 4]], 1)', [[0.6, 0.8]]), ('clip([[0.3, 0.4], [6, 8]], 1)', [[0.3, 0.4], [0.6, 0.8]]), ('clip([[0, 0]], 1)', [[0, 0]])],
         '''
import math

def clip(grads, C):
    out = []
    for g in grads:
        n = math.sqrt(sum(v * v for v in g))
        s = min(1, C / n) if n > 0 else 1
        out.append([round(v * s, 3) for v in g])
    return out
''', 'Scale by min(1, C / norm), and guard against a zero norm.', '<p>Clipping is the half of DP-SGD that bounds each person’s influence.</p>')

K.must('Attacks', 'Membership inference (Shokri 2017), model inversion (2015), training data extraction (2021). OWASP ML03, ML04.')
K.must('Root cause', 'Overfitting: a big train and test loss gap means memorising. Rare records leak most.')
K.must('Audit', 'Advantage = TPR minus FPR, judged at low FPR (Carlini 2022). Tools: ML Privacy Meter. Own models only.')
K.must('Differential privacy', 'Dwork 2006. DP-SGD clips each gradient and adds noise (Abadi 2016). Opacus, TensorFlow Privacy. Report epsilon and delta. US Census 2020.')
K.must('More defences', 'Minimise, deduplicate, coarse outputs, query limits, federated learning plus DP, deletion plans for GDPR Article 17 and DPDP.')

T = K.topic(
    slug='as-privacy', topic='as-privacy', step=(1, 'Attacks on the model', 'as-m1', 'Adversarial examples, poisoned data and privacy leaks from trained models.', 'Securing ML models'),
    title='Privacy attacks and differential privacy: models that forget the details', short='Model privacy', badge='1.3', minutes=50,
    lead='How models leak training data through membership inference, inversion and extraction, why overfitting is the root cause, auditing models before release, DP-SGD training and other privacy defences.',
    desc='membership inference, model inversion, training data extraction, privacy audit, membership advantage, overfitting, differential privacy, epsilon, DP-SGD, gradient clipping, Opacus, ML Privacy Meter, federated learning, machine unlearning, OWASP ML03, ML04',
    summary='Audit ML models for privacy leaks and train them with differential privacy.',
    keywords=['membership inference', 'differential privacy', 'DP-SGD', 'privacy audit'],
    recap='<p>A model should learn patterns, not people. Reduce overfitting, audit what it reveals, and use differential privacy when the data is personal.</p>',
    added='2026-12-03')
