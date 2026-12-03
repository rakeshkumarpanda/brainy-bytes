# Responsible AI 1.1: fairness and bias. Checked against Reuters' report on Amazon's recruiting model (October 2018),
# Buolamwini and Gebru "Gender Shades" (2018), ProPublica "Machine Bias" on COMPAS (May 2016), Obermeyer et al. in
# Science (2019, a health algorithm that used cost as a stand in for need), Suresh and Guttag "A Framework for
# Understanding Sources of Harm" (2021), Hardt, Price and Srebro "Equality of Opportunity" (2016), Kleinberg,
# Mullainathan and Raghavan (2016) and Chouldechova (2017) on why fairness measures can conflict, the US Uniform
# Guidelines on Employee Selection Procedures (1978, four fifths rule), New York City Local Law 144 (enforced from 5
# July 2023), EU AI Act Article 10, Kamiran and Calders (2012, reweighing), and the Fairlearn and AIF360 documentation.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-fair')
K = Kit()

K.code('rates', r'''
# Selection rate for each group, and the impact ratio used by the four fifths rule
picked = {"group A": (30, 100), "group B": (18, 100)}     # (selected, applicants)

rates = {g: s / n for g, (s, n) in picked.items()}
for g, r in rates.items():
    print(g, "selection rate:", r)
ratio = min(rates.values()) / max(rates.values())
print("impact ratio:", round(ratio, 2))
print("passes the four fifths rule:", ratio >= 0.8)
''')

K.code('eqopp', r'''
# Equal opportunity: among people who really are qualified, does each group get picked at the same rate?
people = [  # (group, really qualified, model picked)
    ("A", 1, 1), ("A", 1, 1), ("A", 1, 0), ("A", 0, 0), ("A", 0, 1),
    ("B", 1, 1), ("B", 1, 0), ("B", 1, 0), ("B", 0, 0), ("B", 0, 0),
]

def true_positive_rate(group):
    qualified = [p for p in people if p[0] == group and p[1] == 1]
    return sum(p[2] for p in qualified) / len(qualified)

a, b = true_positive_rate("A"), true_positive_rate("B")
print("TPR group A:", round(a, 2), " TPR group B:", round(b, 2))
print("equal opportunity gap:", round(a - b, 2))
''')

K.code('reweigh', r'''
# Reweighing (Kamiran and Calders 2012): give each (group, label) cell the weight that makes group and label independent
counts = {("A", 1): 40, ("A", 0): 20, ("B", 1): 10, ("B", 0): 30}
total = sum(counts.values())
group = {g: sum(v for (gg, _), v in counts.items() if gg == g) for g in "AB"}
label = {y: sum(v for (_, yy), v in counts.items() if yy == y) for y in (0, 1)}

for (g, y), n in counts.items():
    expected = group[g] * label[y] / total
    print(g, y, "weight:", round(expected / n, 2))
''')

K.lesson('what', 'What fairness and bias mean for AI', f'''
{talk('An AI system is unfair when it treats people worse because of who they are, such as their gender, caste, religion, skin colour, age or disability, rather than what matters for the decision. This is not just a theory. In 2018 Reuters reported that Amazon dropped a recruiting model that had learned to mark down CVs containing the word “women’s”. The same year the Gender Shades study found commercial face analysis tools made errors of up to about 35 percent for darker skinned women, but under 1 percent for lighter skinned men. In 2019 a study in Science showed that a US health algorithm used past spending as a stand in for health need, so Black patients had to be sicker than white patients to get the same score.')}
{wwh('Bias is a systematic difference in how a model treats groups of people. Fairness is the work of measuring that difference and reducing it to an acceptable, justified level.',
     'Unfair models harm real people at scale, break equality and anti discrimination laws, and destroy trust in the organisation that uses them.',
     'Find where bias enters, measure it with the right fairness metric for the decision, fix it at the data, the model or the threshold, and keep watching after launch.')}
{risk('A biased model repeats past unfairness thousands of times a day, quietly, and with an air of objectivity. People may not even know a model judged them, so they cannot complain.')}
''', kw=['fairness', 'bias', 'discrimination', 'Amazon recruiting', 'Gender Shades', 'health algorithm', 'protected attributes'])

K.lesson('where', 'Where bias comes from', f'''
{talk('Bias can enter at every stage, which is why one check at the end is not enough. Suresh and Guttag (2021) describe the main sources. Historical bias is when the world itself was unfair, so even perfect data copies the unfairness. Representation bias is when some groups are missing or rare in the data. Measurement bias is when the thing you measure is a poor stand in for what you care about, like spending for health need. Aggregation bias is when one model is forced to fit groups that behave differently. Evaluation bias is when the test set does not represent everyone. Deployment bias is when a model is used for a purpose or a population it was not built for.')}
{table(['Source', 'Plain meaning', 'Everyday example'], [
    ['Historical', 'The past was unfair', 'Old hiring data with few women in tech roles'],
    ['Representation', 'Some groups barely in the data', 'Face photos mostly of lighter skinned men'],
    ['Measurement', 'A poor stand in for the real goal', 'Medical spending used for medical need'],
    ['Aggregation', 'One model for groups that differ', 'One blood sugar model for all ethnic groups'],
    ['Evaluation', 'Test set misses people', 'Speech model tested only on one accent'],
    ['Deployment', 'Used where it does not fit', 'A city model reused in villages']])}
{note('Removing the protected column, such as gender, does not remove bias. Other columns like name, college or postcode can act as proxies and carry the same signal.', 'warn')}
''', kw=['historical bias', 'representation bias', 'measurement bias', 'proxy variables', 'aggregation bias', 'evaluation bias', 'deployment bias'])

K.lesson('measure', 'How to measure fairness', f'''
{talk('There are several fairness metrics, and each answers a different question. Demographic parity asks whether each group is selected at the same rate. In US hiring, the 1978 Uniform Guidelines use the four fifths rule: if one group’s selection rate is below 80 percent of the highest group’s rate, that is a warning sign of adverse impact. New York City’s Local Law 144, enforced from 5 July 2023, requires a yearly independent bias audit with such impact ratios for automated hiring tools. Equal opportunity, from Hardt and colleagues (2016), asks whether qualified people in each group are selected at the same rate, which means equal true positive rates. Equalised odds also asks for equal false positive rates.')}
{fx('Impact ratio', 'impact ratio = ' + frac('selection rate of the lower group', 'selection rate of the highest group'), 'Below 0.8 fails the four fifths rule and needs a closer look.', key=True)}
{fx('Equal opportunity gap', 'gap = TPR<sub>A</sub> &minus; TPR<sub>B</sub>', 'TPR is the share of truly qualified people the model picks. Near 0 is fair by this measure.')}
{viz('asfair')}
{run('rates')}
{run('eqopp')}
''', kw=['demographic parity', 'four fifths rule', 'impact ratio', 'adverse impact', 'equal opportunity', 'equalised odds', 'true positive rate', 'NYC Local Law 144'])

K.lesson('tradeoff', 'Why you cannot have every fairness at once', f'''
{talk('In 2016 ProPublica studied COMPAS, a tool used in US courts to predict reoffending. It found that Black defendants who did not reoffend were almost twice as likely as white defendants to be wrongly labelled high risk. The tool’s maker replied that its scores were equally accurate for both groups. Both were right about different metrics. Kleinberg and colleagues (2016) and Chouldechova (2017) proved that when groups have different base rates, a model cannot satisfy calibration and equal error rates at the same time, except in special cases. So fairness is a choice, not a single number. The team must decide which harm matters most for this decision, write down why, and involve the people affected.')}
{versus('Picking a fairness metric', ['Decision', 'Main worry', 'Metric to lead with'], [
    ['Job shortlist', 'Qualified people from a group are missed', 'Equal opportunity, impact ratio'],
    ['Loan approval', 'Scores mean different things for different groups', 'Calibration by group, plus error rates'],
    ['Fraud alerts', 'Innocent people from one group are flagged more', 'Equal false positive rates'],
    ['Medical screening', 'Sick people from a group are missed', 'Equal true positive rates']],
    'Choose the metric from the harm, write the reason down, and report more than one number.')}
''', kw=['COMPAS', 'ProPublica', 'impossibility', 'calibration', 'base rates', 'trade offs'])

K.lesson('fix', 'How to reduce bias', f'''
{talk('Fixes come in three places. Before training, fix the data: collect more from missing groups, check labels, and reweigh records so that groups and outcomes are balanced, as Kamiran and Calders proposed in 2012. During training, add a fairness constraint so the model is penalised for unfair gaps. After training, adjust decision thresholds or review borderline cases by hand. Each choice has legal and ethical limits, so involve your legal team. The EU AI Act, Article 10, requires providers of high risk systems to examine their data for possible biases and take measures to detect, prevent and reduce them.')}
{run('reweigh')}
{setup('Fairness checks with Fairlearn', [
    ['Install', '<code>pip install fairlearn scikit-learn</code> New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Measure', 'Use <code>MetricFrame</code> with your metric, true labels, predictions and the sensitive feature to see each group’s numbers.'],
    ['Compare', 'Read <code>.by_group</code> and <code>.difference()</code> to find the gap.'],
    ['Mitigate', 'Try <code>ThresholdOptimizer</code> or <code>ExponentiatedGradient</code> and compare accuracy and gaps.'],
    ['Alternative', 'IBM’s AIF360 toolkit offers similar metrics and reweighing.']])}
{controls([
    ['Data review', 'Find missing groups and proxies', 'Before training'],
    ['Reweighing or resampling', 'Balances groups and outcomes', 'Data preparation'],
    ['Fairness constraints', 'Penalises gaps while learning', 'Training'],
    ['Threshold review', 'Checks gaps at the decision point', 'After training'],
    ['Bias audit and monitoring', 'Repeats the measures on live data', 'In production']])}
{law([
    ['1978', 'US Uniform Guidelines on Employee Selection Procedures, four fifths rule'],
    ['5 July 2023', 'New York City Local Law 144 enforcement starts, yearly bias audits for hiring tools'],
    ['2024 onward', 'EU AI Act Article 10, data governance and bias checks for high risk systems']])}
''', kw=['reweighing', 'fairness constraints', 'threshold adjustment', 'Fairlearn', 'AIF360', 'EU AI Act Article 10', 'bias audit'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that AI can treat groups unfairly. A student measures selection rates and true positive rates for each group. A professional chooses metrics from the harm, runs audits and mitigations, and reports them. An expert designs fairness programs, handles trade offs with affected communities and lawyers, and researches new methods.')}
{ladder(
    '<p>AI can be unfair to groups of people, and it can learn this from old data.</p>',
    '<p>Selection rates, the four fifths rule, true positive rates by group.</p>',
    '<p>Bias sources, metric choice, Fairlearn, reweighing, audits, monitoring.</p>',
    '<p>Impossibility results, intersectional fairness, causal fairness, community involvement.</p>')}
{grow('Spot unfair outcomes.', 'Measure and fix gaps.', 'Run fairness programs.')}
{deep('intersectional fairness', '<p>A model can look fair for women overall and for darker skinned people overall, yet be very unfair for darker skinned women. Gender Shades showed exactly this. Always check combinations of groups where you have enough data.</p>')}
''', kw=['beginner', 'expert', 'intersectional'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Real harm</b>: Amazon recruiting (2018), Gender Shades (2018), COMPAS (2016), a US health algorithm (2019).',
    '<b>Sources</b>: historical, representation, measurement, aggregation, evaluation, deployment. Proxies carry bias.',
    '<b>Measure</b>: impact ratio and the four fifths rule, equal opportunity, equalised odds, calibration.',
    '<b>Trade off</b>: different base rates mean not all metrics can match. Choose from the harm, write it down.',
    '<b>Fix</b>: data, training or threshold, then audit and monitor. NYC LL 144, EU AI Act Article 10.'],
    'Responsible AI in practice 1.2: explainability.')}
{files('Two tasks: compute an impact ratio and a true positive rate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A model is unfair when it', ['Is slow', 'Treats people worse because of who they are rather than what matters', 'Uses Python', 'Has many layers'], 1, 'Group based harm.', 'Measure it per group.')
K.quiz('e', 'Why did Amazon drop its recruiting model?', ['It was too slow', 'It marked down CVs mentioning “women’s”', 'It cost too much', 'It had no data'], 1, 'Reuters, 2018.', 'Historical bias.')
K.quiz('e', 'Removing the gender column always removes gender bias.', ['True', 'False, other columns can act as proxies'], 1, 'Proxies.', 'Names, colleges, postcodes.')
K.quiz('m', 'The four fifths rule flags a problem when', ['Selection rates are equal', 'A group’s selection rate is below 80 percent of the highest group’s', 'Accuracy is 80 percent', 'There are five groups'], 1, 'Ratio below 0.8.', 'US Uniform Guidelines, 1978.')
K.quiz('m', 'Equal opportunity compares', ['Selection rates overall', 'True positive rates across groups', 'Training time', 'Model size'], 1, 'Qualified people picked.', 'Hardt et al., 2016.')
K.quiz('m', 'Using medical spending as a stand in for health need is', ['Historical bias', 'Measurement bias', 'Evaluation bias', 'No bias'], 1, 'Poor stand in.', 'Science, 2019.')
K.quiz('m', 'NYC Local Law 144 requires', ['Free AI', 'Yearly independent bias audits for automated hiring tools', 'Banning AI', 'Open source models'], 1, 'Hiring tools.', 'Enforced from 5 July 2023.')
K.quiz('h', 'COMPAS shows that', ['Fairness is one number', 'Different fairness metrics can conflict when base rates differ', 'Models are always fair', 'Courts never use AI'], 1, 'Both sides were right on different metrics.', 'Kleinberg 2016, Chouldechova 2017.')
K.quiz('h', 'Reweighing works by', ['Deleting a group', 'Giving each group and label combination a weight so they look independent', 'Changing the model size', 'Adding noise to outputs'], 1, 'Balance before training.', 'Kamiran and Calders, 2012.')
K.quiz('h', 'Gender Shades showed the value of', ['Faster GPUs', 'Checking combinations of groups, not each group alone', 'Bigger models', 'Removing tests'], 1, 'Intersectional.', 'Darker skinned women had the most errors.')
K.quiz('x', 'Interview: your bank’s loan model approves 50 percent of men and 35 percent of women. What do you do?', ['Ignore it', 'Compute the impact ratio (0.7, below 0.8), check whether qualified applicants are approved at equal rates, look for proxies and data gaps, test mitigations such as reweighing or threshold review with legal advice, document the choice, and monitor after the fix', 'Delete the gender column only', 'Approve everyone'], 1, 'Measure, explain, fix, monitor.', 'Write down the reasoning.')

K.calc('e', 'Group A: 30 of 100 selected. What is the selection rate?', '0.3', 'Divide.', ['30 / 100.', '= 0.3.', eq('0.3')], check=0.3, tol=0.001)
K.calc('e', 'Group B: 18 of 100 selected. Impact ratio against group A (0.3)?', '0.6', 'Lower over higher.', ['0.18 / 0.3.', '= 0.6.', eq('0.6, fails the four fifths rule')], check=0.6, tol=0.001)
K.calc('m', 'Group A rate is 0.5. What is the lowest rate for group B that passes the four fifths rule?', '0.4', '0.8 times the top rate.', ['0.8 &times; 0.5.', '= 0.4.', eq('0.4')], check=0.4, tol=0.001)
K.calc('m', 'Of 40 qualified people in group B, the model picks 26. What is the TPR?', '0.65', 'Picked over qualified.', ['26 / 40.', '= 0.65.', eq('0.65')], check=0.65, tol=0.001)
K.calc('h', 'TPR is 0.8 for group A and 0.65 for group B. Equal opportunity gap in percentage points?', '15', 'Subtract, then times 100.', ['0.8 &minus; 0.65 = 0.15.', '&times; 100.', eq('15 points')], check=15, tol=0.01)
K.calc('h', 'Reweighing: 100 records, group A 60, label 1 has 50, cell (A, 1) has 40. Weight = (60 &times; 50 / 100) / 40?', '0.75', 'Expected over actual.', ['60 &times; 50 / 100 = 30.', '30 / 40.', eq('0.75')], check=0.75, tol=0.001)

K.assign('ratio', 'e', 'Compute an impact ratio',
         '<p>Write <code>impact_ratio(rates)</code>. rates is a dict of group to selection rate. Return the lowest rate divided by the highest, rounded to 2 decimals. If the highest rate is 0, return 1.0.</p>',
         '''
def impact_ratio(rates):
    # your code here
    pass
''', [('impact_ratio({"A": 0.3, "B": 0.18})', 0.6), ('impact_ratio({"A": 0.5, "B": 0.5, "C": 0.45})', 0.9), ('impact_ratio({"A": 0, "B": 0})', 1.0)],
         '''
def impact_ratio(rates):
    hi = max(rates.values())
    if hi == 0:
        return 1.0
    return round(min(rates.values()) / hi, 2)
''', 'min and max over rates.values().', '<p>Below 0.8 is a warning sign, not automatic proof of discrimination.</p>')
K.assign('tpr', 'm', 'True positive rate',
         '<p>Write <code>tpr(y_true, y_pred)</code>. Both are lists of 0 and 1. Return the share of true 1s that were predicted 1, rounded to 2 decimals. Return 0.0 if there are no true 1s.</p>',
         '''
def tpr(y_true, y_pred):
    # your code here
    pass
''', [('tpr([1, 1, 0, 1], [1, 0, 1, 1])', 0.67), ('tpr([0, 0], [1, 1])', 0.0), ('tpr([1, 1], [1, 1])', 1.0)],
         '''
def tpr(y_true, y_pred):
    pos = [p for t, p in zip(y_true, y_pred) if t == 1]
    if not pos:
        return 0.0
    return round(sum(pos) / len(pos), 2)
''', 'Keep predictions where the truth is 1.', '<p>Compute it for each group and compare.</p>')

K.must('Real harm', 'Amazon recruiting (Reuters 2018), Gender Shades (2018), COMPAS (ProPublica 2016), US health algorithm (Science 2019).')
K.must('Sources', 'Historical, representation, measurement, aggregation, evaluation, deployment bias. Dropping a column leaves proxies.')
K.must('Metrics', 'Impact ratio with the four fifths rule (1978), equal opportunity (TPR), equalised odds, calibration.')
K.must('Trade off', 'With different base rates, calibration and equal error rates cannot both hold. Choose from the harm and document it.')
K.must('Fix and law', 'Reweighing, constraints, thresholds, audits (Fairlearn, AIF360). NYC LL 144 (July 2023), EU AI Act Article 10.')

T = K.topic(
    slug='as-fair', topic='as-fair', step=(1, 'Fair, explainable and documented', 'as-r1', 'Measuring and reducing bias, explaining decisions, and writing down how models were built.', 'Responsible AI in practice'),
    title='Fairness and bias: measuring and reducing unfair outcomes', short='Fairness and bias', badge='1.1', minutes=50,
    lead='Real cases of biased AI, where bias comes from, how to measure it with impact ratios and true positive rates, why fairness metrics conflict, and how to reduce bias in data, training and decisions.',
    desc='AI fairness, bias, discrimination, demographic parity, four fifths rule, impact ratio, equal opportunity, equalised odds, COMPAS, Gender Shades, Amazon recruiting, NYC Local Law 144, Fairlearn, AIF360, reweighing, EU AI Act Article 10',
    summary='Measure bias per group with impact ratios and TPR, pick metrics from the harm, and reduce it.',
    keywords=['fairness', 'bias', 'four fifths rule', 'equal opportunity'],
    recap='<p>Count outcomes for every group, ask which mistake hurts most, fix the data or the decision, and keep checking after launch.</p>',
    added='2026-12-03')
