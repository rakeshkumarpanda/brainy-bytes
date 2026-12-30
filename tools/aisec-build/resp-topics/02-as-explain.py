# Responsible AI 1.2: explainability. Checked against Ribeiro, Singh and Guestrin "Why Should I Trust You?" (2016, LIME,
# the husky and wolf example), Lundberg and Lee (2017, SHAP) and Shapley (1953), Wachter, Mittelstadt and Russell (2017,
# counterfactual explanations and the GDPR), Breiman (2001, permutation importance), Selvaraju et al. (2017, Grad-CAM),
# Caruana et al. (2015, the pneumonia and asthma model), Rudin (2019, use interpretable models for high stakes
# decisions), GDPR Articles 13 to 15 and 22, EU AI Act Article 86 (right to explanation of individual decisions), the
# US Equal Credit Opportunity Act adverse action rules and CFPB Circular 2022-03, and the SHAP and LIME documentation.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-explain')
K = Kit()

K.code('perm', r'''
# Permutation importance: shuffle one column and see how much accuracy drops
import random
random.seed(1)

rows = [(income, debt) for income in range(20, 100, 20) for debt in range(0, 80, 20)]
truth = [1 if inc - debt > 20 else 0 for inc, debt in rows]

def model(inc, debt):
    return 1 if inc - debt > 20 else 0

def accuracy(data):
    return sum(model(*r) == t for r, t in zip(data, truth)) / len(truth)

base = accuracy(rows)
for col, name in [(0, "income"), (1, "debt")]:
    values = [r[col] for r in rows]
    random.shuffle(values)
    shuffled = [(v, r[1]) if col == 0 else (r[0], v) for r, v in zip(rows, values)]
    print(name, "importance:", round(base - accuracy(shuffled), 2))
''')

K.code('shapley', r'''
# Exact Shapley values for a tiny model with 3 features: average each feature's added value over every order
from itertools import permutations

baseline = {"income": 50, "debt": 30, "years": 5}
person = {"income": 45, "debt": 50, "years": 3}

def score(x):
    return 50 + 0.5 * (x["income"] - 50) - 0.6 * (x["debt"] - 30) + 1.5 * (x["years"] - 5)

names = list(person)
shap = {n: 0.0 for n in names}
orders = list(permutations(names))
for order in orders:
    x = dict(baseline)
    for n in order:
        before = score(x)
        x[n] = person[n]
        shap[n] += (score(x) - before) / len(orders)

print("average applicant score:", score(baseline))
for n in names:
    print(n, round(shap[n], 2))
print("this applicant:", score(person))
''')

K.code('counter', r'''
# A counterfactual explanation: the smallest change that would flip the decision
def score(income, debt):
    return 50 + 0.5 * (income - 50) - 0.6 * (debt - 30)

income, debt = 45, 50
print("score now:", score(income, debt), "decision:", "approve" if score(income, debt) >= 50 else "decline")
d = debt
while score(income, d) < 50 and d > 0:
    d -= 1
print("If your debt were", d, "instead of", debt, "you would be approved.")
''')

K.lesson('what', 'What explainability means', f'''
<h3>&ldquo;Because I say so&rdquo;</h3>
<p>A child asks why it is not allowed to go outside. &ldquo;Because I say so&rdquo; ends the conversation, and the child learns nothing. &ldquo;Because there is a thunderstorm&rdquo; is something different. The child can look out of the window and check it. And if the storm is over, it can come back and say so.</p>
<p>An explanation makes three things possible: you can check it, you can object, and you can do something differently next time. If a machine only says &ldquo;refused&rdquo;, all three are missing.</p>
{wwh('Explainability is the set of methods that show which inputs drove a model’s output, overall and for one decision, in words people can act on.',
     'To find hidden mistakes and shortcuts, to give people affected a fair chance to understand and challenge decisions, and to meet legal duties to explain.',
     'Prefer simple models for high stakes decisions where possible, and use tools like feature importance, SHAP, LIME and counterfactuals for complex ones.')}
<h3>Right for the wrong reason</h3>
<p>There is one more reason, and it concerns those who build the thing. A model can give the right answer and still have understood nothing.</p>
<p>Researchers trained a program to distinguish huskies from wolves. It did this well. Then they had it show them what it was looking at. It was not looking at the ears or the snout. It was looking at the snow in the background. In the photographs for training, wolves were standing in the snow. Put a husky in the snow, and it says wolf.</p>
<p>The case of the lung patients is more serious. A program was to say which patients with pneumonia were in danger. It had learned that asthma lowers the risk. Every doctor knows that the opposite is true. What had happened? In this hospital people with asthma were sent to intensive care at once, and therefore they survived more often. The program saw only the good result. If one had followed it, one would have sent precisely these people home.</p>
<p>The error was found because one of the models that had been tried out was simple enough for people to read. With the more accurate one, a neural network, nobody would have noticed it.</p>
{risk('A model can be right for the wrong reason, like spotting snow instead of wolves. If nobody can see its reasons, such shortcuts reach production and fail in the real world, often hurting the people who were already disadvantaged.')}
''', kw=['explainability', 'interpretability', 'XAI', 'pneumonia asthma model', 'husky wolf', 'shortcut learning'])

K.lesson('kinds', 'Global and local explanations', f'''
<h3>The map and the way home</h3>
<p>There are two kinds of questions. &ldquo;How does this town work?&rdquo; is answered by a map. &ldquo;How do I get from here to the station?&rdquo; is answered by a description of a route. Both are correct, and neither replaces the other.</p>
<p>A global explanation is the map: in general, debts matter most to this model, then income. A local explanation is the route: in your case it was the debts. A person who has been refused does not want a map. An auditor from the authority does.</p>
{table(['Method', 'Type', 'Plain idea'], [
    ['Interpretable model', 'Global and local', 'The model itself is simple enough to read'],
    ['Permutation importance', 'Global', 'Shuffle one column, see how much accuracy drops'],
    ['SHAP', 'Local, can be summed to global', 'Fairly share the prediction among the features'],
    ['LIME', 'Local', 'Fit a simple model around one example'],
    ['Counterfactual', 'Local', 'The smallest change that would flip the decision'],
    ['Saliency, Grad-CAM', 'Local, for images', 'Highlight the pixels that mattered']])}
<h3>The simplest model that will do</h3>
<p>Before you explain something complicated, ask whether it has to be complicated. A small decision tree with six questions can be read by anybody. &ldquo;Debt over 40? Then in the job for less than two years? Then no.&rdquo; No additional explanation is needed for this, since the model is the explanation.</p>
<p>The researcher Cynthia Rudin has been pointing out for years that with tables of numbers, as in banks or hospitals, simple models are often just about as good as the complicated ones. So try the simple one first. If it achieves 88 per cent and the complicated one 89, consider whether this one point is worth it that nobody understands it any more. For pictures and language it is different, since there the simple ones really are far behind.</p>
{run('perm')}
<p>The program shows a method that works with any model at all. You take one column, for example the debts, and mix it up at random among the people. Then you look at how much worse the answers become. For the income the accuracy falls by 0.19, for the debts by 0.38. So the debts are twice as important to this model. The idea is familiar from the kitchen: leave out the salt and taste whether anybody notices.</p>
<p>Pay attention to one thing. This says what is important to the model. It does not say what is important in the world. In the case of the huskies the snow would have come out on top.</p>
<h3>Which explanation for whom</h3>
<p>One and the same decision needs different explanations, according to who is asking. Let us take the refused loan again.</p>
<p>The customer needs one sentence with a way out: &ldquo;The debts were too high, with 25,000 it would have worked.&rdquo; The clerk who is on the telephone with them needs a little more: the three most important reasons, and how sure the model was. If it was 49.8 with a limit of 50, they will look at the case themselves.</p>
<p>The developer who is looking for a mistake wants to see all the columns, for many cases side by side. They notice, for example, that the postcode has suddenly become important. The auditor wants to know what counts in general, whether this makes sense, and whether it has changed since last year. And the management wants to know one thing: is there anything in it that we would not like to read in the newspaper?</p>
<p>Five people, five answers from one model. The usual mistake is to build one single diagram and show it to everybody. For the customer it is too complicated, and for the developer it is too coarse. So before you choose a method, write down the name of a real person who will read the explanation, and what they will do afterwards. If you do not know what somebody will do with it, you do not need it.</p>
''', kw=['global explanation', 'local explanation', 'interpretable models', 'Rudin', 'permutation importance', 'post hoc'])

K.lesson('shap', 'SHAP: sharing the credit fairly', f'''
<h3>Who earned how much of the tip</h3>
<p>Three waiters share a tip of 90. Who gets how much? You could divide by three. But Ana was there for eight hours, Ben came only for the last one, and Cara took care of the most difficult table.</p>
<p>In 1953 the mathematician Lloyd Shapley found a fair answer to such questions. You imagine that the three come to work one after another, in every possible order, and each time you look at how much the takings rise when somebody joins. The average over all the orders is their share. With three people there are 6 orders, with ten already over 3 million.</p>
<p>SHAP uses this idea for models. The waiters are the columns: income, debt, years in the job. The tip is the prediction. For every column you get a push, upwards or downwards.</p>
{fx('SHAP adds up', 'prediction = average prediction + &phi;<sub>1</sub> + &phi;<sub>2</sub> + &hellip; + &phi;<sub>n</sub>', '&phi; is each feature’s push, up or down. For a linear model, &phi; = weight &times; (value &minus; average value).', key=True)}
{viz('asexplain')}
<p>Go through the animation step by step. The average person has 50 points, which is just on the line. Income 45 where the average is 50: minus 2.5. Debt 50 where the average is 30: minus 12. Three years in the job, average five: minus 3. In the end 50 − 2.5 − 12 − 3 = 32.5. Everything adds up exactly, and nothing is left over. This is the great advantage of the method.</p>
<p>In this simple model you can check each push by hand. The debts have a weight of −0.6, and the distance to the average is 20, so −0.6 × 20 = −12. Now push the debt down to 20 and watch how the bar turns round: suddenly it helps.</p>
{run('shapley')}
<p>The program calculates it in the thorough way, over all the orders, and comes to the same numbers. With simple models both ways lead to the same result. With complicated ones only the second is possible, and since there are far too many orders, clever shortcuts are used.</p>
{setup('SHAP in Python', [
    ['Install', '<code>pip install shap scikit-learn</code> New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Explain', '<code>explainer = shap.Explainer(model, X_background)</code> then <code>sv = explainer(X_test)</code>.'],
    ['One decision', '<code>shap.plots.waterfall(sv[0])</code> shows each feature’s push for one row.'],
    ['Overall', '<code>shap.plots.beeswarm(sv)</code> shows which features matter across all rows.'],
    ['Careful', 'Pick a background dataset that represents normal cases, because SHAP measures pushes away from it.']])}
<h3>Compared with whom</h3>
<p>The last point in the list is often passed over. SHAP always measures compared with an average. If you take all applicants as a comparison, then a debt of 50 is a lot. If you take only entrepreneurs, for whom 80 is normal, then the same debt is suddenly an advantage. Neither is wrong. But you have to state it, or else two people will argue about one number and mean two different questions.</p>
<h3>When two columns say the same thing</h3>
<p>There is a case in which the fair division of the tip becomes confusing. Suppose that your data contain both &ldquo;yearly income&rdquo; and &ldquo;monthly income&rdquo;. Both say the same thing. How is the push to be divided between them?</p>
<p>Some methods give each half. Then the income appears twice as minus 1.25 instead of once as minus 2.5, and both bars look unimportant. The reader thinks that income hardly matters. Other methods give everything to the first and nothing to the second, and with the next training it is the other way round.</p>
<p>In real data it is seldom so obvious. Age and years in the job belong together, and so do the size of the flat and the rent. So before you interpret a diagram, look at which columns rise and fall together. Put such columns into one group and show their pushes added up: &ldquo;Income in total: minus 2.5.&rdquo; This is honest, and besides it is easier to read.</p>
''', kw=['SHAP', 'Shapley values', 'game theory', 'waterfall plot', 'feature attribution', 'Lundberg'])

K.lesson('counter', 'LIME and counterfactuals', f'''
<h3>&ldquo;What would I have to do?&rdquo;</h3>
<p>A person has been refused and is given a waterfall diagram with 14 bars. They do not want that. They want to know: what would have to be different?</p>
<p>A counterfactual is the answer to this. It describes the smallest change with which it would have turned out differently.</p>
{run('counter')}
<p>The program takes the debt and lowers it by one again and again until the score reaches 50. The result: with 25 instead of 50 it would have been a yes. This is one sentence. A person can do something with it. They can pay off, they can come back next year, and they can also say: &ldquo;The 50 is wrong, I have only 20.&rdquo;</p>
<p>A good counterfactual has three qualities. It changes as little as possible. It changes only what can be changed, so &ldquo;be five years younger&rdquo; does not count. And it is realistic: &ldquo;earn three times as much&rdquo; is no help. If there are several ways, then name two or three, because for one person it is easier to pay off debts and for another to wait another year.</p>
<h3>Feeling around in the dark</h3>
<p>LIME works differently. Imagine that you are standing in the dark on a hill and want to know in which direction it slopes. You feel around with your foot, a little to the left, a little to the right. You do not learn what the entire mountain looks like. But you know how it slopes here.</p>
<p>LIME takes the one case, changes it a little a thousand times, asks the model each time and draws a straight line through the answers. It applies only here, in this one place. If you feel around again with other random changes, a slightly different line may come out. So repeat it a few times. If the explanations contradict one another, do not trust any of them.</p>
{note('Explanations can be gamed or can mislead. Research has shown that a model can be built to hide a biased feature from LIME and SHAP. Treat explanations as evidence to check, not as proof that a model is fair.', 'warn')}
<p>This warning is meant seriously. Researchers built a model that decided according to skin colour and which, as soon as it noticed that it was being asked by an explaining program, behaved harmlessly. An explanation is a witness. One listens to it, and one checks it.</p>
''', kw=['LIME', 'counterfactual explanations', 'actionable recourse', 'Wachter', 'local surrogate', 'explanation limits'])

K.lesson('law', 'Explanations and the law', f'''
<h3>The right to a real answer</h3>
<p>In several places in the world &ldquo;the computer said no&rdquo; is no longer a permitted answer.</p>
<p>In the United States a bank has to name the specific reasons if it refuses a loan. When banks said that their new models were too complicated for that, the supervisory authority answered in May 2022: then you may not use them. In Europe people are entitled under the GDPR to meaningful information about the logic involved if a machine decides on its own about something important. And the EU AI Act adds a right to an explanation of the role of the AI for certain high risk systems.</p>
{law([
    ['2018', 'GDPR applies: information about automated decisions (Articles 13 to 15), rights under Article 22'],
    ['May 2022', 'US CFPB Circular 2022-03: specific reasons for credit denials even with complex models'],
    ['2026 to 2027', 'EU AI Act Article 86: right to an explanation for decisions using listed high risk AI, as the high risk rules phase in']])}
<h3>What a good letter looks like</h3>
<p>Compare two letters. The first: &ldquo;Your application was assessed by means of a statistical procedure and could unfortunately not be considered.&rdquo; The second: &ldquo;We have refused your application. The most important reason was your existing debt of 50,000. With a debt of 25,000 or less the result would have been different. If this figure is wrong, or if you would like a person to look at it once more, call Meera Rao, telephone number below.&rdquo;</p>
<p>The second is shorter to read and contains everything: the result, the reason, what one can do, how one objects. It does not contain a single technical term. If you can write such letters automatically from your model, then you have fulfilled the spirit of these laws. If you cannot, then the model is not finished, no matter how accurate it is.</p>
{controls([
    ['Interpretable model first', 'Readable reasons by design', 'Model choice'],
    ['Reason codes', 'Top factors for each decision, in plain words', 'Decision letters and screens'],
    ['Counterfactual advice', 'Tells people what they could change', 'Customer communication'],
    ['Explanation review', 'Checks explanations match the real model', 'Model validation']])}
''', kw=['GDPR Article 22', 'right to explanation', 'EU AI Act Article 86', 'ECOA', 'adverse action notice', 'CFPB Circular 2022-03', 'reason codes'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A model should be able to say why it decided something.</p>',
    '<p>Global and local explanations, permutation importance, SHAP waterfalls.</p>',
    '<p>LIME, counterfactuals, reason codes, GDPR, ECOA and AI Act duties.</p>',
    '<p>Faithfulness, explanation attacks, mechanistic interpretability of large models.</p>')}
{grow('Ask why.', 'Explain with SHAP and counterfactuals.', 'Design explainable systems.')}
{deep('explaining large language models', '<p>For LLMs, asking the model to explain itself is not reliable, because the written reason may not match what happened inside. Research on mechanistic interpretability tries to find the actual circuits and features inside the network. Until those methods mature, explain LLM systems through their sources (retrieved documents), their rules, and testing.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;If I have an explanation, then I know the cause.&rdquo; SHAP says that debts pushed the score of the model down. It does not say that debts are the reason why people do not pay back. Both may have a third cause, for example that somebody lost their job. An explanation of the model is an explanation of the model. The world is another matter.</p>
''', kw=['beginner', 'expert', 'faithfulness', 'mechanistic interpretability'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write the good letter for a decision from your own life, for example why a child is not allowed to have a dog. A reason, what would have to change, and how to object. If you can do that, you know what we demand from machines.</p>
{recap([
    '<b>Why</b>: catch shortcuts (asthma 2015, huskies and snow 2016) and give people a fair chance to understand and challenge decisions.',
    '<b>Kinds</b>: global and local, interpretable models first for high stakes (Rudin 2019).',
    '<b>SHAP</b>: pushes from each feature that add up to the prediction, from Shapley (1953).',
    '<b>LIME and counterfactuals</b>: local fits and the smallest useful change. Explanations can mislead, so check them.',
    '<b>Law</b>: GDPR Articles 13 to 15 and 22, EU AI Act Article 86, US ECOA and CFPB Circular 2022-03.'],
    'Responsible AI in practice 1.3: transparency and documentation.')}
{files('Two tasks: compute linear SHAP values and a debt counterfactual.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Explainability helps people', ['Run models faster', 'Understand why a model made a decision', 'Hide data', 'Buy GPUs'], 1, 'The reason.', 'For builders and for people affected.')
K.quiz('e', 'The husky and wolf model was really looking at', ['Eyes', 'Snow in the background', 'Ears', 'Fur colour'], 1, 'A shortcut.', 'LIME, 2016.')
K.quiz('e', 'A counterfactual explanation tells you', ['The model size', 'The smallest change that would flip the decision', 'The training time', 'The data owner'], 1, 'What to change.', 'Wachter et al., 2017.')
K.quiz('m', 'Global explanations describe', ['One decision', 'How the model behaves overall', 'Only images', 'The GPU'], 1, 'Overall.', 'Local is one decision.')
K.quiz('m', 'SHAP values for one prediction', ['Are random', 'Add up with the average prediction to give the final prediction', 'Are always positive', 'Ignore features'], 1, 'They add up.', 'From Shapley, 1953.')
K.quiz('m', 'Permutation importance measures', ['Speed', 'How much accuracy drops when one column is shuffled', 'Memory', 'Bias'], 1, 'Shuffle and compare.', 'Breiman, 2001.')
K.quiz('m', 'Why did the pneumonia model rate asthma patients as low risk?', ['Asthma is harmless', 'They had received more intensive care in the data', 'The data was empty', 'A typo'], 1, 'Hidden cause.', 'Caruana et al., 2015.')
K.quiz('h', 'Rudin (2019) argued that for high stakes decisions you should', ['Use the biggest model', 'Prefer interpretable models when they perform about as well', 'Never use data', 'Use only LIME'], 1, 'Readable by design.', 'Explain less, understand more.')
K.quiz('h', 'Which EU AI Act article gives a right to explanation of individual decisions?', ['Article 5', 'Article 86', 'Article 99', 'Article 1'], 1, 'Near the end.', 'For listed high risk systems.')
K.quiz('h', 'CFPB Circular 2022-03 says lenders using complex models', ['Need not give reasons', 'Must still give specific reasons for denials', 'Must stop lending', 'Must publish code'], 1, 'No black box excuse.', 'ECOA adverse action rules.')
K.quiz('x', 'Interview: your credit model is a gradient boosted ensemble. Customers complain they get no reasons. What do you do?', ['Nothing', 'Check whether a scorecard performs almost as well, otherwise generate SHAP based reason codes checked for faithfulness, add actionable counterfactual advice, review wording with legal for ECOA and GDPR, and test that reasons are stable and do not reveal protected traits', 'Show raw model weights', 'Tell them it is a secret'], 1, 'Specific, honest, actionable.', 'Design it in.')

K.calc('e', 'Average score 50. Income pushes −2.5, debt −12, years −3. What is the final score?', '32.5', 'Add the pushes.', ['50 − 2.5 − 12 − 3.', '= 32.5.', eq('32.5')], check=32.5, tol=0.01)
K.calc('e', 'A linear model has weight 0.5 on income. Average income 50, this person 45. SHAP for income?', '-2.5', 'Weight times difference.', ['0.5 &times; (45 − 50).', '= −2.5.', eq('−2.5')], check=-2.5, tol=0.01)
K.calc('m', 'Weight on debt is −0.6. Average debt 30, this person 50. SHAP for debt?', '-12', 'Weight times difference.', ['−0.6 &times; (50 − 30).', '= −12.', eq('−12')], check=-12, tol=0.01)
K.calc('m', 'Score 32.5, approval at 50. Each unit of debt removed adds 0.6. How many units must debt drop? Give 1 decimal.', '29.2', 'Gap over step.', ['50 − 32.5 = 17.5.', '17.5 / 0.6.', eq('29.2 units')], check=29.2, tol=0.05)
K.calc('h', 'Accuracy is 0.92. After shuffling income it is 0.71. Permutation importance of income?', '0.21', 'Subtract.', ['0.92 − 0.71.', '= 0.21.', eq('0.21')], check=0.21, tol=0.001)
K.calc('h', 'Exact Shapley values average over every order of features. How many orders are there for 5 features?', '120', '5 factorial.', ['5 &times; 4 &times; 3 &times; 2 &times; 1.', '= 120.', eq('120, which is why SHAP uses shortcuts for many features')], check=120)

K.assign('pushes', 'e', 'Linear SHAP values',
         '<p>Write <code>pushes(weights, x, mean)</code>. All three are lists of the same length. Return a list of weight times (value minus mean) for each feature, each rounded to 2 decimals.</p>',
         '''
def pushes(weights, x, mean):
    # your code here
    pass
''', [('pushes([0.5, -0.6], [45, 50], [50, 30])', [-2.5, -12.0]), ('pushes([1], [3], [3])', [0.0]), ('pushes([2, 1], [1, 4], [0, 0])', [2.0, 4.0])],
         '''
def pushes(weights, x, mean):
    return [round(float(w * (v - m)), 2) for w, v, m in zip(weights, x, mean)]
''', 'zip the three lists together.', '<p>Add the average prediction and the pushes to get the final score.</p>')
K.assign('cut', 'm', 'Debt counterfactual',
         '<p>Write <code>debt_cut(score, per_unit, line)</code>. Each unit of debt removed adds per_unit to the score. Return how many units must be removed to reach line, rounded to 1 decimal, or 0 if the score already reaches it.</p>',
         '''
def debt_cut(score, per_unit, line):
    # your code here
    pass
''', [('debt_cut(32.5, 0.6, 50)', 29.2), ('debt_cut(60, 0.6, 50)', 0), ('debt_cut(40, 2, 50)', 5.0)],
         '''
def debt_cut(score, per_unit, line):
    if score >= line:
        return 0
    return round((line - score) / per_unit, 1)
''', 'Gap divided by the gain per unit.', '<p>Only suggest changes a person can really make.</p>')

K.must('Why', 'Catch shortcuts (asthma model 2015, huskies and snow 2016) and let people understand and challenge decisions.')
K.must('Kinds', 'Global and local. Interpretable models first for high stakes (Rudin 2019). Permutation importance for global views.')
K.must('SHAP', 'Feature pushes that add up to the prediction, based on Shapley values (1953), Lundberg and Lee (2017).')
K.must('LIME and counterfactuals', 'LIME fits a local simple model (2016). Counterfactuals give the smallest actionable change (2017). Explanations can mislead.')
K.must('Law', 'GDPR Articles 13 to 15 and 22, EU AI Act Article 86, US ECOA adverse action and CFPB Circular 2022-03.')

T = K.topic(
    slug='as-explain', topic='as-explain', step=(1, 'Fair, explainable and documented', 'as-r1', 'Measuring and reducing bias, explaining decisions, and writing down how models were built.', 'Responsible AI in practice'),
    title='Explainability: showing why a model decided', short='Explainability', badge='1.2', minutes=45,
    lead='Why explanations matter, global and local methods, SHAP from game theory, LIME and counterfactuals, their limits, and the laws that require explanations.',
    desc='explainability, interpretability, XAI, SHAP, Shapley values, LIME, counterfactual explanations, permutation importance, Grad-CAM, interpretable models, GDPR Article 22, EU AI Act Article 86, ECOA, CFPB, reason codes',
    summary='Explain models globally and per decision with SHAP, LIME and counterfactuals, and meet legal duties.',
    keywords=['explainability', 'SHAP', 'LIME', 'counterfactual'],
    recap='<p>Ask the model why, check that its reasons make sense, and tell people what they could change.</p>',
    added='2026-12-03')
