# MLOps 3.3: explainability and fairness. Checked against Breiman, Random forests (2001) for permutation importance,
# Strobl and colleagues, Bias in random forest variable importance measures (2007), Shapley, A value for n-person games
# (1953), Lundberg and Lee, A unified approach to interpreting model predictions (NeurIPS 2017), Hardt, Price and Srebro,
# Equality of opportunity in supervised learning (NeurIPS 2016), Chouldechova, Fair prediction with disparate impact
# (2017), Kleinberg, Mullainathan and Raghavan, Inherent trade-offs in the fair determination of risk scores (2017),
# Mitchell and colleagues, Model cards for model reporting (2019), the scikit-learn permutation_importance, SHAP and
# Fairlearn documentation, and the US EEOC Uniform Guidelines (1978) for the four fifths rule.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, term, show, leet_items
from mlkit import link, ossteps

chapter('mlops-explain-fair')
K = Kit()
K.code('importance', r'''
# Which features does the model really use? Impurity importance against permutation importance.
# We add a column of random ID numbers that has nothing to do with the label.
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split

data = load_breast_cancer()
keep = ['worst radius', 'worst concave points', 'mean texture', 'worst smoothness']
X = data.data[:, [list(data.feature_names).index(k) for k in keep]]
rng = np.random.default_rng(0)
X = np.column_stack([X, rng.integers(0, 100000, len(X))])            # random_id: pure noise, many values
names = keep + ['random_id']
X_train, X_test, y_train, y_test = train_test_split(X, data.target, test_size=0.3, random_state=0, stratify=data.target)

forest = RandomForestClassifier(n_estimators=300, random_state=0).fit(X_train, y_train)
print('test accuracy', round(forest.score(X_test, y_test), 3))
perm = permutation_importance(forest, X_test, y_test, n_repeats=20, random_state=0)
print(f'{"feature":22s} {"impurity":>9s} {"permutation (test)":>19s}')
for i in np.argsort(-perm.importances_mean):
    print(f'{names[i]:22s} {forest.feature_importances_[i]:9.3f} {perm.importances_mean[i]:12.3f} +- {perm.importances_std[i]:.3f}')
print('Impurity importance gives the random ID a share because it offers many split points on training data.')
print('Permutation importance on test data shows that shuffling it changes nothing.')
''', long=True)

K.code('shapley', r'''
# Exact Shapley values for one prediction, by trying every order of adding the features.
# This is what the SHAP library estimates quickly for big models.
from itertools import permutations
from math import factorial

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

rng = np.random.default_rng(0)
n = 3000
income = rng.normal(50, 15, n)                                      # thousands per year
debt = rng.uniform(0, 1, n)                                         # debt to income ratio
age = rng.integers(21, 70, n)
logit = 0.08 * (income - 50) - 4 * (debt - 0.5) + 0.02 * (age - 45)
y = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)          # 1 = loan repaid
X = np.column_stack([income, debt, age])
names = ['income', 'debt_ratio', 'age']
model = GradientBoostingClassifier(random_state=0).fit(X, y)
background = X[rng.choice(n, 200, replace=False)]                   # stands for "a typical applicant"


def value(subset, x):
    """Average prediction when the features in subset take x's values and the rest come from the background."""
    Z = background.copy()
    for j in subset:
        Z[:, j] = x[j]
    return model.predict_proba(Z)[:, 1].mean()


def shapley(x):
    k = len(x)
    phi = np.zeros(k)
    for order in permutations(range(k)):                            # 3 features: 6 orders
        seen = []
        for j in order:
            phi[j] += value(seen + [j], x) - value(seen, x)         # what j adds when it joins
            seen.append(j)
    return phi / factorial(k)


x = np.array([38.0, 0.82, 29])                                      # one applicant
base, pred = value([], x), model.predict_proba([x])[0, 1]
phi = shapley(x)
print(f'Average prediction (base value): {base:.3f}')
for name, v, p in zip(names, x, phi):
    print(f'  {name:10s} = {v:6.2f}   contribution {p:+.3f}')
print(f'base + contributions = {base + phi.sum():.3f}   model says {pred:.3f}')
print('The contributions always add up exactly from the base value to the prediction.')
''', long=True)

K.code('fairness_audit', r'''
# A fairness audit of a loan model, by group. The model never sees the group, but a postcode score is a proxy for it.
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)
n = 20000
group = np.where(rng.random(n) < 0.6, 'A', 'B')
income = rng.normal(np.where(group == 'A', 55, 45), 12)            # recorded income differs between groups
postcode = rng.normal(np.where(group == 'A', 0.6, 0.4), 0.1)       # a proxy: says a lot about the group
skill = rng.normal(0, 1, n)                                         # what really drives repayment, hidden
repaid = (0.05 * (income - 50) + skill + rng.normal(0, 0.8, n) > 0).astype(int)

X = np.column_stack([income, postcode])                             # no group column
X_tr, X_te, y_tr, y_te, g_tr, g_te = train_test_split(X, repaid, group, test_size=0.5, random_state=0)
score = LogisticRegression().fit(X_tr, y_tr).predict_proba(X_te)[:, 1]


def rates(approve, y, g):
    out = {}
    for name in ['A', 'B']:
        m = g == name
        out[name] = {'selection': approve[m].mean(), 'TPR': approve[m & (y == 1)].mean(),
                     'FPR': approve[m & (y == 0)].mean(), 'base rate': y[m].mean()}
    return out


def report(title, approve):
    r = rates(approve, y_te, g_te)
    print(title, f'(accuracy {np.mean(approve == y_te):.3f})')
    for name in ['A', 'B']:
        print(f'  group {name}: repaid {r[name]["base rate"]:.2f}  approved {r[name]["selection"]:.2f}  TPR {r[name]["TPR"]:.2f}  FPR {r[name]["FPR"]:.2f}')
    print(f'  disparate impact (B approved / A approved) {r["B"]["selection"] / r["A"]["selection"]:.2f}   '
          f'equal opportunity gap (TPR A - TPR B) {r["A"]["TPR"] - r["B"]["TPR"]:+.2f}')


report('One threshold of 0.5 for everyone', score >= 0.5)

# Equal opportunity: pick group B's threshold so that its TPR matches group A's
target = rates(score >= 0.5, y_te, g_te)['A']['TPR']
pos_b = np.sort(score[(g_te == 'B') & (y_te == 1)])
t_b = pos_b[int((1 - target) * len(pos_b))]
report(f'Group B threshold lowered to {t_b:.2f} (equal opportunity)', np.where(g_te == 'A', score >= 0.5, score >= t_b))
''', long=True)

K.code('shap_fairlearn', r'''
# The same two checks with the standard libraries: SHAP for explanations, Fairlearn for a fairness audit.
# Install first:  pip install shap fairlearn scikit-learn
import numpy as np
import pandas as pd
import shap
from fairlearn.metrics import MetricFrame, demographic_parity_ratio, equal_opportunity_difference, selection_rate
from fairlearn.postprocessing import ThresholdOptimizer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, recall_score
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)
n = 20000
group = np.where(rng.random(n) < 0.6, 'A', 'B')
income = rng.normal(np.where(group == 'A', 55, 45), 12)
postcode = rng.normal(np.where(group == 'A', 0.6, 0.4), 0.1)
debt = rng.uniform(0, 1, n)
skill = rng.normal(0, 1, n)
repaid = (0.05 * (income - 50) - 1.5 * (debt - 0.5) + skill + rng.normal(0, 0.8, n) > 0).astype(int)
X = np.column_stack([income, postcode, debt])
names = ['income', 'postcode', 'debt_ratio']
X_tr, X_te, y_tr, y_te, g_tr, g_te = train_test_split(X, repaid, group, test_size=0.5, random_state=0)
g_tr, g_te = pd.Series(g_tr, name='group'), pd.Series(g_te, name='group')
model = GradientBoostingClassifier(random_state=0).fit(X_tr, y_tr)

# 1. SHAP: TreeExplainer computes exact Shapley values for tree models in milliseconds
explainer = shap.TreeExplainer(model)
sv = explainer(X_te[:1000])                                        # values are in log odds for this model
print('Mean |SHAP| per feature (global importance, log odds):')
for name, v in sorted(zip(names, np.abs(sv.values).mean(axis=0)), key=lambda t: -t[1]):
    print(f'  {name:10s} {v:.3f}')
row = sv[0]
print('First applicant: base', round(float(row.base_values), 3), '+',
      ' + '.join(f'{name} {v:+.3f}' for name, v in zip(names, row.values)),
      '=', round(float(row.base_values + row.values.sum()), 3),
      ' model log odds', round(float(model.decision_function(X_te[:1])[0]), 3))

# 2. Fairlearn: metrics by group, then a post-processing fix with one threshold per group
pred = model.predict(X_te)
frame = MetricFrame(metrics={'accuracy': accuracy_score, 'selection': selection_rate, 'TPR': recall_score},
                    y_true=y_te, y_pred=pred, sensitive_features=g_te)
print(frame.by_group.round(3))
print('overall accuracy', round(accuracy_score(y_te, pred), 3))
print('demographic parity ratio', round(demographic_parity_ratio(y_te, pred, sensitive_features=g_te), 3),
      '  equal opportunity difference', round(equal_opportunity_difference(y_te, pred, sensitive_features=g_te), 3))

fixer = ThresholdOptimizer(estimator=model, constraints='true_positive_rate_parity', prefit=True, predict_method='predict_proba')
fixer.fit(X_tr, y_tr, sensitive_features=g_tr)
fair = fixer.predict(X_te, sensitive_features=g_te, random_state=0)
print('After ThresholdOptimizer: accuracy', round(accuracy_score(y_te, fair), 3),
      '  equal opportunity difference', round(equal_opportunity_difference(y_te, fair, sensitive_features=g_te), 3))
''', long=True)

WHY_LIBS = 'It needs the shap and fairlearn packages, which the browser version of Python cannot install.'
PLOTS = '''import matplotlib
matplotlib.use("Agg")                     # draw into files, no window needed
import matplotlib.pyplot as plt

sv.feature_names = names
shap.plots.beeswarm(sv, show=False)       # every applicant, every feature
plt.savefig("shap_beeswarm.png", dpi=150, bbox_inches="tight")
plt.close()
shap.plots.waterfall(sv[0], show=False)   # one applicant, base value to prediction
plt.savefig("shap_waterfall.png", dpi=150, bbox_inches="tight")'''
CHECK = 'python -c "import shap, fairlearn; print(shap.__version__, fairlearn.__version__)"'

LIB_MAC = ('<ol><li>Activate your project environment. Both packages publish ready built wheels for Apple Silicon and Intel Macs, so no compiler is needed. If pip starts compiling shap from source, your pip is old: upgrade it and try again.</li>'
           '<li>Run the program. This page was built with shap 0.54.1 and fairlearn 0.15.0.</li>'
           '<li>To keep the plots, add the lines shown below the panels. Open the PNG files with Preview.</li></ol>'
           + term(['source .venv/bin/activate', 'python -m pip install --upgrade pip', 'pip install shap fairlearn scikit-learn matplotlib', CHECK, 'python shap_fairlearn.py'], 'Terminal (macOS)'))
LIB_WIN = ('<ol><li>Activate the environment in PowerShell. Use <code>python -m pip</code> so the packages go into the active environment and not into another Python on the path.</li>'
           '<li>An error that mentions Microsoft Visual C++ 14.0 means pip found no wheel for your Python version and tried to compile. Use a Python version that shap lists on its PyPI page, or install the Microsoft C++ Build Tools.</li>'
           '<li>Plots saved with the lines below open in the Photos app.</li></ol>'
           + term(['.venv\\Scripts\\Activate.ps1', 'python -m pip install --upgrade pip', 'python -m pip install shap fairlearn scikit-learn matplotlib', CHECK, 'python shap_fairlearn.py'], 'PowerShell (Windows)'))
LIB_LINUX = ('<p>The same as macOS. On a server with no screen, matplotlib cannot open a window, so keep the <code>matplotlib.use("Agg")</code> line from the snippet below or set <code>MPLBACKEND=Agg</code> before running.</p>'
             + term(['source .venv/bin/activate', 'pip install shap fairlearn scikit-learn matplotlib', CHECK, 'MPLBACKEND=Agg python shap_fairlearn.py'], 'Terminal (Linux)'))
LIB_CHROME = ('<p>Install inside the Linux development environment. The saved PNG files appear in the Files app under Linux files, where you can open them with the ChromeOS image viewer.</p>'
              + term(['source .venv/bin/activate', 'uv pip install shap fairlearn scikit-learn matplotlib', CHECK, 'python shap_fairlearn.py'], 'Terminal (ChromeOS Linux)'))

K.lesson('global', 'Which features does the model use?', f'''
<h3>The horse that could do arithmetic</h3>
<p>In Berlin, around 1904, there was a horse named Hans who was said to be able to calculate. If one asked him for three plus four, he tapped the ground with his hoof seven times and stopped. Learned gentlemen examined him and found no trick. Then the psychologist Oskar Pfungst looked more closely. He found that Hans got the answers right only when the person asking knew them too. The horse was watching the faces. When the right number was reached, people relaxed a tiny bit without noticing it, and Hans stopped. He gave right answers for a reason that nobody had expected.</p>
<p>A model can be such a horse. It scores 94 percent, and nobody asks what it is looking at. Perhaps it has learned the matter itself. Perhaps it has learned that all the pictures of sick patients come from the same hospital and have a small stamp in the corner. As long as the stamp is there, it is right. On the first day in another hospital it is no use any more.</p>
<p>So the question &ldquo;how often is it right&rdquo; is only the first half. The second half is &ldquo;why&rdquo;.</p>
{wwh('<b>Global importance</b> ranks the features by how much the whole model relies on them. <b>Impurity importance</b> (feature_importances_ in a tree model) adds up how much each feature reduced impurity in the training splits. <b>Permutation importance</b> shuffles one column of held out data and measures how much the score drops.',
     'Teams, auditors and regulators ask what drives a model. Importance also finds bugs: a model that leans on an ID column or a leaked target is wrong, however good its score looks.',
     'Prefer permutation importance on test data. Shuffle each feature several times, report the mean drop and its spread, and treat two strongly correlated features with care, because shuffling one leaves the other to carry the same information.')}
<h3>Taking something away and seeing what is missing</h3>
<p>How does one find out what a horse is looking at. Pfungst covered its eyes, piece by piece. The same can be done with a model. You take one column of the test data and shuffle it, so that each row gets the value of some other row. The column still looks the same, with the same average and the same spread. Only it no longer fits the row. Then you measure again. If the accuracy sinks a lot, the model was looking at this column. If nothing happens, it did not care.</p>
{run('importance')}
<p>The program does this with four real measurements from a study on tumours and with a fifth column that contains nothing but random numbers, like customer numbers. Read the right hand column of the output first. Shuffling the worst radius costs 0.17 of accuracy, so out of a hundred answers seventeen turn from right to wrong. For the random number it is minus 0.008, that is, nothing with a little chance around it.</p>
<p>Now read the column to the left of it. This is the simple measure that a forest delivers free of charge. It gives the random number 0.018. That is little, but it is not zero, and it should be zero. The reason is instructive. In a column with a great many different values one always finds some place at which it can be cut so that it happens to fit a little. In the training this looks like knowledge. In the test it is worth nothing. So measure the importance on data that the model has not seen.</p>
{note('Impurity importance always adds up to 1 and gives worst radius 0.442. On test data, shuffling worst radius costs 0.170 accuracy, the real dependence. The random ID column, pure noise, still got 0.018 of the impurity credit because its many distinct values offer many split points on training data. Shuffling it changed the test score by &minus;0.008, which is just noise.', 'exam')}
{fxs(fx('Permutation importance', 'I<sub>j</sub> = s &minus; (1/K) &Sigma;<sub>k</sub> s<sub>k,j</sub>', 's is the test score, s<sub>k,j</sub> the score after the k-th shuffle of feature j.', key=True),
     fx('Impurity importance', 'I<sub>j</sub> = &Sigma;<sub>splits on j</sub> (n<sub>node</sub>/n) &Delta;impurity', 'Measured on training data, biased towards features with many values.'))}
{table(['Method', 'Data it uses', 'Strength', 'Weakness'], [
    ['Impurity (tree models)', 'Training', 'Free, instant', 'Favours many valued features, says nothing about test data'],
    ['Permutation', 'Test', 'Any model, measures real dependence', 'Correlated features share or hide credit'],
    ['Mean |SHAP|', 'Any', 'Consistent with local explanations', 'Slower for non tree models']])}
<p>There is a trap that you should know. If two columns say almost the same, for example the radius and the circumference, shuffling one hardly does any harm, since the model looks at the other. Both then seem unimportant, although together they decide everything. It is like two witnesses who saw the same thing. If one of them is absent, the case goes on. That does not make their testimony unimportant.</p>
{src('Breiman, Random forests (2001), Strobl and colleagues, Bias in random forest variable importance measures (2007), and scikit-learn, Permutation feature importance.')}
''', kw=['feature importance', 'impurity importance', 'permutation importance', 'Gini importance', 'correlated features', 'leakage'])

K.lesson('shap', 'Shapley values: why this one prediction?', f'''
<h3>Splitting the bill for the taxi</h3>
<p>Three friends share a taxi. On his own the first would have paid eight euros, the second twelve, the third twenty. Together it costs twenty three, since part of the way is the same. Who pays how much. If the third, who lives farthest away, pays for everything after the second has got out, it depends on the order in which one does the sums. Whoever is counted first pays for the common stretch.</p>
<p>In 1953 the mathematician Lloyd Shapley proposed something simple. Go through all the possible orders. In each one, note how much more it becomes when this person joins. Then take the average. Nobody is at an advantage because they were counted first.</p>
<p>With a model the friends are the columns, and the bill is the prediction. A person applies for a loan and is refused. She asks why. &ldquo;The model said so&rdquo; is not an answer. With Shapley&rsquo;s method you can say which column pushed how far in which direction.</p>
{wwh('A <b>Shapley value</b> splits one prediction among the features. Start from the <b>base value</b>, the average prediction. Add the features one at a time and record what each adds. Average that over every order of adding them. <b>SHAP</b> is the family of fast methods that compute or estimate these values for real models.',
     'A loan applicant who is refused is owed a reason, and a data scientist debugging one strange prediction needs to see which inputs pushed it. Shapley values are the only way of splitting a prediction that is fair in a precise sense: contributions add up exactly, identical features get equal credit and an unused feature gets zero.',
     'For a few features, try every order, as the program does. For tree models use SHAP&rsquo;s TreeExplainer, which is exact and fast. For any other model use a sampling explainer with a background set of a few hundred typical rows.')}
{viz('mlshapley')}
<p>The first applicant in the animation has an income of 38, a high ratio of debt and is 29 years old. On average the model expects a repayment with 0.45. For her it says 0.083. So there is a gap of 0.367 to be explained, and three columns share it. Go through the six orders one by one. The contribution of the debt is a little different each time, depending on whether the income is already known or not. At the end the average is taken over all six.</p>
<p>Then look at the second applicant. There all three push upwards, and it ends at 0.919. The same model, the same method, and quite a different story.</p>
{run('shapley')}
<p>The heart of the program is the function <code>value</code>. It answers the question of what the model would say if one knew only some of the columns. For the unknown ones it puts in the values of two hundred ordinary applicants, one after the other, and takes the average. That is a neat trick. &ldquo;I do not know it&rdquo; becomes &ldquo;it could be anyone&rdquo;.</p>
<p>Check the output with a pencil. 0.450 minus 0.121 minus 0.194 minus 0.052 is 0.083. Exactly what the model says. This always works out, and it is the reason why people trust this method. No remainder is left over which nobody can explain.</p>
{note('The base value is 0.450, the average predicted chance of repaying. This applicant&rsquo;s debt ratio of 0.82 pulls the prediction down by 0.194, the low income by 0.121 and the young age by 0.052, ending at 0.083. The three contributions add up exactly from 0.450 to 0.083, which is the efficiency property.', 'exam')}
{fxs(fx('Shapley value', '&phi;<sub>j</sub> = &Sigma;<sub>S &sube; F &setminus; j</sub> [ |S|! (|F| &minus; |S| &minus; 1)! / |F|! ] &middot; [ v(S &cup; j) &minus; v(S) ]', 'v(S) is the average prediction when only the features in S are known.', key=True),
     fx('Efficiency', 'f(x) = &phi;<sub>0</sub> + &Sigma;<sub>j</sub> &phi;<sub>j</sub>', '&phi;<sub>0</sub> is the base value, the average prediction.', key=True),
     fx('Cost of the exact sum', '2<sup>|F|</sup> coalitions', '3 features need 8, 20 features already need 1,048,576.'))}
<p>The third line says why one cannot always calculate like this. With three columns there are eight groups. With twenty there are over a million. For this reason there is a library named SHAP that uses shortcuts, and we shall use it two lessons further on.</p>
{deep('Explanations are not causes', '<p>A Shapley value says how the model used a feature, not what would happen in the world if the feature changed. With correlated features the credit is split in ways that depend on the background data. Report explanations together with the background you used, and never read them as advice such as &ldquo;lower your age&rdquo;. For actionable advice, counterfactual explanations search for the smallest change to changeable features that flips the decision.</p>')}
<p>Take this box to heart. The number says what the model did. It does not say what would help the applicant. &ldquo;Your age lowered the result by 0.052&rdquo; is a correct statement and a useless piece of advice. If you want to help somebody, look for the smallest change that is within their power. &ldquo;With a debt ratio of 0.5 the decision would have been different&rdquo; is a sentence with which a person can go home and do something.</p>
{src('Shapley, A value for n-person games (1953), and Lundberg and Lee, A unified approach to interpreting model predictions (2017).')}
''', kw=['Shapley value', 'SHAP', 'base value', 'efficiency property', 'TreeExplainer', 'local explanation', 'counterfactual explanation'])

K.lesson('fair', 'Is the model fair to every group?', f'''
<h3>The height of the basketball hoop</h3>
<p>At a holiday camp there is a prize for whoever gets a ball through the hoop. The hoop hangs at the same height for everyone. That is fair, says the organiser, one rule for all. Then the ten year olds come, and the sixteen year olds after them. The rule is the same for everyone. The chance is not.</p>
<p>Whether this is unfair depends on what the prize is for. If one is looking for the best player for a team, the same height is right. If one wants to reward practice, it is not. With models it is the same. There is no single number that measures fairness. There are several, and each stands for a different idea of what is just.</p>
{wwh('A <b>fairness audit</b> computes the same rates separately for each group of people, such as sex, age band or ethnicity, and compares them. <b>Demographic parity</b> asks for equal approval rates. <b>Equal opportunity</b> asks for equal true positive rates: people who would repay are approved equally often in every group. <b>Equalized odds</b> also asks for equal false positive rates.',
     'Leaving the group column out does not make a model fair. Other features such as postcode or income carry the same information, a proxy, and the model learns the old pattern from them. Lending, hiring and housing laws in many countries forbid unjustified differences between groups.',
     'Keep the group labels aside for auditing, even when the model may not use them. Compute selection rate, TPR and FPR per group on test data, compare them with a chosen rule, and repeat the audit whenever the model or the data changes.')}
<h3>Leaving out is not enough</h3>
<p>The first idea is usually this: we simply do not give the model the group. No column for sex, none for origin. Then it cannot disadvantage anyone. Sadly it can. In the data there is also the postcode, and in many cities people who are alike live near each other. The model learns the postcode, and through the postcode it learns the group without having a word for it. Such a column is called a proxy.</p>
<p>There is something surprising in this. In order to check whether a model is fair, you have to know the groups. Whoever does not collect the information out of caution cannot find out that something is wrong. So one keeps it separately, only for the check, and well protected.</p>
{viz('mlthreshold')}
<p>The animation shows two groups, and in each of them the people who would repay and those who would not. Begin with one threshold for all. More people from group A than from group B get over it, and not only more altogether. Also among those who would repay, fewer in B are approved. Then choose &ldquo;Equal opportunity&rdquo;. The threshold for B is moved to the left until the reliable people in both groups have the same chance. Finally &ldquo;Demographic parity&rdquo;. Now equally many are approved in both, and for this the threshold for B has to go down further. Look at the last sentence each time. Whatever you set right in one place moves something in another.</p>
{run('fairness_audit')}
<p>The program invents twenty thousand applicants. Take your time over the two blocks. In the first, one threshold applies to all. Of those in group A who repaid, 75 percent were approved. Of those in group B who repaid, 48 percent. Both had done the same thing, they had paid back. The one group was believed, the other was not. That is the number to look at.</p>
<p>In the second block the threshold for B is lower. Now it is 75 percent in both. The accuracy sinks from 0.647 to 0.637, so out of a hundred decisions one more is wrong. But look at the FPR as well. In group B 47 percent of those who do not pay back are now approved, more than twice as many as before. For a bank these are losses, and for the people concerned they are debts that they cannot carry. This, too, belongs in an honest report.</p>
{note('With one threshold of 0.5 group B is approved 33 percent of the time against 64 percent for group A, a disparate impact of 0.52, far below the four fifths rule of 0.8. Among people who did repay, B was approved 48 percent of the time and A 75 percent. Lowering B&rsquo;s threshold to 0.38 closed the TPR gap, raised the ratio to 0.92 and cost only 0.010 accuracy (0.647 to 0.637).', 'exam')}
{fxs(fx('Disparate impact ratio', 'DI = P(&ycirc; = 1 | B) / P(&ycirc; = 1 | A)', 'The four fifths rule flags DI below 0.8.', key=True),
     fx('Equal opportunity gap', 'TPR<sub>A</sub> &minus; TPR<sub>B</sub>, with TPR = P(&ycirc; = 1 | y = 1)', 'Zero means qualified people are treated alike.', key=True),
     fx('Equalized odds', 'TPR<sub>A</sub> = TPR<sub>B</sub> and FPR<sub>A</sub> = FPR<sub>B</sub>', 'Both kinds of error are shared equally.'))}
<p>In the United States there is a rule of thumb, the four fifths rule. If the approval rate of one group is less than four fifths of that of the other, one has to look more closely. In the example it is 0.52. This does not prove anything by itself. It is the point at which one may no longer say that one did not know.</p>
{src('Hardt, Price and Srebro, Equality of opportunity in supervised learning (2016), US EEOC Uniform Guidelines on Employee Selection Procedures (1978), and Barocas, Hardt and Narayanan, Fairness and Machine Learning (2023).')}
''', kw=['fairness audit', 'demographic parity', 'disparate impact', 'four fifths rule', 'equal opportunity', 'equalized odds', 'proxy feature', 'sensitive attribute'])

K.lesson('tools', 'SHAP and Fairlearn on your own computer', f'''
<h3>The kitchen scales and the certified scales</h3>
<p>You have now weighed both by hand, once the contributions and once the rates per group. This is how one learns it. In a shop, however, the scales have to be checked and sealed, so that customer and shopkeeper trust the same number. For a real project you therefore take the libraries which thousands of others use and check too.</p>
<p>SHAP is responsible for the explanations, Fairlearn for the comparison between groups. Both work with the models from scikit-learn that you already know.</p>
{wwh('<b>SHAP</b> is the standard Python library for Shapley explanations. <b>Fairlearn</b> computes metrics by group with MetricFrame and offers mitigation methods such as ThresholdOptimizer, which picks a threshold per group to meet a fairness rule.',
     'Hand written loops teach the idea, but real projects need tested, fast tools whose numbers others can reproduce. Both libraries are open source and work with any scikit-learn model.',
     'Install both packages, run the program, then add the plot lines to save a beeswarm chart (every row, every feature) and a waterfall chart (one row, from base value to prediction).')}
{local('shap_fairlearn', WHY_LIBS)}
<p>In the first part of the output the model is taken apart. On average the income pushes the most, then the debts. The postcode hardly does anything, 0.055. One might think that the matter is settled, for the suspicious column plays no part. Read on. In the table below, the TPR for A is 0.745 and for B 0.550. So there is a gap of nearly twenty percentage points, although the postcode is hardly used. It comes through the income, which is lower in group B in these data. A harmless explanation does not replace a check of the groups. One needs both.</p>
<p>In the line of the first applicant you see the sum again. This time the numbers are not probabilities but log odds, a scale on which this kind of model calculates internally. It has the advantage that one can add on it. A log odds of 0 means one half. Everything above it means more likely yes, everything below it more likely no. 0.943 is about 72 percent.</p>
<p>At the end the <code>ThresholdOptimizer</code> looks for a threshold of its own for each group. The gap shrinks from 0.196 to 0.018, and the accuracy goes from 0.672 to 0.665.</p>
{note('TreeExplainer works in log odds for this model, and for the first applicant 0.027 + 0.489 + 0.027 + 0.401 = 0.943, exactly the model&rsquo;s own log odds. Postcode gets a small mean |SHAP| of 0.055, yet the audit still shows a TPR gap of 0.196 between groups, because income also differs between groups. ThresholdOptimizer cut the gap to 0.018 while overall accuracy went from 0.672 to 0.665.', 'tip')}
{ossteps('Install SHAP and Fairlearn and run the program', LIB_MAC, LIB_WIN, LIB_LINUX, LIB_CHROME)}
{show('Add to the end of shap_fairlearn.py to save the plots', PLOTS, {2: 'The Agg backend writes image files and needs no screen, so it also works on servers and in CI.', 6: 'Each dot is one applicant, coloured by the feature value and placed by its SHAP value.', 9: 'One applicant, bar by bar from the base value to the final log odds.'})}
<p>Do draw the two pictures. In the first one, each dot is a person, and one sees at once whether high values push to the right or to the left. The second tells the story of a single decision, bar by bar, from the average to the result. People who would never read a table understand this picture.</p>
{src('SHAP documentation (TreeExplainer, plots), and Fairlearn documentation (MetricFrame, ThresholdOptimizer).')}
''', kw=['SHAP library', 'Fairlearn', 'MetricFrame', 'ThresholdOptimizer', 'beeswarm plot', 'waterfall plot', 'pip install'])

K.lesson('tradeoff', 'Fixing unfairness, and why you cannot have every kind', f'''
<h3>Three cooks and one pot</h3>
<p>One guest wants the soup hot, the second wants it without salt, the third wants it ready at once. One can fulfil each wish, and any two of them with a little effort. With all three it becomes difficult. The cook is not incapable. The wishes get in each other&rsquo;s way.</p>
<p>It is the same with the definitions of fairness, and here one can even prove it. If in one group more people really repay than in the other, then not all the fair looking numbers can be equal at the same time, unless the model never makes a mistake. This was shown in 2016 and 2017 by several researchers independently of each other. There was a public dispute behind it about a program that was used in American courts. The one side showed that the scores meant the same for both groups. The other side showed that innocent people in one group were wrongly flagged more often. Both had calculated correctly.</p>
{wwh('An <b>impossibility result</b> says that when the groups have different base rates (shares of real positives), no imperfect classifier can be calibrated and also have equal false positive and false negative rates in every group.',
     'Fairness is a choice between definitions that conflict, not a box you tick. Teams must pick the definition that fits the harm in their setting, and say so openly.',
     'Ask which error hurts people most. Refusing a good borrower points to equal opportunity. Wrongly flagging an innocent person points to equal false positive rates. Then document the choice in the model card.')}
{fxs(fx('Chouldechova&rsquo;s identity', 'FPR = [p / (1 &minus; p)] &middot; [(1 &minus; PPV) / PPV] &middot; (1 &minus; FNR)', 'p is the base rate. With equal PPV and FNR, different p forces different FPR.', key=True))}
<p>The formula looks forbidding, and one needs only one thought from it. On the right stands p, the share of people who really have the property. If p is different in the two groups and all the rest is equal, then the left side has to be different. No tuning will help. You have to choose.</p>
<h3>How one chooses</h3>
{versus('Fairness rules compared', ['', 'Demographic parity', 'Equal opportunity', 'Equalized odds', 'Calibration by group'], [
    ['Asks for equal', 'Approval rate', 'TPR', 'TPR and FPR', 'Meaning of a score'],
    ['Uses true labels', 'No', 'Yes', 'Yes', 'Yes'],
    ['Fits when', 'Labels themselves are biased', 'Missing a qualified person is the main harm', 'Both errors harm people', 'Scores are read as probabilities'],
    ['Main cost', 'Can approve unqualified people', 'FPR may differ', 'Usually lowers accuracy most', 'Rates may differ between groups']],
    'With different base rates, calibration by group conflicts with equalized odds. Choose one and explain why.')}
<p>Ask who suffers from which mistake. If a good borrower is refused, she cannot open her shop. So one takes care that good borrowers have the same chance everywhere. If somebody is wrongly suspected, he sits in an interview room. So one takes care that innocent people are equally rarely suspected everywhere. The row &ldquo;Fits when&rdquo; in the table translates such considerations into one of the rules.</p>
<p>This decision does not belong to the programmer alone. It belongs on the table with the people who know the field, and if possible with those who are affected. And then it is written down, with reasons.</p>
{steps('Three places to mitigate bias', [
    'Before training (pre processing): fix the data. Collect more examples of the smaller group, reweight rows, or remove proxies that carry no real signal.',
    'During training (in processing): add a fairness constraint or penalty to the loss, for example Fairlearn&rsquo;s ExponentiatedGradient.',
    'After training (post processing): choose a threshold per group, as ThresholdOptimizer did. It needs the group at decision time, which some laws do not allow.',
    'Whatever you choose, measure accuracy and every fairness metric again on fresh test data, and record the decision and its reasons.'])}
<p>Of the three places to begin, the first is usually the best and the most laborious. If there are few examples of one group in the data, then no threshold in the world helps as much as better data. Shifting the threshold at the end is quick. But for it one has to know at the moment of the decision to which group somebody belongs, and in some countries and fields this is forbidden. So ask somebody who knows the law before you do it.</p>
{src('Chouldechova, Fair prediction with disparate impact (2017), and Kleinberg, Mullainathan and Raghavan, Inherent trade-offs in the fair determination of risk scores (2017).')}
''', kw=['bias mitigation', 'pre processing', 'in processing', 'post processing', 'impossibility theorem', 'calibration', 'base rate', 'ExponentiatedGradient'])

K.lesson('cards', 'Model cards and responsible release', f'''
<h3>The leaflet in the medicine box</h3>
<p>In every box of medicine there is a leaflet. It says what it is for and also what it is not for. It says who should not take it, what side effects were seen and how often. Nobody would sell a medicine and say, on being asked, that one had tried it out and that it had worked well.</p>
<p>A model is passed on. In a year somebody is going to use it who never spoke to you. They will use it for people for whom it was not made. Unless there is a leaflet.</p>
{wwh('A <b>model card</b> is a short document shipped with every model version. It states what the model is for and not for, the training data, metrics overall and per group, fairness results, known limits and who to contact. A <b>datasheet</b> does the same for a dataset.',
     'People who reuse a model rarely know how it was built. Regulators increasingly ask for this record: the EU AI Act lists credit scoring and hiring among high risk uses that need documentation and human oversight, and GDPR Article 22 gives people rights around decisions made only by automated means.',
     'Generate the card from the tracking run and the audit, so the numbers cannot drift from the real model. Store it next to the model in the registry (MLOps 3.1) and make the promotion gate fail if the card or the fairness check is missing.')}
{table(['Model card section', 'Example for the loan model'], [
    ['Intended use', 'Rank loan applications for human review. Not for automatic refusal.'],
    ['Training data', '20,000 past applications, 2019 to 2024, one country'],
    ['Metrics', 'Accuracy 0.637 overall, reported per group'],
    ['Fairness', 'Equal opportunity gap 0.00 after group thresholds, disparate impact 0.92'],
    ['Explanations', 'SHAP top three reasons sent with every refusal'],
    ['Limits', 'Not tested on self employed applicants. Retrain if PSI of income passes 0.25 (MLOps 3.2).']])}
<p>The most valuable row is the last one, the limits. It costs some courage, because one would like to show one&rsquo;s strong side. But &ldquo;not tested on self employed applicants&rdquo; is the sentence that protects somebody. Also look at the first row. It says not only what the model does, but also &ldquo;not for automatic refusal&rdquo;. So a person has to look before somebody is turned away.</p>
<p>In several places the law now demands such documents. In the European Union, among others, models that decide about loans or about job applications count as high risk. The dates and details change, so look up what holds at the moment before you put something like this into use.</p>
{note('Explainability and fairness checks belong in the same CI pipeline as accuracy tests (MLOps 2.3). A gate such as &ldquo;fail if disparate impact is below 0.8 or the TPR gap is above 0.05&rdquo; stops an unfair model from being promoted, in the same way as a failing unit test.', 'tip')}
{src('Mitchell and colleagues, Model cards for model reporting (2019), Gebru and colleagues, Datasheets for datasets (2021), the EU AI Act (Regulation 2024/1689) and GDPR Article 22.')}
<p>What only stands on paper is soon out of date. So let the program that trains also write the leaflet. The numbers in it then come from the same run as the model. And if the comparison of the groups fails, the light turns red, exactly as with a failed test.</p>
<h3>A second example: the scholarship fund of Olomouc</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small foundation in Olomouc helps young people from the region with the cost of an apprenticeship. There are 600 applications each year and money for 150. Four volunteers read everything, and it takes them the whole of February. Lenka, who looks after the computers, suggests a model that sorts the applications beforehand, so that the clear cases go more quickly. It learns from the decisions of the past eight years.</p>
<p>The model agrees with the volunteers in 86 percent of the cases. Everybody is pleased. Only Pavel, who was a teacher for forty years, asks what it is looking at. Lenka shuffles the columns one after the other. The school marks are at the top, that had been expected. In second place stands the length of the letter of application.</p>
<p>Pavel laughs at first and then he does not. He knows who writes long letters. They are the children in whose homes somebody helps with writing. Lenka divides the applicants into two groups, those from the town and those from the villages in the hills, and compares. Of the ones who had completed their apprenticeship with success in the past years, the model would have accepted 71 percent from the town and 44 percent from the villages.</p>
<p>The volunteers are dismayed, and above all about themselves. The model had not invented anything. It had learned it from their own decisions.</p>
<p>They talk for two evenings about what they want. Equal numbers from both. Or an equal chance for those who will manage it. They decide on the second. Lenka takes the length of the letter out. She trains the model no longer on the old decisions but on whether an apprenticeship was completed. The gap shrinks from 27 points to 9. For the rest they find a simple solution. The model does not refuse anyone. It only puts the clear acceptances on one pile. Everything else is read by two people.</p>
<p>Then they write a leaflet, one page. What it is for, what it was trained on, how the two groups compare, and the sentence: &ldquo;Not for refusals.&rdquo; In the next year Pavel leaves, and a new volunteer takes over. She reads the page and asks why the model may not refuse on its own, as that would save so much time. Lenka gives her the second page, on which the two evenings are described.</p>
<h3>A wrong belief: a computer has no prejudices</h3>
<p>It is true that a computer has no opinion of people. But it learns from examples, and the examples were made by people. If a department has invited fewer women for ten years, then the model learns this as a pattern, just as it learns that rain makes the street wet. It does not know that the one is a law of nature and the other an injustice.</p>
<p>There is good news in this as well. The prejudice of a person is hard to measure. That of a model can be measured in an afternoon. And one can put it right without having to persuade anybody.</p>
''', kw=['model card', 'datasheet', 'EU AI Act', 'GDPR Article 22', 'human oversight', 'responsible AI', 'fairness gate'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>How far you go</h3>
<p>At the beginning you ask of every model what it is looking at. You shuffle the columns and are astonished now and then.</p>
<p>After that you can explain a single decision in such a way that the sum comes out right, and you compare the groups as a matter of course. Someone with experience knows the rules of fairness, chooses one together with others and gives the reason. And someone who bears the responsibility takes care that no model goes into use without its leaflet, and that people who are affected find somebody to whom they can turn.</p>
{scene('A refused applicant asks why', '<p>A bank&rsquo;s model refuses a loan. The applicant asks for the reason. The team computes SHAP values for that one decision: debt ratio &minus;0.194, income &minus;0.121, age &minus;0.052. They send the two main reasons, debt ratio and income, in plain words. Because age is a protected attribute in many lending laws, the quarterly audit also checks that approval rates by age band pass the four fifths rule.</p>')}
<p>This small story brings all of the chapter together. The sum explains the single decision, the two main reasons are given in plain words, and the comparison of the age groups is done separately, because no single explanation can replace it.</p>
{ladder(
    '<p>Ask which inputs a model relies on, and check whether it treats different groups of people alike.</p>',
    '<p>Compute permutation importance and Shapley values, audit selection rate, TPR and FPR per group, and apply the four fifths rule.</p>',
    '<p>Use SHAP and Fairlearn, choose and defend a fairness definition, mitigate bias before, during or after training, and write model cards.</p>',
    '<p>Explain models with correlated features and causal structure, prove trade-offs between fairness rules, and audit large language and vision models for bias.</p>')}
{grow('Ask what drives a model and who it affects.',
      'Explain single predictions and audit groups.',
      'Ship models with explanations, fairness gates and model cards.')}
''', kw=['beginner', 'expert', 'adverse action reasons'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A right answer for the wrong reason does not last. So look at what the model is looking at, and measure it on data it has not seen.</p>
<p>Shapley&rsquo;s method splits a single decision so that nothing is left over. It explains the model and not the world. A comparison of the groups shows what no average shows. Not all the rules of fairness can be fulfilled at once, therefore one has to choose, give reasons and write it down.</p>
{recap([
    '<b>Permutation importance</b> on test data measures real dependence (worst radius 0.170). Impurity importance is computed on training data and still credited a random ID with 0.018.',
    '<b>Shapley values</b> split one prediction exactly: base 0.450, then &minus;0.121, &minus;0.194 and &minus;0.052, ending at 0.083. TreeExplainer computes them exactly for trees.',
    'Dropping the group column does not remove bias, because proxies carry it. One threshold gave a disparate impact of 0.52 and a TPR gap of 0.28.',
    'A per group threshold closed the TPR gap for 0.010 accuracy. With different base rates, calibration and equal error rates cannot all hold.',
    'Install shap and fairlearn per OS, save plots with the Agg backend, and ship a model card with every version.'],
    'Coming next: designing a whole ML system end to end, and revising MLOps for interviews and exams.')}
<p>Something for today: take the program with the five columns and remove the worst radius from it. Run it again. See by how much the accuracy sinks and which column takes over the leading role. It is probably less than the 0.17 from the table, and you now know why.</p>
{files('Three tasks: permutation importance from scores, exact Shapley values for two features, and a disparate impact ratio by group.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Permutation importance measures', ['The number of splits on a feature', 'How much the test score drops when one feature is shuffled', 'The correlation with the label', 'The training time'], 1, 'Shuffle and measure.', 'Worst radius: 0.170.')
K.quiz('e', 'The base value in a SHAP explanation is', ['Zero', 'The average prediction over the background data', 'The largest contribution', 'The true label'], 1, 'Where every explanation starts.', '0.450 in the loan example.')
K.quiz('e', 'Removing the group column from the features', ['Makes the model fair', 'Does not remove bias when other features act as proxies', 'Is illegal', 'Raises accuracy'], 1, 'Proxies.', 'Postcode and income carried it.')
K.quiz('e', 'The four fifths rule flags a disparate impact ratio below', ['0.5', '0.8', '0.95', '1.25'], 1, 'Four fifths is 0.8.', 'From the 1978 US EEOC guidelines.')
K.quiz('m', 'Why did the random ID column get impurity importance?', ['It predicts the label', 'Its many distinct values give many split points on training data', 'It was scaled', 'It is the first column'], 1, 'Bias of impurity importance.', 'Permutation importance showed &minus;0.008.')
K.quiz('m', 'The efficiency property of Shapley values says', ['They are always positive', 'Base value plus all contributions equals the prediction', 'They sum to one', 'Only one feature gets credit'], 1, 'Adds up exactly.', '0.450 &minus; 0.367 = 0.083.')
K.quiz('m', 'Equal opportunity asks for equal', ['Approval rates', 'True positive rates between groups', 'Accuracy', 'Group sizes'], 1, 'Qualified people treated alike.', 'P(approve | repaid) per group.')
K.quiz('m', 'Two features are strongly correlated. Shuffling one of them', ['Always gives it high importance', 'Can show little drop because the other still carries the information', 'Breaks the model', 'Has no effect on any model'], 1, 'Shared information.', 'Shuffle them as a group.')
K.quiz('m', 'On a Linux server without a screen, SHAP plots fail to open a window. The fix is', ['Install a desktop', 'Use the matplotlib Agg backend and save the plot to a file', 'Use fewer rows', 'Run as root'], 1, 'Write to files.', 'MPLBACKEND=Agg.')
K.quiz('h', 'ThresholdOptimizer needs the group at prediction time. Why can that be a problem?', ['It is slow', 'Some laws forbid using the protected attribute in the decision itself', 'It lowers TPR', 'It needs a GPU'], 1, 'Disparate treatment.', 'Then use pre or in processing.')
K.quiz('h', 'Groups have different base rates and a classifier is calibrated in both. Then', ['Equalized odds holds automatically', 'Equal false positive and false negative rates generally cannot both hold', 'Accuracy is 1', 'Demographic parity holds'], 1, 'Impossibility result.', 'Chouldechova, Kleinberg and colleagues.')
K.quiz('h', 'A SHAP value of &minus;0.05 for age means', ['Raising age by one year lowers the prediction by 0.05', 'In this model and with this background, age moved this prediction down by 0.05', 'Age causes default', 'Age is unimportant'], 1, 'Model use, not cause.', 'Not advice to change anything.')
K.quiz('x', 'In the style of a Stanford CS329S question: exact Shapley values for 20 features need the value of how many coalitions?', ['20', '400', '2<sup>20</sup> = 1,048,576', '20!'], 2, 'Every subset.', 'Hence sampling and TreeExplainer.')
K.quiz('x', 'In the style of an ML fairness interview: for a medical screening test where missing a sick patient is the main harm, the best first rule is', ['Demographic parity', 'Equal opportunity (equal TPR across groups)', 'Equal group sizes', 'No rule'], 1, 'Missed positives are the harm.', 'Then check FPR too.')

K.calc('e', 'Base value 0.45, contributions &minus;0.121, &minus;0.194 and &minus;0.052. Prediction?', '0.083', 'Efficiency property.', ['Sum of contributions: &minus;0.121 &minus; 0.194 &minus; 0.052 = &minus;0.367.', 'Add the base value.', eq('0.45 &minus; 0.367 = 0.083')], check=0.083, tol=0.0005)
K.calc('e', 'Group A is approved 64 percent of the time and group B 33 percent. Disparate impact ratio?', '0.5156', 'B over A.', ['DI = rate B / rate A.', '0.33 / 0.64.', eq('DI = 0.5156, below 0.8')], check=0.5156, tol=0.0005)
K.calc('e', 'Group A&rsquo;s approval rate is 0.50. The lowest rate for group B that passes the four fifths rule?', '0.4', '0.8 times A.', ['The rule: rate B / rate A &ge; 0.8.', 'So rate B &ge; 0.8 &times; 0.50.', eq('rate B &ge; 0.40')], check=0.4)
K.calc('m', 'Test accuracy is 0.936. After shuffling worst radius it is 0.766. Permutation importance?', '0.17', 'Score drop.', ['I = s &minus; s<sub>shuffled</sub>.', '0.936 &minus; 0.766.', eq('I = 0.170')], check=0.17, tol=0.0005)
K.calc('m', 'Two features with v(&empty;) = 0.4, v(1) = 0.6, v(2) = 0.5, v(1,2) = 0.9. Shapley value of feature 1?', '0.3', 'Average over the 2 orders.', ['Order 1 then 2: feature 1 adds 0.6 &minus; 0.4 = 0.2.', 'Order 2 then 1: feature 1 adds 0.9 &minus; 0.5 = 0.4.', eq('&phi;<sub>1</sub> = (0.2 + 0.4) / 2 = 0.3')], check=0.3)
K.calc('m', 'Group B has 400 people who repaid, and the model approved 192 of them. TPR of group B?', '0.48', 'Approved among real positives.', ['TPR = approved positives / all positives.', '192 / 400.', eq('TPR = 0.48')], check=0.48)
K.calc('m', 'TPR is 0.75 in group A and 0.48 in group B. Equal opportunity gap?', '0.27', 'A minus B.', ['Gap = TPR<sub>A</sub> &minus; TPR<sub>B</sub>.', '0.75 &minus; 0.48.', eq('gap = 0.27')], check=0.27, tol=0.0005)
K.calc('h', 'How many coalitions must be evaluated for exact Shapley values with 20 features?', '1048576', 'Every subset.', ['Each feature is in or out of a coalition: 2 choices.', '20 features give 2<sup>20</sup> subsets.', eq('2<sup>20</sup> = 1,048,576')], check=1048576)
K.calc('h', 'Accuracy fell from 0.647 to 0.637 after the fairness fix. Relative drop in percent?', '1.5456', 'Drop over the old value.', ['Drop: 0.647 &minus; 0.637 = 0.010.', '0.010 / 0.647 = 0.015456.', eq('0.015456 &times; 100 = 1.5456 percent')], check=1.5456, tol=0.0005)
K.calc('x', 'In the style of a fairness theory exam: PPV = 0.8 and FNR = 0.2 in both groups, and group B&rsquo;s base rate is 0.3. Use FPR = [p/(1 &minus; p)] &middot; [(1 &minus; PPV)/PPV] &middot; (1 &minus; FNR). FPR of group B?', '0.0857', 'Multiply the three factors.', ['p / (1 &minus; p) = 0.3 / 0.7 = 0.4286.', '(1 &minus; PPV) / PPV = 0.2 / 0.8 = 0.25, and 1 &minus; FNR = 0.8.', eq('0.4286 &times; 0.25 &times; 0.8 = 0.0857 (a group with p = 0.5 gets 0.2)')], check=0.0857, tol=0.0005)

K.assign('perm_importance', 'e', 'Permutation importance from scores',
         '<p>Write <code>perm_importance(base, shuffled)</code>. <code>base</code> is the test score of the model and <code>shuffled</code> a list of scores after shuffling one feature several times. Return the mean drop, base minus the mean of shuffled, rounded to 3 decimals.</p>',
         """
def perm_importance(base, shuffled):
    # your code here
    pass
""", [('perm_importance(0.9, [0.8, 0.7])', 0.15), ('perm_importance(0.9, [0.9, 0.9, 0.9])', 0.0), ('perm_importance(0.5, [0.6])', -0.1), ('perm_importance(0.936, [0.77, 0.76, 0.768])', 0.17)],
         """
def perm_importance(base, shuffled):
    return round(base - sum(shuffled) / len(shuffled) + 0.0, 3)
""", 'Average the shuffled scores, then subtract from the base score.', '<p>A negative result means shuffling made the score slightly better by chance, so the feature is useless. Real tools report the spread across shuffles too.</p>')
K.assign('shapley_two', 'm', 'Exact Shapley values for two features',
         '<p>Write <code>shapley_two(v0, v1, v2, v12)</code>. The arguments are the value with no features known, with only feature 1, with only feature 2, and with both. Return a tuple (&phi;<sub>1</sub>, &phi;<sub>2</sub>), each rounded to 4 decimals, by averaging what each feature adds over the two orders.</p>',
         """
def shapley_two(v0, v1, v2, v12):
    # your code here
    pass
""", [('shapley_two(0.4, 0.6, 0.5, 0.9)', (0.3, 0.2)), ('shapley_two(0, 1, 1, 2)', (1.0, 1.0)), ('shapley_two(0.5, 0.5, 0.5, 0.5)', (0.0, 0.0)), ('shapley_two(0.45, 0.3, 0.2, 0.1)', (-0.125, -0.225))],
         """
def shapley_two(v0, v1, v2, v12):
    phi1 = ((v1 - v0) + (v12 - v2)) / 2
    phi2 = ((v2 - v0) + (v12 - v1)) / 2
    return (round(phi1 + 0.0, 4), round(phi2 + 0.0, 4))
""", 'Feature 1 adds v1 &minus; v0 when it comes first and v12 &minus; v2 when it comes second.', '<p>Check the efficiency property: v0 + &phi;<sub>1</sub> + &phi;<sub>2</sub> always equals v12.</p>')
K.assign('disparate_impact', 'm', 'Disparate impact by group',
         '<p>Write <code>disparate_impact(approve, group)</code>. <code>approve</code> is a list of 0 and 1 decisions and <code>group</code> the group label of each person. Compute the approval rate of every group and return the lowest rate divided by the highest, rounded to 3 decimals.</p>',
         """
def disparate_impact(approve, group):
    # your code here
    pass
""", [("disparate_impact([1, 1, 0, 1, 0, 0], ['A', 'A', 'A', 'B', 'B', 'B'])", 0.5), ("disparate_impact([1, 0, 1, 0], ['A', 'A', 'B', 'B'])", 1.0), ("disparate_impact([1, 1, 1, 1, 0, 1, 0, 0], ['A', 'A', 'A', 'A', 'B', 'B', 'B', 'B'])", 0.25), ("disparate_impact([1, 0, 1, 1, 1, 0], ['A', 'A', 'B', 'B', 'C', 'C'])", 0.5)],
         """
def disparate_impact(approve, group):
    totals, yes = {}, {}
    for a, g in zip(approve, group):
        totals[g] = totals.get(g, 0) + 1
        yes[g] = yes.get(g, 0) + a
    rates = [yes[g] / totals[g] for g in totals]
    return round(min(rates) / max(rates), 3)
""", 'Count people and approvals per group in two dictionaries, then divide.', '<p>Taking the lowest over the highest rate works for any number of groups. A result below 0.8 fails the four fifths rule.</p>')

K.must('Global importance', 'Permutation on test data: I = s &minus; mean shuffled score. Impurity importance is computed on training data and favours many valued features.')
K.must('Shapley values', '&phi; averages what a feature adds over every order. Base + &Sigma;&phi; = prediction. 2<sup>|F|</sup> coalitions, so use TreeExplainer or sampling.')
K.must('Explanations', 'Show how the model used a feature, not a cause. They depend on the background data. Counterfactuals give actionable changes.')
K.must('Group metrics', 'Disparate impact = rate B / rate A, flag below 0.8. Equal opportunity: equal TPR. Equalized odds: equal TPR and FPR.')
K.must('Mitigation', 'Pre processing (data), in processing (constrained loss), post processing (group thresholds). Re-measure everything afterwards.')
K.must('Impossibility and documentation', 'Different base rates: calibration and equal error rates conflict. Pick a rule for the harm, write a model card, gate promotion on it.')

T = K.topic(
    slug='mlops-explain-fair', topic='mlops-explain-fair', step=(3, 'Operate and improve', 'mlops-s3', 'Track experiments, register model versions, watch for drift and decay, and explain and audit predictions.', 'Advanced'),
    title='Explainability and fairness', short='Explainability and fairness', badge='3.3', minutes=55,
    lead='Find which features a model really uses with permutation importance, explain single predictions with Shapley values and SHAP, audit a model for fairness by group, fix a gap with group thresholds, install SHAP and Fairlearn on every operating system, and document the result in a model card.',
    desc='Explainability, feature importance, impurity importance, permutation importance, Shapley values, SHAP, TreeExplainer, base value, counterfactual explanations, fairness, demographic parity, disparate impact, four fifths rule, equal opportunity, equalized odds, proxy features, ThresholdOptimizer, Fairlearn, bias mitigation, impossibility theorem, model cards, EU AI Act, GDPR Article 22.',
    summary='Permutation importance, Shapley values and SHAP, fairness metrics by group, mitigation, impossibility results and model cards.',
    keywords=['explainability', 'SHAP', 'Shapley values', 'permutation importance', 'fairness', 'disparate impact', 'equal opportunity', 'Fairlearn', 'model card'],
    recap='<p>Explain what drives a model and each of its decisions, measure how it treats every group, choose a fairness rule for the harm at stake, and ship the evidence in a model card.</p>',
    added='2026-11-14', leet=leet_items())
