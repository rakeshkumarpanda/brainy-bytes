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
<h3>The door that is too heavy</h3>
<p>A new town hall has a beautiful heavy door. Most people push it open without thinking about it. An old man with a stick stands in front of it and cannot get in. Nobody wanted to lock him out. The architect was thirty, strong, and had tried out the door himself. It worked splendidly.</p>
<p>Unfairness with AI is usually like this door. Hardly anybody sits down and decides to put women or dark-skinned people at a disadvantage. The people who built it tried it out themselves, and with them it worked.</p>
{wwh('Bias is a systematic difference in how a model treats groups of people. Fairness is the work of measuring that difference and reducing it to an acceptable, justified level.',
     'Unfair models harm real people at scale, break equality and anti discrimination laws, and destroy trust in the organisation that uses them.',
     'Find where bias enters, measure it with the right fairness metric for the decision, fix it at the data, the model or the threshold, and keep watching after launch.')}
<h3>Three doors from real life</h3>
<p>In 2018 a researcher, Joy Buolamwini, examined commercial programs that recognise the gender in a photograph. For men with light skin they were wrong in less than 1 of 100 cases. For women with dark skin it was up to 35. The manufacturers had stated high accuracies, and these were even correct, on their own test pictures. On those there were mostly light-skinned men.</p>
<p>In 2019 a study in the journal Science looked at a program with which hospitals in the United States chose who should receive additional care. It did not ask who was ill. It asked who had caused high costs in the past, since this number was at hand. But for the same illness less money had been spent on Black patients. So the program took them to be healthier. They had to be considerably sicker in order to reach the same score.</p>
<p>And Amazon&rsquo;s program for applications you know from the first chapter.</p>
<p>Three cases, and in none of them did a line of the code say &ldquo;treat these people worse&rdquo;. In the first the examples were missing, in the second the wrong thing was measured, and in the third the past was unfair.</p>
{risk('A biased model repeats past unfairness thousands of times a day, quietly, and with an air of objectivity. People may not even know a model judged them, so they cannot complain.')}
<h3>Why a machine makes it worse</h3>
<p>An unfair official is unfair to forty people a week, and one can complain about them. A program does it 40,000 times, always in the same way, and people say &ldquo;the computer calculated it&rdquo;. That sounds like mathematics, and nobody argues with mathematics. This is precisely why the rest of the chapter is about how to argue with it.</p>
''', kw=['fairness', 'bias', 'discrimination', 'Amazon recruiting', 'Gender Shades', 'health algorithm', 'protected attributes'])

K.lesson('where', 'Where bias comes from', f'''
<h3>Looking for the leak</h3>
<p>If there is water on the kitchen floor, you do not only mop. You look for where it comes from. The pipe, the washing machine, the window? With bias there are six usual places.</p>
{table(['Source', 'Plain meaning', 'Everyday example'], [
    ['Historical', 'The past was unfair', 'Old hiring data with few women in tech roles'],
    ['Representation', 'Some groups barely in the data', 'Face photos mostly of lighter skinned men'],
    ['Measurement', 'A poor stand in for the real goal', 'Medical spending used for medical need'],
    ['Aggregation', 'One model for groups that differ', 'One blood sugar model for all ethnic groups'],
    ['Evaluation', 'Test set misses people', 'Speech model tested only on one accent'],
    ['Deployment', 'Used where it does not fit', 'A city model reused in villages']])}
<p>Let us go through one example with all six, a program that estimates how long a patient has to wait.</p>
<p>Historical: in the past patients who spoke loudly were called in sooner. The data have learned this. Representation: at night hardly any data were recorded, so it knows little about people who come at night. Measurement: it uses &ldquo;time until the first note in the file&rdquo; as a sign of &ldquo;time until help&rdquo;, and some doctors write only later. Aggregation: children and adults were thrown together, although with them everything runs differently. Evaluation: it was tested on weekdays. Deployment: now it is being used in a small village clinic, although it learned in a hospital with 900 beds.</p>
<p>You see that six different things are going wrong, and each one needs a different remedy. More data help with the second and not at all with the third.</p>
{note('Removing the protected column, such as gender, does not remove bias. Other columns like name, college or postcode can act as proxies and carry the same signal.', 'warn')}
<h3>The column that is still there</h3>
<p>This warning goes against intuition, so here it is with an example. You delete the column &ldquo;gender&rdquo;. The program does not know who is a woman. But it sees &ldquo;sports club: netball&rdquo;, &ldquo;three years&rsquo; break at the age of 31&rdquo; and &ldquo;first name: six letters, ends with a&rdquo;. It does not need the column. It puts it together again from the rest.</p>
<p>There is something even more unpleasant about it: now you can no longer check whether you are unfair, since you have thrown away the information that you would need for checking. &ldquo;We do not look at gender at all&rdquo; sounds fair, and it often only means that nobody has looked. It is better to keep the information separately, well protected, and to use it only for checking.</p>
''', kw=['historical bias', 'representation bias', 'measurement bias', 'proxy variables', 'aggregation bias', 'evaluation bias', 'deployment bias'])

K.lesson('measure', 'How to measure fairness', f'''
<h3>Two baskets of apples</h3>
<p>How can one see that something is unfair? One counts, for each group separately. Two groups have applied, A and B, 100 people from each. From A 30 were invited, from B 18.</p>
{fx('Impact ratio', 'impact ratio = ' + frac('selection rate of the lower group', 'selection rate of the highest group'), 'Below 0.8 fails the four fifths rule and needs a closer look.', key=True)}
{run('rates')}
<p>The selection rate of A is 0.30, that of B 0.18. The ratio is 0.18 ÷ 0.30 = 0.6. In the United States there has been a rule of thumb since 1978: if the lower rate is less than four fifths of the higher one, meaning less than 0.8, then one has to look more closely. 0.6 is clearly below it. The program says False.</p>
<p>This is not yet a proof of unfairness. Perhaps there is a good reason. But now it is up to the company to name it. The number turns a feeling into a question that somebody has to answer.</p>
<h3>But what if the groups really are different</h3>
<p>At this point somebody always raises an objection, and it is justified: &ldquo;Perhaps in A more people were suitable.&rdquo; So we do not look at all of them any more. We look only at those who were really suitable, and ask how many of these were found.</p>
{fx('Equal opportunity gap', 'gap = TPR<sub>A</sub> &minus; TPR<sub>B</sub>', 'TPR is the share of truly qualified people the model picks. Near 0 is fair by this measure.')}
{run('eqopp')}
<p>In A 67 per cent of the suitable people were recognised, in B 33 per cent. The gap is 0.33. This means: if you are suitable and belong to B, then you have only half the chance. No difference in ability can explain this, since we are comparing only suitable people with suitable people. This measure is called equal opportunity.</p>
{viz('asfair')}
<p>In the animation you can see both measures at work. Every dot is a person, filled ones are suitable. In both groups half of them are. But the scores of group B lie a little lower for the same ability. With the same limit of 55 for both the program takes 11 of 20 from A and 6 of 20 from B. The ratio is 0.55. Of the suitable people it finds 90 per cent in A and 60 in B.</p>
<p>&ldquo;The same limit for everybody&rdquo; sounded fair. Here you can see that it is not enough if the measuring tape itself is shorter for one group. Now set the limit for B to 45 and play it again. After that ask yourself the harder question: may one do that? In some countries and situations different limits are forbidden. This is why the last step of the animation says that you should look for the cause and take legal advice before you change anything.</p>
<h3>Counting it yourself</h3>
<p>Take a sheet of paper and draw a small table for each group with four fields. Let us do it for a summer job for which 40 young people applied, 20 from the village and 20 from the town.</p>
<p>From the village 10 were suitable. 5 of these were taken, and 5 were overlooked. Of the 10 unsuitable ones 1 was taken. So 6 of 20 were taken, that is 0.30. Of the suitable ones 5 of 10, so 0.50.</p>
<p>From the town 10 were suitable as well. 8 of these were taken. Of the 10 unsuitable ones 4 were taken. So 12 of 20, that is 0.60. Of the suitable ones 8 of 10, so 0.80.</p>
<p>Ratio of the selection: 0.30 ÷ 0.60 = 0.5. Gap among the suitable ones: 0.80 − 0.50 = 0.30. And there is a third number that is often left out, the wrongly taken ones: 1 of 10 against 4 of 10. So the town is given the benefit of the doubt more often. All three numbers tell the same story here. That is not always the case.</p>
<p>Now be careful with small numbers. If two more young people from the village had been taken, the ratio would already be 0.67. With 20 in a group chance plays a large part. For a judgement that is to have consequences you want at least a few hundred for each group. And if a group is so small that you cannot measure it, then that is the finding: about these people we know nothing.</p>
''', kw=['demographic parity', 'four fifths rule', 'impact ratio', 'adverse impact', 'equal opportunity', 'equalised odds', 'true positive rate', 'NYC Local Law 144'])

K.lesson('tradeoff', 'Why you cannot have every fairness at once', f'''
<h3>Both were right</h3>
<p>In 2016 journalists examined the program COMPAS and said: it is unfair. Among people who did not offend again, 45 per cent of the Black defendants had been given a high score, and only 23 per cent of the white ones. The company said: it is fair. Among those with a high score about the same proportion in both groups really did offend again.</p>
<p>They argued for months. Then mathematicians sat down and proved something surprising. Both had calculated correctly. And it is impossible to fulfil both demands at the same time if the groups differ in how often something occurs.</p>
<h3>Checking it with small numbers</h3>
<p>This can be understood with a pencil. Suppose that in group A 50 of 100 people offend again according to the records, in group B 20 of 100. A program gives &ldquo;high&rdquo; to some of them. It should be equally reliable in both groups: of those with &ldquo;high&rdquo;, 80 per cent should really offend again.</p>
<p>In A it finds 40 of the 50. So that 40 are 80 per cent, it must give &ldquo;high&rdquo; to 50 people in all. 10 of them are innocent, out of 50 innocent ones: 20 per cent wrongly suspected. In B it finds 16 of the 20, likewise 80 per cent. So it gives &ldquo;high&rdquo; to 20 people. 4 are innocent, out of 80: 5 per cent.</p>
<p>The score means the same in both groups. It finds the same share. And still an innocent person from A is wrongly suspected four times as often as one from B. There is no mistake in this. It follows from the 50 and the 20. If you want to make the 20 and the 5 per cent equal, then something else has to become unequal.</p>
<p>And now the thought that goes beyond the mathematics: where do the 50 and the 20 come from? &ldquo;According to the records&rdquo; does not mean that A really offends more often. Perhaps the police simply look more often there.</p>
{versus('Picking a fairness metric', ['Decision', 'Main worry', 'Metric to lead with'], [
    ['Job shortlist', 'Qualified people from a group are missed', 'Equal opportunity, impact ratio'],
    ['Loan approval', 'Scores mean different things for different groups', 'Calibration by group, plus error rates'],
    ['Fraud alerts', 'Innocent people from one group are flagged more', 'Equal false positive rates'],
    ['Medical screening', 'Sick people from a group are missed', 'Equal true positive rates']],
    'Choose the metric from the harm, write the reason down, and report more than one number.')}
<p>So there is no button marked &ldquo;fair&rdquo;. You have to decide which mistake is worse. With a search for the seriously ill it is worse to overlook somebody. With the suspicion of fraud it is worse to suspect an innocent person. Decide this before measuring, together with people whom it concerns, and write down why.</p>
''', kw=['COMPAS', 'ProPublica', 'impossibility', 'calibration', 'base rates', 'trade offs'])

K.lesson('fix', 'How to reduce bias', f'''
<h3>Three places for the plaster</h3>
<p>You have measured it, and there is a gap. You can do something about it before learning, during learning, or afterwards.</p>
<p>Before learning is usually best: collect more examples of those who are missing, correct wrong labels. Or give the existing examples different weights.</p>
{run('reweigh')}
<p>Let us calculate one of these weights. There are 60 people in group A, 40 in B. 50 in all received a yes. If group and answer had nothing to do with one another, then 60 × 50 ÷ 100 = 30 people from A would have a yes. In truth it is 40. So each of them counts a little less: 30 ÷ 40 = 0.75. From B it would have to be 40 × 50 ÷ 100 = 20, and there are only 10. So each of these counts double: 2.0. In this way the program learns from a world in which both groups are treated alike, without a single record having been falsified.</p>
<p>During learning you can add a penalty: whoever makes a large difference between the groups gets minus points. And afterwards you can adjust the limits or send borderline cases to people.</p>
{setup('Fairness checks with Fairlearn', [
    ['Install', '<code>pip install fairlearn scikit-learn</code> New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Measure', 'Use <code>MetricFrame</code> with your metric, true labels, predictions and the sensitive feature to see each group’s numbers.'],
    ['Compare', 'Read <code>.by_group</code> and <code>.difference()</code> to find the gap.'],
    ['Mitigate', 'Try <code>ThresholdOptimizer</code> or <code>ExponentiatedGradient</code> and compare accuracy and gaps.'],
    ['Alternative', 'IBM’s AIF360 toolkit offers similar metrics and reweighing.']])}
<h3>What the fix may cost</h3>
<p>In most cases the overall accuracy falls slightly. &ldquo;From 91 to 90 per cent&rdquo;, and somebody will say that fairness makes the model worse. Ask in return: 91 per cent measured by what? If the old decisions were unfair, then &ldquo;accurate&rdquo; means that the program imitates the unfairness well. In the Amazon example a perfectly accurate model would have been perfectly unfair.</p>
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
<p>And do not stop after the launch. People change, the town changes, and a model that was balanced in spring can have a gap in autumn. The same measurement belongs in the calendar, every quarter, with a name beside it.</p>
<h3>People who belong to two groups</h3>
<p>A company checks its selection. Men and women: balanced. Older and younger: balanced. Everybody is satisfied. Then somebody looks at older women, and they are taken only half as often as all the others.</p>
<p>How is that possible? The younger women did a little better than average, the older men as well, and so everything balanced out in the two large tables. The people at the crossing had vanished. For this there is a word, intersectionality, and the investigation of the face programs in the first lesson was so important precisely because it looked at the crossing: not &ldquo;women&rdquo; and not &ldquo;dark skin&rdquo; but both together.</p>
<p>So do not test only the single groups. Make a list of the most important combinations. With three characteristics of two values each there are already 8, with five there are 32. You cannot look after all of them by hand, but a program can go through them and show you the five worst ones. Look at these.</p>
''', kw=['reweighing', 'fairness constraints', 'threshold adjustment', 'Fairlearn', 'AIF360', 'EU AI Act Article 10', 'bias audit'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>AI can be unfair to groups of people, and it can learn this from old data.</p>',
    '<p>Selection rates, the four fifths rule, true positive rates by group.</p>',
    '<p>Bias sources, metric choice, Fairlearn, reweighing, audits, monitoring.</p>',
    '<p>Impossibility results, intersectional fairness, causal fairness, community involvement.</p>')}
{grow('Spot unfair outcomes.', 'Measure and fix gaps.', 'Run fairness programs.')}
{deep('intersectional fairness', '<p>A model can look fair for women overall and for darker skinned people overall, yet be very unfair for darker skinned women. Gender Shades showed exactly this. Always check combinations of groups where you have enough data.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;A computer has no prejudices.&rdquo; It has no opinions, that is right. But it has a memory, and this consists of our decisions. If you let a parrot grow up in a family that swears, it will swear. It is not wicked. It is a good listener.</p>
''', kw=['beginner', 'expert', 'intersectional'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take two groups with 100 people each and invent selection numbers. Calculate the ratio and decide whether it is over 0.8. Then explain to somebody why that alone does not decide whether it was fair. In these two sentences lies the whole chapter.</p>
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
