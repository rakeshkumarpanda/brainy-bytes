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
{talk('When a model says no to a loan, a job or a treatment, people deserve to know why. Explainability is about making a model’s reasons understandable to the people who build it, use it, check it and are affected by it. It also catches mistakes. In 2015 Caruana and colleagues found that a pneumonia model had learned that patients with asthma were lower risk. The real reason was that asthma patients were sent straight to intensive care and got better treatment. Without an explanation, that model could have sent asthma patients home. In the 2016 LIME paper, a model that seemed to tell huskies from wolves was really looking for snow in the background.')}
{wwh('Explainability is the set of methods that show which inputs drove a model’s output, overall and for one decision, in words people can act on.',
     'To find hidden mistakes and shortcuts, to give people affected a fair chance to understand and challenge decisions, and to meet legal duties to explain.',
     'Prefer simple models for high stakes decisions where possible, and use tools like feature importance, SHAP, LIME and counterfactuals for complex ones.')}
{risk('A model can be right for the wrong reason, like spotting snow instead of wolves. If nobody can see its reasons, such shortcuts reach production and fail in the real world, often hurting the people who were already disadvantaged.')}
''', kw=['explainability', 'interpretability', 'XAI', 'pneumonia asthma model', 'husky wolf', 'shortcut learning'])

K.lesson('kinds', 'Global and local explanations', f'''
{talk('A global explanation describes how the model behaves overall, such as “debt matters more than age”. A local explanation describes one decision, such as “your application was declined mainly because of your debt”. Some models are interpretable by design: a short decision tree, a scorecard or a linear model can be read directly. Cynthia Rudin argued in 2019 that for high stakes decisions we should use such models when they perform about as well, instead of explaining a black box after the fact. When a complex model is truly needed, post hoc methods explain it from the outside.')}
{table(['Method', 'Type', 'Plain idea'], [
    ['Interpretable model', 'Global and local', 'The model itself is simple enough to read'],
    ['Permutation importance', 'Global', 'Shuffle one column, see how much accuracy drops'],
    ['SHAP', 'Local, can be summed to global', 'Fairly share the prediction among the features'],
    ['LIME', 'Local', 'Fit a simple model around one example'],
    ['Counterfactual', 'Local', 'The smallest change that would flip the decision'],
    ['Saliency, Grad-CAM', 'Local, for images', 'Highlight the pixels that mattered']])}
{run('perm')}
''', kw=['global explanation', 'local explanation', 'interpretable models', 'Rudin', 'permutation importance', 'post hoc'])

K.lesson('shap', 'SHAP: sharing the credit fairly', f'''
{talk('SHAP, from Lundberg and Lee (2017), borrows an idea from game theory. In 1953 Lloyd Shapley showed how to split a team’s prize fairly by averaging each player’s added value over every order in which players could join. SHAP treats features as players and the prediction as the prize. It starts from the average prediction and shows how much each feature pushed this person’s score up or down. The pushes always add up exactly to the final score, which makes SHAP easy to read as a waterfall chart.')}
{fx('SHAP adds up', 'prediction = average prediction + &phi;<sub>1</sub> + &phi;<sub>2</sub> + &hellip; + &phi;<sub>n</sub>', '&phi; is each feature’s push, up or down. For a linear model, &phi; = weight &times; (value &minus; average value).', key=True)}
{viz('asexplain')}
{run('shapley')}
{setup('SHAP in Python', [
    ['Install', '<code>pip install shap scikit-learn</code> New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Explain', '<code>explainer = shap.Explainer(model, X_background)</code> then <code>sv = explainer(X_test)</code>.'],
    ['One decision', '<code>shap.plots.waterfall(sv[0])</code> shows each feature’s push for one row.'],
    ['Overall', '<code>shap.plots.beeswarm(sv)</code> shows which features matter across all rows.'],
    ['Careful', 'Pick a background dataset that represents normal cases, because SHAP measures pushes away from it.']])}
''', kw=['SHAP', 'Shapley values', 'game theory', 'waterfall plot', 'feature attribution', 'Lundberg'])

K.lesson('counter', 'LIME and counterfactuals', f'''
{talk('LIME, from Ribeiro and colleagues (2016), explains one prediction by making many small changes to that example, watching how the model reacts, and fitting a simple model to those reactions. Counterfactual explanations, described by Wachter, Mittelstadt and Russell in 2017, answer the question people most often have: what would I need to change to get a different result? “If your debt were 25 thousand instead of 50 thousand, you would be approved” is something a person can act on. Good counterfactuals only suggest changes that are possible. Suggesting that someone become younger is useless.')}
{run('counter')}
{note('Explanations can be gamed or can mislead. Research has shown that a model can be built to hide a biased feature from LIME and SHAP. Treat explanations as evidence to check, not as proof that a model is fair.', 'warn')}
''', kw=['LIME', 'counterfactual explanations', 'actionable recourse', 'Wachter', 'local surrogate', 'explanation limits'])

K.lesson('law', 'Explanations and the law', f'''
{talk('Several laws expect explanations. Under the GDPR, people must get meaningful information about the logic involved when important decisions about them are fully automated (Articles 13 to 15), and Article 22 gives them rights around such decisions. The EU AI Act, Article 86, gives people affected by decisions based on certain high risk AI systems a right to a clear explanation of the AI’s role. In US lending, the Equal Credit Opportunity Act requires lenders to give specific reasons when they deny credit, and the CFPB said in Circular 2022-03 that using a complex model is no excuse. So explanations are not a nice extra. They must be designed in.')}
{law([
    ['2018', 'GDPR applies: information about automated decisions (Articles 13 to 15), rights under Article 22'],
    ['May 2022', 'US CFPB Circular 2022-03: specific reasons for credit denials even with complex models'],
    ['2026 to 2027', 'EU AI Act Article 86: right to an explanation for decisions using listed high risk AI, as the high risk rules phase in']])}
{controls([
    ['Interpretable model first', 'Readable reasons by design', 'Model choice'],
    ['Reason codes', 'Top factors for each decision, in plain words', 'Decision letters and screens'],
    ['Counterfactual advice', 'Tells people what they could change', 'Customer communication'],
    ['Explanation review', 'Checks explanations match the real model', 'Model validation']])}
''', kw=['GDPR Article 22', 'right to explanation', 'EU AI Act Article 86', 'ECOA', 'adverse action notice', 'CFPB Circular 2022-03', 'reason codes'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows people deserve to know why a model decided something. A student uses feature importance, SHAP and counterfactuals. A professional chooses interpretable models for high stakes uses, writes reason codes and checks explanations against the law. An expert researches faithful explanations and their limits.')}
{ladder(
    '<p>A model should be able to say why it decided something.</p>',
    '<p>Global and local explanations, permutation importance, SHAP waterfalls.</p>',
    '<p>LIME, counterfactuals, reason codes, GDPR, ECOA and AI Act duties.</p>',
    '<p>Faithfulness, explanation attacks, mechanistic interpretability of large models.</p>')}
{grow('Ask why.', 'Explain with SHAP and counterfactuals.', 'Design explainable systems.')}
{deep('explaining large language models', '<p>For LLMs, asking the model to explain itself is not reliable, because the written reason may not match what happened inside. Research on mechanistic interpretability tries to find the actual circuits and features inside the network. Until those methods mature, explain LLM systems through their sources (retrieved documents), their rules, and testing.</p>')}
''', kw=['beginner', 'expert', 'faithfulness', 'mechanistic interpretability'])

K.lesson('recap', 'Chapter summary', f'''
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
