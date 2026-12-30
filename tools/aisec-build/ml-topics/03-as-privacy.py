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
<h3>The teacher who tells too much</h3>
<p>A teacher tells a class about difficult children, naturally without any names. &ldquo;There was once a boy who had a glass eye and kept a parrot.&rdquo; Half the village knows at once who is meant. The teacher had given away no secret on purpose. The detail was simply so rare that it was enough.</p>
<p>A model learns from the data of people, and it is supposed to remember only what they have in common. Sometimes it remembers the parrot.</p>
<p>There are three ways in which this comes out. The first is the mildest and nevertheless serious. One finds out that somebody was among the training data at all. This is membership inference. &ldquo;So what?&rdquo; you may think. But if the model was trained with patients from a clinic for addiction, then this one fact is already the secret.</p>
<p>With the second, inversion, one reconstructs what a typical member looks like. In 2015 researchers obtained from a program for recognising faces a blurred but recognisable face, although they knew only the name. The third is extraction: the model recites something word for word, such as a telephone number from an e-mail that it once read.</p>
{wwh('Privacy attacks on models try to learn who or what was in the training data, or to recover the data itself.',
     'Models are trained on medical records, messages, photos and financial data, and laws require that personal data stays protected.',
     'Collect less, remove duplicates and personal data, reduce overfitting, train with differential privacy where needed, limit outputs and queries, and audit models before release.')}
{risk('A leaky model can reveal that a person was a patient in a study, recover parts of private messages, or let someone rebuild a face or other personal features from a model’s answers.')}
<p>Notice that none of these ways needs access to the data. It is enough to be allowed to ask the finished model. The data can be locked up in the best safe in the world, and a piece of them walks around outside, in the model.</p>
{see('cyber-security', 'cy-dp', 'Differential privacy', 'The Cybersecurity subject teaches the maths of differential privacy from randomised response to DP-SGD. This chapter applies it to protecting models.')}
''', kw=['privacy attacks', 'membership inference', 'model inversion', 'training data extraction', 'OWASP ML03', 'OWASP ML04', 'memorisation'])

K.lesson('overfit', 'Overfitting is the root cause', f'''
<h3>Learning by heart or understanding</h3>
<p>Two pupils prepare for a mathematics test. One has understood how to calculate with fractions. The other has learned the thirty exercises from the book by heart. If you give them one of the thirty, both are right. If you give them a new one, the second fails.</p>
<p>Now an interesting turn. Suppose you do not know which exercises were in the book. You could find out by asking the second pupil: where they answer like a shot, it was in there. The first pupil gives nothing away, since they are equally good at all of them.</p>
<p>A model that learns by heart is the second pupil. The technical term is overfitting. It is bad for two reasons: it fails with new cases, and it gives away what it was trained with.</p>
{run('gap')}
<p>The program compares the error on the training data with the error on new ones. After 5 rounds 0.42 and 0.45, hardly a difference. After 20 rounds 0.18 and 0.31: both have become smaller, the gap is 0.13. After 60 rounds the error on the known data is almost zero, 0.03, while on new ones it has risen to 0.52. The gap is 0.49. Between round 20 and round 60 the model did not become cleverer. It learned by heart.</p>
<p>So the first protection for privacy costs nothing extra. It is good craftsmanship: stop in time, collect enough data, delete duplicates. Something that was in the collection a hundred times is learned by heart best of all.</p>
{note('Rare records leak most. A person who appears once with unusual values is easier to spot than a typical one. Check privacy for outliers, not only on average.', 'warn')}
<p>Think of the parrot. On average everything may look fine, and still it is possible to read out the one unusual person. Those who are rare are the ones who need protection most, and they are the ones who disappear in an average.</p>
''', kw=['overfitting', 'generalisation gap', 'loss', 'regularisation', 'early stopping', 'outliers'])

K.lesson('audit', 'Audit your model before release', f'''
<h3>Breaking into your own house</h3>
<p>Before you go on holiday, you walk round your house and try whether the windows are shut. A privacy audit is this walk. You play the attacker, with your own model and with data of which you know whether they were in it.</p>
<p>The simplest attack goes like this. You take a record and look at how large the error of the model is. If it is very small, the model seems to know this case, so you guess: it was in the training. If it is large, you guess: it was not.</p>
<p>Now you count two things. How many of the real members did you recognise? This is the true positive rate, TPR. And how many strangers did you wrongly take for members? This is the false positive rate, FPR. The difference shows how much better you are than somebody who guesses blindly.</p>
{fx('Membership advantage', 'advantage = TPR &minus; FPR', 'TPR is members correctly flagged, FPR is non members wrongly flagged. Near 0 is good.', key=True)}
{viz('asmia')}
<p>In the animation there are 12 strangers in grey and 12 members in purple. The strangers are spread out, and the members are crowded together near zero: the model has learned them by heart. With a limit of 0.2 the auditor finds 12 of 12 members and wrongly suspects 3 of 12 strangers. So TPR is 100 per cent, FPR 25 per cent, advantage 75 points. This is a leaky model.</p>
<p>Now change the epochs from 45 to 10. The purple points move to the right and mix with the grey ones. After that go back to 45 and switch on differential privacy with strong noise. They mix as well, but in this case because the noise covers the tracks. Watch the accuracy too, for it goes down a little. You will not get this protection for nothing.</p>
{run('audit')}
<p>The program arrives at 90 and 10 per cent, so an advantage of 80 per cent. A blind guess would have 0.</p>
<h3>Why the average deceives</h3>
<p>In 2022 researchers pointed out something important. Imagine an attack that is right only a little more often than chance for most people. But for three out of a thousand it is absolutely certain. On average it looks harmless. For these three it is a disaster. That is why today one asks: if the attacker is allowed only one mistake in a thousand, how many people do they recognise all the same? If somebody shows you a privacy audit, ask for exactly this number.</p>
{sandbox('Privacy audits run on your own models with your own held out data, by your team, in a secure environment. The goal is a number in the model card, not exposing any real person.')}
<h3>How to report the result</h3>
<p>You have attacked your own model and found out something. How do you say it so that others can do something with it?</p>
<p>&ldquo;The attack was right in 53 per cent of the cases&rdquo; sounds harmless, since guessing would have been 50. But you saw above that averages can deceive. So add a second sentence: &ldquo;For the 1 per cent of the records about which it was most certain, it was right in 90 per cent.&rdquo; For these people the model really does give something away. Who are they? Usually the unusual ones. The only patient with a rare disease. The only person over 100.</p>
<p>Then say what follows from it. If the data are about favourite colours, probably nothing. If merely being in the data gives something away, for example because all the people in it were in a clinic for addiction, then even one person is too many.</p>
<p>And say how it was tested. How many records, which method, how strong was the attacker assumed to be? A test with a weak attacker that finds nothing does not prove much. It is like testing a lock by looking at it. So use at least one well-known method that others use as well, and name it. Then somebody can repeat it next year and see whether it has become better.</p>
''', kw=['privacy audit', 'membership advantage', 'true positive rate', 'false positive rate', 'low FPR', 'ML Privacy Meter', 'LiRA'])

K.lesson('dp', 'Differential privacy for training', f'''
<h3>The coin in the pocket</h3>
<p>A researcher asks a hundred people: &ldquo;Have you ever taken something in a shop without paying?&rdquo; Nobody will say yes. So she suggests a trick. Everybody tosses a coin in secret. With heads you answer honestly. With tails you toss once more, and say yes with heads and no with tails.</p>
<p>Now if Ben says yes, you know nothing about Ben. Perhaps it was the coin. But the researcher knows how often a coin decides, and can calculate back. Suppose that 30 of 100 say yes. From the 50 who tossed tails, about 25 came by chance. So 5 of the other 50 were honest yes answers, that is 10 per cent. She learns the truth about the group and nothing certain about anybody in it.</p>
<p>This is the idea behind differential privacy. It is a promise that can be proved: whether you were in the data or not, the result looks almost the same. How much &ldquo;almost&rdquo; is, is said by a number called epsilon. Small means strong protection.</p>
{fx('Differential privacy', 'P[ M(D) in S ] &le; e<sup>&epsilon;</sup> &middot; P[ M(D&prime;) in S ] + &delta;', 'D and D&prime; differ by one person. Smaller epsilon and delta mean stronger privacy.')}
<p>The formula looks harder than it is. On the left is the probability of a certain result with you, on the right without you. The two may differ at most by the factor e<sup>ε</sup>. With ε = 0.1 this is about 1.1, so hardly a difference. With ε = 1 it is 2.7. With ε = 10 it is over 22,000, and then the promise says practically nothing. So a sentence such as &ldquo;We use differential privacy&rdquo; is worthless without the number.</p>
<h3>How it gets into the training</h3>
<p>A model learns in small steps. For every example it is calculated in which direction the numbers should move. An unusual case pulls with all its might. This is exactly the parrot that is being remembered.</p>
<p>DP-SGD does two things. First every pull is limited: nobody may pull harder than 1. Then a little chance is added, like the coin.</p>
{run('dpsgd')}
<p>In the output there are three examples with a strength of 0.22, 6.4 and 0.36. The second is the odd one. After the limiting it is 1.0, and the other two are unchanged. Then noise is added to the average. In the final result nobody can tell any longer whether the odd one was there.</p>
{setup('Opacus (DP training in PyTorch)', [
    ('Install', '<code>pip install opacus</code> alongside PyTorch. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'),
    ('Wrap', 'create a <code>PrivacyEngine</code> and call <code>make_private</code> with your model, optimiser and data loader.'),
    ('Choose', 'a noise multiplier and a maximum gradient norm, or a target epsilon and delta.'),
    ('Train', 'as usual. The engine clips, adds noise and tracks the privacy budget spent.'),
    ('Report', 'the final epsilon and delta in the model card, next to accuracy.')])}
<h3>What it costs</h3>
<p>The model becomes somewhat less accurate, and the training takes longer and needs more memory. And there is an uncomfortable side effect: it is the rare groups that lose the most accuracy, since it is their influence that is limited. So measure the accuracy for each group separately and write both down, epsilon and the losses. A large example is the American census of 2020, which was published with this method. There were long discussions about how much noise is right. It is a decision about values and not only a technical one.</p>
''', kw=['differential privacy', 'epsilon', 'delta', 'DP-SGD', 'gradient clipping', 'noise multiplier', 'Opacus', 'TensorFlow Privacy', 'US Census 2020'])

K.lesson('more', 'More privacy defences', f'''
<h3>Many small locks</h3>
<p>Not every project needs the heavy machinery. Often a few simple measures bring more, and they should come first in any case.</p>
<p>Do not collect what you do not need. A model that predicts how long a repair takes does not need a date of birth. Delete duplicates. Do not give out more than necessary: &ldquo;probably yes&rdquo; instead of 0.98734, since every digit after the decimal point is a clue for an attacker. Limit how often somebody may ask.</p>
{controls([
    ['Data minimisation', 'Train only on what is needed, drop identifiers', 'Data pipeline'],
    ['Deduplication', 'Repeated records are memorised most', 'Data pipeline'],
    ['DP training', 'Mathematical limit on what one record can reveal', 'Training'],
    ['Coarse outputs', 'Labels or rounded scores, not full probabilities', 'Serving API'],
    ['Query limits', 'Slows attacks that need many questions', 'Gateway'],
    ['Deletion plan', 'Retrain or unlearn when a person asks', 'Governance']])}
<h3>Data that stay at home</h3>
<p>With federated learning the data do not travel. The model comes to the telephone, learns a little there, and only what it has learned is sent back. The suggestions on the keyboard of many telephones have been improved like this. It sounds perfect, but from what was learned conclusions can be drawn as well. This is why it is combined with differential privacy.</p>
<h3>&ldquo;Please forget me&rdquo;</h3>
<p>A customer demands the deletion of their data. In the database this is done quickly. But the model has learned from them. One cannot reach into a cake that has been baked and take out one egg.</p>
<p>There are three honest ways. You train again without this person, which is clean and expensive. You use methods of machine unlearning, which are promising and still young, and one should check whether they really worked. Or you built it cleverly from the beginning: you train regularly anyway, say every month, and see to it that deleted people are no longer included next time. Many companies choose the third way. The important thing is that you decide on it before the first letter arrives.</p>
{see('cyber-security', 'cy-fedlearn', 'Federated learning in full', 'Keeping data on devices and the attacks on federated learning are covered in the Cybersecurity subject.')}
''', kw=['data minimisation', 'deduplication', 'output rounding', 'federated learning', 'machine unlearning', 'right to erasure', 'GDPR Article 17'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A model can remember the people in its data, so be careful what you train on.</p>',
    '<p>Membership inference, overfitting gaps, advantage = TPR minus FPR.</p>',
    '<p>DP-SGD with Opacus, epsilon in model cards, audits at low FPR, deletion plans.</p>',
    '<p>Privacy accounting, auditing DP implementations, unlearning research.</p>')}
{grow('Know models remember.', 'Audit and add DP.', 'Lead privacy for ML.')}
{deep('choosing epsilon', '<p>There is no single right epsilon. Values below 1 are a strong promise, values up to around 10 are common in deployed systems. Always report epsilon, delta, and what one record means, such as one message or one user, because the promise depends on that unit.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We removed the names, so the data are anonymous.&rdquo; Remember the glass eye and the parrot. A date of birth, a postcode and a gender together are enough to identify most people uniquely, as studies in the United States have shown. A name is only one of many ways of recognising somebody.</p>
''', kw=['beginner', 'expert', 'choosing epsilon'])

K.lesson('recap', 'Chapter summary', f'''
<p>Tell somebody the story of the coin. If they understand why nobody learns anything about Ben and the researcher nevertheless knows the result, then they have understood differential privacy, and you have too.</p>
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
