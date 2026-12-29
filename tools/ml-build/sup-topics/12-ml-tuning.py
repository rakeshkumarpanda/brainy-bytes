# Supervised 4.3: tuning and calibration. Checked against Bergstra and Bengio, Random Search for Hyper-Parameter
# Optimization (JMLR 2012), Jamieson and Talwalkar (2016) and Li and others, Hyperband (JMLR 2018) for successive
# halving, Cawley and Talbot (JMLR 2010) for nested cross validation, Platt (1999), Zadrozny and Elkan (2002) and
# Niculescu-Mizil and Caruana, Predicting Good Probabilities with Supervised Learning (ICML 2005), Guo and others,
# On Calibration of Modern Neural Networks (ICML 2017), and the scikit-learn 1.8 user guide sections 3.2, 3.3 and 1.16.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items
from mlkit import link

chapter('ml-tuning')
K = Kit()

K.code('validation_curve', r'''
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import validation_curve
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
depths = [1, 2, 3, 4, 6, 10]
train, val = validation_curve(DecisionTreeClassifier(random_state=0), X, y, param_name="max_depth", param_range=depths, cv=5)
for d, t, v in zip(depths, train.mean(axis=1), val.mean(axis=1)):
    print("max_depth", str(d).rjust(2), " train", round(float(t), 3), " validation", round(float(v), 3))
''')

K.code('grid_search', r'''
import pandas as pd
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
pipe = make_pipeline(StandardScaler(), SVC())
grid = {"svc__C": [0.1, 1, 10, 100], "svc__gamma": [0.001, 0.01, 0.1]}
search = GridSearchCV(pipe, grid, cv=5).fit(X, y)
print("settings tried:", len(search.cv_results_["params"]), " fits:", len(search.cv_results_["params"]) * 5)
print("best:", search.best_params_, " score", round(search.best_score_, 3))
table = pd.DataFrame(search.cv_results_)[["param_svc__C", "param_svc__gamma", "mean_test_score", "rank_test_score"]]
print(table.sort_values("rank_test_score", kind="stable").head(4).round(3).to_string(index=False))
''')

K.code('random_search', r'''
from scipy.stats import loguniform
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import RandomizedSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
pipe = make_pipeline(StandardScaler(), SVC())
space = {"svc__C": loguniform(0.01, 1000), "svc__gamma": loguniform(0.0001, 1)}
search = RandomizedSearchCV(pipe, space, n_iter=12, cv=5, random_state=0).fit(X, y)
best = search.best_params_
print("12 random settings, best C =", round(best["svc__C"], 2), " gamma =", round(best["svc__gamma"], 5))
print("best cross validated accuracy:", round(search.best_score_, 3))
''')

K.code('nested_cv', r'''
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import GridSearchCV, KFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
X, y = X[:150], y[:150]                              # a small dataset makes the optimism visible
pipe = make_pipeline(StandardScaler(), SVC())
grid = {"svc__C": [0.01, 0.1, 1, 10, 100, 1000], "svc__gamma": [0.0001, 0.001, 0.01, 0.1, 1]}
inner = KFold(5, shuffle=True, random_state=1)
outer = KFold(5, shuffle=True, random_state=2)
search = GridSearchCV(pipe, grid, cv=inner).fit(X, y)
print("best inner score (used to choose):", round(search.best_score_, 3))
nested = cross_val_score(GridSearchCV(pipe, grid, cv=inner), X, y, cv=outer)
print("nested cross validation score:   ", round(nested.mean(), 3))
''')

K.code('calibration', r'''
import numpy as np
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.datasets import make_classification
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB

X, y = make_classification(n_samples=6000, n_features=20, n_informative=4, n_redundant=10, random_state=0)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.5, random_state=0)
raw = GaussianNB().fit(X_train, y_train)
cal = CalibratedClassifierCV(GaussianNB(), method="isotonic", cv=5).fit(X_train, y_train)
for name, model in [("naive Bayes", raw), ("calibrated", cal)]:
    p = model.predict_proba(X_test)[:, 1]
    frac, mean = calibration_curve(y_test, p, n_bins=5)
    print(name.ljust(11), "Brier", round(brier_score_loss(y_test, p), 4))
    print("   predicted", np.round(mean, 2).tolist())
    print("   observed ", np.round(frac, 2).tolist())
''')

K.code('class_weight', r'''
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score
from sklearn.model_selection import train_test_split

X, y = make_classification(n_samples=5000, n_features=10, n_informative=3, weights=[0.95], flip_y=0.01, random_state=1)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.4, random_state=0, stratify=y)
for cw in [None, "balanced"]:
    pred = LogisticRegression(class_weight=cw, max_iter=1000).fit(X_train, y_train).predict(X_test)
    print("class_weight", str(cw).ljust(8), " recall", round(recall_score(y_test, pred), 3), " precision", round(precision_score(y_test, pred), 3))
''', long=True)

K.code('tuned_threshold', r'''
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import TunedThresholdClassifierCV, train_test_split

X, y = make_classification(n_samples=5000, n_features=10, n_informative=3, weights=[0.95], flip_y=0.01, random_state=1)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.4, random_state=0, stratify=y)
base = LogisticRegression(max_iter=1000).fit(X_train, y_train)
tuned = TunedThresholdClassifierCV(LogisticRegression(max_iter=1000), scoring="f1", cv=5).fit(X_train, y_train)
print("threshold 0.5:", " F1", round(f1_score(y_test, base.predict(X_test)), 3))
print("tuned threshold", round(float(tuned.best_threshold_), 3), " F1", round(f1_score(y_test, tuned.predict(X_test)), 3))
''')

K.lesson('idea', 'Parameters and hyperparameters', f'''
<h3>The oven in the new kitchen</h3>
<p>You have moved. Your bread recipe has worked for years, and now the bread is burnt on top and wet inside. You have done nothing differently. Only the oven is a different one.</p>
<p>The recipe has two kinds of things in it. How the dough rises, how the crust forms, that all happens by itself in the oven. Nobody has to tell the yeast what to do. But the temperature, the height of the tray and the time have to be set by you beforehand, and the bread cannot change anything about them.</p>
<p>In machine learning it is the same. What a model finds by itself during training, the weights, the questions in the tree, are called parameters. What you have to set beforehand, how deep the tree may grow, how strong the rubber bands are, how many neighbours one asks, are called hyperparameters. The word is frightening, and what is meant is only the knobs on the oven.</p>
<p>And there is only one way of finding the right setting: bake, taste, turn a little, bake again. This is called tuning.</p>
{wwh('<b>Parameters</b> are learned from the data during fit, such as the weights of a linear model or the splits of a tree. <b>Hyperparameters</b> are chosen by you before training, such as C and gamma for an SVM, max_depth for a tree, or the learning rate for boosting.',
     'The same algorithm can underfit or overfit badly depending on its hyperparameters. Tuning them with validation, not by guessing or by looking at the test set, is often worth more accuracy than switching algorithms.',
     'Sweep one hyperparameter and plot the training and validation scores (a <b>validation curve</b>) to see where underfitting turns into overfitting. Then search several at once with GridSearchCV or RandomizedSearchCV, always inside cross validation.')}
{run('validation_curve')}
<p>One knob, six settings. The training goes from 0.924 up to 1.0, deeper and deeper, better and better. But the taster says: best at 2, 0.928, and after that it goes down slightly. This is the most important picture for every knob. On the left the bread is too raw, on the right it is burnt, and somewhere in between there is a summit.</p>
<p>Why does one not simply let the computer find the depth during the training, like everything else? Because the training would always say &ldquo;deeper&rdquo;. To the oven it is always better if the bread is a little darker, it never gets to eat it. Somebody has to stand outside and taste. This is exactly the dividing line between the two kinds. Whatever can be judged by the training error is a parameter. Whatever needs a taster from outside is a hyperparameter.</p>
<p>Notice too how flat it is on the right. 0.917, 0.916, 0.914, 0.917. This is not a real difference any more, that is wobble. If you do not find a clear summit for a knob, then it is not important. Leave it alone and look at another one.</p>
{note('Training accuracy climbs to 1.0 as the tree deepens, but validation accuracy peaks at depth 2 (0.928) and then slips. To the left of the peak the tree underfits, to the right it overfits. The validation curve shows exactly where to stop.', 'tip')}
{scene('tuning a guitar', '<p>The strings of a guitar are its parameters: they vibrate on their own when played. The tuning pegs are the hyperparameters: you set them before you play, by ear, and a small turn changes everything that follows. You tune by listening to how it sounds, not by reading the notes off the sheet music you will perform.</p>')}
{src('Bergstra and Bengio (2012), Li and others, Hyperband (2018), Cawley and Talbot (2010), Platt (1999), Zadrozny and Elkan (2002), Niculescu-Mizil and Caruana (2005), Guo and others (2017), and the scikit-learn 1.8 user guide sections 3.2, 3.3 and 1.16.')}
''', kw=['hyperparameter', 'parameter', 'validation curve', 'underfitting', 'overfitting', 'model complexity'])

K.lesson('search', 'Grid search and random search', f'''
<h3>Looking for the lost ring in the meadow</h3>
<p>A ring has been lost in a meadow. You have time for nine places. The tidy person puts a grid of string over the meadow, three by three, and looks at the nine crossing points. The other throws nine stones over their shoulder and looks where they land.</p>
<p>The first sounds more sensible. But let us assume that the ring rolled into a ditch that runs from north to south. Then it is only important how far to the east you look. With the grid you have tried only three different places in the east-west direction, each of them three times. With the stones it was nine different ones.</p>
<p>With knobs this is nearly always so. Out of five knobs two are important, and you do not know which ones. The grid wastes most of its attempts on turning the unimportant ones.</p>
{viz('mlgridrandom')}
<p>The animation shows exactly this. The brightness depends almost only on the direction from left to right. Watch how the grid looks into the same three columns again and again. Then change the seed a few times. Sometimes the stones are unlucky. On average they win.</p>
{wwh('<b>Grid search</b> tries every combination of listed values. <b>Random search</b> draws a fixed number of combinations at random from ranges or distributions you give.',
     'A grid grows exponentially: 5 values for each of 4 hyperparameters is 625 settings, times the number of folds. Usually only one or two hyperparameters really matter, and random search tests many more distinct values of each for the same budget (Bergstra and Bengio, 2012).',
     'GridSearchCV(pipe, param_grid, cv=5) and RandomizedSearchCV(pipe, distributions, n_iter=50, cv=5). Name pipeline steps with a double underscore, such as svc__C. Search scale parameters like C, gamma, alpha and learning rate on a log scale with scipy.stats.loguniform.')}
{run('grid_search')}
{run('random_search')}
<p>Twelve attempts in both cases. The grid gets 0.979, the stones 0.981. Practically the same. But look at what the stones found: C = 10.32 and gamma = 0.01512. Nobody would have written such numbers into a grid. And in this space the range went from 0.01 to 1,000. The grid had only looked at four places in it.</p>
<p>One more look at the cost. Twelve settings with five rounds each are sixty trainings. With a fourth knob with five values it would already be 300, with a fifth 1,500. Each new knob does not add something, it multiplies. The stones do not care. You decide how many you throw, and if after twenty you have no time left, you simply stop and have a result.</p>
{note('The grid tried 12 settings (60 fits) and found 0.979. Random search with the same number of settings over wide log ranges found C = 10.3 and gamma = 0.015, scoring 0.981, values a coarse grid could never hit. After the search, best_estimator_ is already refitted on all the data you passed.', 'exam')}
<p>A small word in the second program is important: <code>loguniform</code>. With such knobs it is not about whether it is 500 or 501. It is about the order of magnitude, 0.01, 0.1, 1, 10. If one drew evenly between 0.01 and 1,000, then 90 per cent of all the stones would land above 100. So one draws evenly over the number of zeros.</p>
''', kw=['GridSearchCV', 'RandomizedSearchCV', 'param_grid', 'loguniform', 'log scale', 'random search', 'Bergstra Bengio'])

K.lesson('smart', 'Smarter searches: halving and Bayesian optimisation', f'''
<h3>The talent show</h3>
<p>A singing contest with 81 participants. Nobody listens to all 81 for a whole evening. In the first round each gets one minute. 27 are allowed to continue. They get three minutes. Then 9 with nine minutes. Then 3. Then one.</p>
<p>Most of the time is spent on those for whom it is worthwhile. Whoever sings off key is noticed after a minute. This principle is called successive halving. One gives all the settings only a few data or a few trees at first, throws out the bad ones and gives the rest more.</p>
<p>There is a second way, and this is the one a good cook uses. She does not try things out at random. After three attempts she has a feeling for how the taste depends on the salt. She next tries where it could be good or where she does not have the slightest idea yet. She draws a map of the taste in her head and always goes to where it promises the most. This is Bayesian optimisation.</p>
{wwh('<b>Successive halving</b> starts many candidates on a small budget (few rows or few trees), keeps the best third, gives them more budget, and repeats. <b>Bayesian optimisation</b> fits a model of the score as a function of the hyperparameters and picks the next setting where it expects the most improvement.',
     'Most candidates are obviously bad after a little training, so spending the full budget on each is wasteful. These methods reach the same quality with far fewer full fits, which matters for big data and deep learning.',
     'scikit-learn offers HalvingGridSearchCV and HalvingRandomSearchCV (import sklearn.experimental.enable_halving_search_cv first). Optuna and scikit-optimize provide Bayesian optimisation with tree structured Parzen estimators or Gaussian processes, plus pruning of bad trials.')}
{table(['Method', 'Idea', 'Best when'], [
    ['Grid search', 'Every combination', '1 or 2 hyperparameters, few values'],
    ['Random search', 'Random combinations', 'Several hyperparameters, a fixed budget'],
    ['Successive halving, Hyperband', 'Small budget for many, big budget for the best', 'Expensive models where early results predict final ones'],
    ['Bayesian optimisation (Optuna)', 'A model of score versus settings picks the next try', 'Each fit is expensive, up to about 20 hyperparameters']])}
{fx('Successive halving', 'n candidates &rarr; n/&eta; &rarr; n/&eta;<sup>2</sup> ..., budget &times; &eta; each round', 'With &eta; = 3, 81 candidates need 5 rounds to reach 1.', key=True)}
<p>There is a small danger in the talent show. Some singers need time to warm up. Whoever sings slowly and carefully may sound unremarkable in the first minute and be the best after ten. In the same way a boosting model with a tiny learning rate looks bad after ten trees and would have won after a thousand. So if you use this method, the first round must not be too short.</p>
<p>When is it worth it? If one single attempt takes a second, throw stones, a thousand of them. If one attempt takes six hours and costs 40 euros, then it is worth thinking carefully about each one, and the cook with the map is the right one.</p>
''', kw=['successive halving', 'Hyperband', 'HalvingRandomSearchCV', 'Bayesian optimisation', 'Optuna', 'TPE'])

K.lesson('nested', 'Nested cross validation', f'''
<h3>The best of thirty archers</h3>
<p>Thirty people shoot five arrows each. One of them hits the bull&rsquo;s-eye four times. You take him into your team and tell everybody: &ldquo;He hits it 80 per cent of the time!&rdquo; In the next competition he hits it twice.</p>
<p>He did not get worse. You had chosen him because he had a good day. Among thirty people there is always somebody with a good day. The number with which he was chosen cannot at the same time be the number that one expects of him.</p>
<p>This is precisely what happens in tuning. One tries thirty settings and takes the one with the highest score. This score contains the skill and the luck.</p>
{wwh('<b>Nested cross validation</b> wraps the whole tuning procedure inside an outer cross validation. The inner loop chooses the hyperparameters, and the outer loop scores that choice on folds it never saw.',
     'The best inner score is optimistic: you picked the maximum of many noisy scores, so part of its height is luck. If you report it as your expected performance, you will be disappointed later. Nested cross validation measures the whole recipe "tune, then train" honestly.',
     'cross_val_score(GridSearchCV(pipe, grid, cv=inner), X, y, cv=outer). It costs outer folds &times; inner folds &times; settings fits. Use it to report performance, then run the plain search once on all data to get the final model.')}
{run('nested_cv')}
<p>0.953 was the number with which it was chosen. 0.933 is the honest one. Two points of luck.</p>
<p>The effect is all the larger, the more archers there are and the fewer arrows each of them shoots. Thirty settings and 150 rows, that was the example. With three settings and a hundred thousand rows you would not notice it at all. So when somebody proudly reports that they have tried 5,000 combinations on 300 rows, then you know what to think of the best score.</p>
<p>How does one get the honest number? By wrapping one round inside another. In the outer round a part is put aside. On the rest the entire search takes place, with all thirty settings and their own inner round. The winner is then tested on the part that was put aside. And this five times. It is expensive, since everything is multiplied. But with little data it is the only way of not fooling yourself.</p>
<p>With a lot of data it is enough to keep one test part in the cupboard and to take it out only once. You know this from the last chapter.</p>
{note('On 150 rows with 30 settings, the best inner score is 0.953 but the nested estimate is 0.933. Two points of the inner score were the luck of picking the best of 30. With a locked test set you would see the same drop.', 'exam')}
''', kw=['nested cross validation', 'optimistic bias', 'winner curse', 'inner loop', 'outer loop', 'model selection'])

K.lesson('calib', 'Calibrating probabilities', f'''
<h3>The thermometer that always shows too much</h3>
<p>You have an old thermometer that always exaggerates. When it is warm, it shows hot. When it is cool, it shows frost. If you want to know which of two days was warmer, it is perfect. If you want to know whether the pipes are going to freeze, it is dangerous.</p>
<p>But you do not have to throw it away. Hang a correct one next to it for two weeks and write down: when it says 35, it is 28. When it says minus 5, it is plus 2. From then on you have a table with which you can translate it.</p>
<p>Many models are such thermometers. Their order is right, their percentages exaggerate. The translation is called calibration.</p>
{viz('mlcalib')}
<p>The animation makes a model deliberately loud. All the predictions are sorted into drawers, &ldquo;everybody around 10 per cent&rdquo;, &ldquo;everybody around 30&rdquo;, and so on. In each drawer it is counted how many of them really happened. If the model is honest, the points lie on the diagonal. Turn up the control for overconfidence, and the points form a flat line. Then the translation comes, and they jump back onto the diagonal.</p>
{wwh('A classifier is <b>calibrated</b> when its probabilities mean what they say: among all cases given 0.7, about 70% are really positive. A <b>reliability diagram</b> plots predicted probability against observed frequency, and <b>CalibratedClassifierCV</b> fixes a miscalibrated model.',
     'Many models rank well but give distorted probabilities. Naive Bayes and boosted trees push them towards 0 and 1, random forests and SVM scores pull them towards the middle. Risk scores, expected costs, pricing and thresholds chosen from costs all need honest probabilities.',
     'Fit a calibrator on held out predictions: <b>Platt scaling</b> (method="sigmoid") fits a logistic curve to the scores and suits small data. <b>Isotonic regression</b> (method="isotonic") fits any increasing step function and needs more data. calibration_curve gives the points of the reliability diagram.')}
{run('calibration')}
<p>Naive Bayes, the village gossip from earlier on. In the drawer in which it says 97 per cent, in truth 83 per cent happen. In the drawer with 3 per cent it is 24! If somebody had said &ldquo;3 per cent risk, go home&rdquo;, then one in four would have been wrong.</p>
<p>The order hardly changes in this. Whoever was at the front before is still at the front afterwards. So accuracy and AUC stay almost the same. What changes is only whether one may calculate with the numbers. An insurance company that charges 3 per cent of the damage as a premium when it really happens in 24 per cent of cases will soon be bankrupt, no matter how good the order was.</p>
<p>After the translation: 0.94 to 0.93, 0.1 to 0.14. You can believe this now.</p>
{note('Naive Bayes says 0.97 for its most confident bin, yet only 83% of those are positive, and says 0.03 where 24% are positive. After isotonic calibration the predicted and observed values match within about 0.04 and the Brier score falls from 0.203 to 0.168. This is the fix promised in the naive Bayes chapter.', 'tip')}
{fxs(fx('Platt scaling', 'p&prime; = 1 / (1 + exp(&minus;(A s + B)))', 's is the model score, A and B fitted on held out data.', key=True),
     fx('Expected calibration error', 'ECE = &Sigma;<sub>b</sub> (n<sub>b</sub>/n) |mean predicted<sub>b</sub> &minus; observed<sub>b</sub>|', 'Weighted gap between the curve and the diagonal.', key=True))}
''', kw=['calibration', 'reliability diagram', 'CalibratedClassifierCV', 'Platt scaling', 'isotonic regression', 'calibration_curve', 'ECE'])

K.lesson('imbalance', 'Imbalanced classes: weights and thresholds', f'''
<h3>Ninety-five quiet children and five who need help</h3>
<p>In a school there are a hundred children, and five of them urgently need help with reading. If a teacher treats everybody the same, she gives five per cent of her attention to these five. She does nothing wrong, and yet they go under.</p>
<p>She can do two things. She can count these five more heavily, so that a mistake with them weighs as much as twenty others. Or she can leave the lessons as they are, but prick up her ears earlier, with the first small sign.</p>
<p>These are the two tools for rare classes. Weights during the training, or another threshold after it.</p>
{wwh('With a rare positive class, a default model often predicts the majority class too often. Two simple fixes: <b>class weights</b> make mistakes on the rare class cost more during training, and a <b>tuned threshold</b> moves the decision point after training.',
     'They target the metric you care about (recall, F1, cost) instead of accuracy. Both are simpler and usually as effective as generating synthetic examples (SMOTE), which can add noise and must be done inside the folds.',
     'class_weight="balanced" in most scikit-learn classifiers weights each class by n / (classes &times; n<sub>class</sub>). TunedThresholdClassifierCV(model, scoring="f1") picks the threshold by cross validation. Evaluate with recall, precision and PR AUC, never accuracy alone.')}
{run('class_weight')}
<p>Without weights the model finds half of the rare ones, and when it reports something, it is right in 83 per cent of cases. With weights it finds 92 per cent, but only 28 out of a hundred reports are correct. That is not better or worse. It is a different place in the same fishing net.</p>
{note('With 5% positives the default logistic regression finds only half of them (recall 0.5). Balanced weights find 92%, but precision drops to 0.28: more catches, many more false alarms. Whether that trade is right depends on the costs, which is why the threshold should be tuned for the metric you care about.', 'exam')}
{run('tuned_threshold')}
<p>The second way leaves the model alone and only moves the line, here from 0.5 to 0.251. The gain is tiny, 0.625 to 0.632. This too is an honest answer. Often there is not much more to be got out of the same model. If you need more, you need better columns.</p>
{note('Tuning the threshold for F1 moves it from 0.5 to 0.25 and lifts F1 a little, from 0.625 to 0.632. With a different metric, such as a cost per missed case, the best threshold would be different again.', 'tip')}
<p>There is a third way that is recommended everywhere, inventing additional rare examples. Be careful with that. Invented children do not teach you anything about real ones. And afterwards the percentages no longer add up either, because in the model&rsquo;s world half of all children suddenly need help.</p>
''', kw=['class imbalance', 'class_weight', 'balanced', 'TunedThresholdClassifierCV', 'threshold tuning', 'SMOTE'])

K.lesson('versus', 'Tuning tools compared', f'''
<h3>Which knob first</h3>
{versus('Which tool for which job', ['Goal', 'Tool', 'Remember'], [
    ['See over and underfitting for one knob', 'validation_curve', 'Plot train and validation together'],
    ['Search a small space', 'GridSearchCV', 'Cost = settings &times; folds'],
    ['Search a big space on a budget', 'RandomizedSearchCV, loguniform', 'n_iter sets the cost'],
    ['Expensive models', 'HalvingRandomSearchCV, Optuna', 'Early results must predict final ones'],
    ['Honest score after tuning', 'Nested cross validation', 'Report it, then refit once'],
    ['Honest probabilities', 'CalibratedClassifierCV', 'Sigmoid for small data, isotonic for large'],
    ['Rare classes', 'class_weight, TunedThresholdClassifierCV', 'Pick the metric first']],
    'tune inside cross validation, report with a test set or nested CV, and calibrate when probabilities matter.')}
<p>People who are new to it love tuning. One lets the computer run overnight and has a better number in the morning, it is like a gift. But compare what you usually get for it. Good columns often bring 5 or 10 points. Cleaner data a few. Another kind of model a few. The perfect setting of the knobs usually half a point to two.</p>
<p>So put it at the end. First the data, then the columns, then two or three kinds of model with their usual settings. Only the winner goes to the piano tuner.</p>
''', kw=['tuning tools', 'grid vs random search', 'calibration methods', 'imbalance methods'])

K.lesson('maths', 'The maths, all in one place', f'''
<h3>Everything on one card</h3>
{fxs(fx('Grid size', '|grid| = &Pi;<sub>j</sub> (number of values for hyperparameter j)', 'Grows exponentially.', key=True),
     fx('Random search coverage', 'P(at least one try in the top q share) = 1 &minus; (1 &minus; q)<sup>n</sup>', '60 tries: 95% chance of the top 5%.', key=True),
     fx('Balanced class weight', 'w<sub>c</sub> = n / (K &times; n<sub>c</sub>)', 'K classes, n<sub>c</sub> rows in class c.', key=True),
     fx('Platt scaling', 'p&prime; = sigmoid(A s + B)', 'Two numbers fitted by log loss.', key=True),
     fx('Nested CV cost', 'k<sub>outer</sub> &times; k<sub>inner</sub> &times; |grid| fits', 'Plus refits.'))}
{steps('Worked example: why 60 random tries are enough', [
    'Suppose any setting in the best 5% of the space is good enough.',
    'One random try misses that region with probability 0.95.',
    'Sixty independent tries all miss with probability 0.95<sup>60</sup>.',
    eq('0.95<sup>60</sup> = 0.046, so P(hit) = 1 &minus; 0.046 = 0.954'),
    'This holds however many hyperparameters there are, which is why random search scales where grids do not (Bergstra and Bengio, 2012).'])}
<p>This calculation is one of the most useful in the chapter. It does not say that after sixty attempts you have found the best setting. It says that with 95 per cent certainty you have found one that is among the best five per cent. This is nearly always enough. And the most beautiful thing about it is that the number of knobs does not occur in the calculation at all. Two knobs or twenty, sixty stones.</p>
{deep('Calibration in theory and in deep networks', '<p>A proper scoring rule such as log loss is minimised in expectation by the true probabilities, so a model trained by log loss with enough data and capacity tends to be calibrated. Margin based methods (SVMs, boosting with exponential loss) are not trained that way, which is why Niculescu-Mizil and Caruana (2005) found boosted trees and SVMs need calibration while logistic regression and bagged trees often do not. Guo and others (2017) showed that modern deep networks are overconfident, and that temperature scaling, dividing all logits by one learned number T, fixes most of it. Calibration is also only on average: a model can be calibrated overall and badly miscalibrated for a subgroup, which matters for fairness.</p>')}
<h3>A second example: the coffee machine of Lecce</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a bar in the old town of Lecce Donato bought a new espresso machine. It has four things to adjust: how finely it grinds, how much powder, how hot the water is, and for how long it runs. In the first week the coffee is bitter, then sour, then watery. He turns everything at once and no longer knows what is responsible for what.</p>
<p>His daughter Chiara makes a plan. Five settings each for four knobs, that would be 625 cups. &ldquo;I can&rsquo;t drink that much coffee,&rdquo; says Donato. So she draws lots. Twenty random combinations, spread over four days. Three regular guests taste, without knowing what they are getting.</p>
<p>After twenty cups something becomes visible that nobody had expected. Whether the water is 91 or 95 degrees is hardly noticed by anybody. How finely it is ground decides nearly everything. If they had made a grid, four fifths of the cups would have been about the temperature.</p>
<p>She now takes the best three and has each made five times. One of them had got 9 points out of 10 at first. Now it gets 7. &ldquo;The first time Beppe was in a good mood,&rdquo; says Chiara. Another one had 8 and still has 8. They take that one.</p>
<p>Two weeks later the coffee is sour again. The setting is the same. Donato is about to begin all over again. Chiara looks out of the window. It has been raining for three days. The powder has absorbed moisture. From then on there is a note hanging on the machine, with two settings, &ldquo;dry&rdquo; and &ldquo;rain&rdquo;. And Beppe, who tasted twenty cups, still says that number 14 was the best of his life. It was the one with 9 points.</p>
<h3>A wrong belief: the best settings from the internet</h3>
<p>In every forum there are lists, &ldquo;the optimal parameters for XGBoost&rdquo;. They were optimal, for somebody else&rsquo;s oven. As a starting point they are good, because then you do not begin with a burnt loaf. But how deep a tree may grow depends on how many rows you have, how much noise there is in them, and how many columns count. Nobody in the forum knows this. Take their numbers as the middle of the meadow, and throw your stones around it.</p>
''', kw=['grid size', 'random search probability', 'class weight formula', 'Platt formula', 'temperature scaling', 'proper scoring rule'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From turning to letting go</h3>
{ladder(
    '<p>Hyperparameters are the settings you pick before training. Try several and keep the one that scores best on validation data.</p>',
    '<p>Use validation curves, GridSearchCV and RandomizedSearchCV on pipelines with log scale ranges, calibrate with CalibratedClassifierCV, and handle rare classes with weights and thresholds.</p>',
    '<p>Explain why random search beats grids, run nested cross validation for honest scores, read reliability diagrams, and choose between Platt and isotonic calibration.</p>',
    '<p>Study Bayesian optimisation with Gaussian processes and TPE, Hyperband and BOHB, multi fidelity and population based training, temperature scaling and conformal prediction, and the overfitting of model selection itself.</p>')}
<p>At first you turn a knob and see what happens. Then you search systematically, and preferably with stones instead of a grid. After that you distrust the number with which you have chosen. And one day you know when to stop, because the next hour is better spent on the data than on the third digit after the point.</p>
{grow('Try settings and keep the best on validation data.',
      'Search, calibrate and handle imbalance in pipelines.',
      'Analyse search efficiency, selection bias and calibration.')}
''', kw=['beginner', 'expert', 'BOHB', 'population based training', 'conformal prediction'])

lc(875, 'Koko Eating Bananas', 'koko-eating-bananas', 'm', 'Binary search on the setting', 'The eating speed is a setting you tune. Faster always works if slower works, so binary search the smallest speed that finishes within h hours. Hours at speed k is the sum of the ceilings of pile / k.', r'''
def min_eating_speed(piles, h):
    lo, hi = 1, max(piles)
    while lo < hi:
        k = (lo + hi) // 2
        hours = sum((p + k - 1) // k for p in piles)
        if hours <= h:
            hi = k
        else:
            lo = k + 1
    return lo
''', [('min_eating_speed([3, 6, 7, 11], 8)', 4), ('min_eating_speed([30, 11, 23, 4, 20], 5)', 30)])
lc(69, 'Sqrt(x)', 'sqrtx', 'e', 'Binary search for the largest square below x', 'Search the largest whole number whose square is at most x. Each guess halves the range, like halving the candidates in successive halving.', r'''
def my_sqrt(x):
    lo, hi = 0, x
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid * mid <= x:
            lo = mid
        else:
            hi = mid - 1
    return lo
''', [('my_sqrt(4)', 2), ('my_sqrt(8)', 2)])
lc(35, 'Search Insert Position', 'search-insert-position', 'e', 'First position not smaller than the target', 'Binary search for the first index whose value is at least the target. That is where it is or where it would go.', r'''
def search_insert(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
''', [('search_insert([1, 3, 5, 6], 5)', 2), ('search_insert([1, 3, 5, 6], 2)', 1)])
lc(162, 'Find Peak Element', 'find-peak-element', 'm', 'Walk uphill with binary search', 'Compare the middle with its right neighbour. If the right is higher, a peak lies to the right, otherwise at or to the left. Finding the top of a validation curve is the same search.', r'''
def find_peak_element(nums):
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < nums[mid + 1]:
            lo = mid + 1
        else:
            hi = mid
    return lo
''', [('find_peak_element([1, 2, 3, 1])', 2), ('find_peak_element([1, 2, 1, 3, 5, 6, 4])', 5)])
lc(1482, 'Minimum Number of Days to Make m Bouquets', 'minimum-number-of-days-to-make-m-bouquets', 'm', 'Binary search the day, check greedily', 'If m bouquets are possible by day d, they are possible on any later day. Binary search the first such day. To check a day, count runs of k adjacent bloomed flowers.', r'''
def min_days(bloom_day, m, k):
    if m * k > len(bloom_day):
        return -1

    def bouquets(day):
        made = run = 0
        for b in bloom_day:
            run = run + 1 if b <= day else 0
            if run == k:
                made = made + 1
                run = 0
        return made

    lo, hi = min(bloom_day), max(bloom_day)
    while lo < hi:
        mid = (lo + hi) // 2
        if bouquets(mid) >= m:
            hi = mid
        else:
            lo = mid + 1
    return lo
''', [('min_days([1, 10, 3, 10, 2], 3, 1)', 3), ('min_days([1, 10, 3, 10, 2], 3, 2)', -1)])
lc(2187, 'Minimum Time to Complete Trips', 'minimum-time-to-complete-trips', 'm', 'Binary search the time', 'In time t, a bus with trip time b makes t // b trips. More time never means fewer trips, so binary search the least t that reaches the total.', r'''
def minimum_time(time, total_trips):
    lo, hi = 1, min(time) * total_trips
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(mid // t for t in time) >= total_trips:
            hi = mid
        else:
            lo = mid + 1
    return lo
''', [('minimum_time([1, 2, 3], 5)', 3), ('minimum_time([2], 1)', 2)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Tuning is searching for the best setting. These problems practise binary search over a setting: the slowest eating speed that still finishes, a square root, an insert position, the peak of a curve, the first day that works, and the least time for enough trips. The page gives only a hint. Solve on LeetCode first, then compare with the downloadable solution.</p>'),
         kw=['LeetCode', 'binary search', 'binary search on the answer', 'peak finding'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Parameters are found by the model, hyperparameters are set by you. Throw stones instead of stretching strings, and measure in orders of magnitude. The number that was used for choosing is always too good. An order can be right although the percentages are wrong, and these can be translated. And tuning comes last.</p>
{recap([
    '<b>Hyperparameters</b> are chosen before training. A <b>validation curve</b> shows where underfitting turns into overfitting.',
    '<b>GridSearchCV</b> tries every combination, <b>RandomizedSearchCV</b> samples them. Random search covers important settings better.',
    'Search scale parameters on a <b>log scale</b>. Successive halving and Bayesian optimisation save time on expensive models.',
    'The best inner CV score is optimistic. <b>Nested cross validation</b> or a locked test set gives the honest number.',
    '<b>Calibration</b> makes probabilities honest: Platt (sigmoid) for small data, isotonic for large. Check with a reliability diagram.',
    'For rare classes use <b>class_weight</b> and a <b>tuned threshold</b>, judged by the metric you care about.'],
    'The Supervised section is complete. The Unsupervised section starts with clustering: finding groups in data that has no labels.')}
<p>Something for today: take something that you do every day, tea, scrambled eggs, the way to work. Write down three knobs that it has. Change only one of them for three days, then another. Notice which of them makes no difference at all. You can forget about that one for the rest of your life.</p>
{files('Three tasks: the size of a grid, Platt scaling, and the expected calibration error.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which of these is a hyperparameter?', ['The weights of a fitted linear model', 'max_depth of a decision tree', 'The splits a tree learned', 'The support vectors'], 1, 'Set before training.', 'max_depth is chosen by you, not learned.')
K.quiz('e', 'GridSearchCV tries', ['Random combinations', 'Every combination in the grid', 'Only the defaults', 'One value per parameter'], 1, 'Exhaustive.', 'All combinations, each with cross validation.')
K.quiz('e', 'For C in an SVM, values should usually be tried on', ['A linear scale like 1, 2, 3', 'A log scale like 0.01, 0.1, 1, 10', 'Only 1', 'Negative values'], 1, 'Orders of magnitude.', 'Effects change by factors, not by steps.')
K.quiz('e', 'A calibrated model that says 0.8 on 100 cases should be right about', ['50 times', '80 times', '100 times', '8 times'], 1, 'That is what 0.8 means.', 'Predicted probability equals observed frequency.')
K.quiz('m', 'Random search often beats grid search with the same budget because', ['It is deterministic', 'Only a few hyperparameters matter, and it tries more distinct values of each', 'It uses the test set', 'It needs no cross validation'], 1, 'Bergstra and Bengio.', 'A grid repeats the same few values of each important setting.')
K.quiz('m', 'The pipeline step is named "svc". The grid key for C is', ['C', 'svc.C', 'svc__C', 'SVC_C'], 2, 'Double underscore.', 'step name, two underscores, parameter.')
K.quiz('m', 'Why is the best_score_ of a big search optimistic?', ['It uses less data', 'It is the maximum of many noisy estimates', 'It is computed on training data', 'It ignores folds'], 1, 'Winner’s curse.', 'Nested CV or a test set corrects it.')
K.quiz('m', 'Which models usually need calibration most?', ['Logistic regression', 'Naive Bayes and boosted trees', 'Linear regression', 'Nearest centroid'], 1, 'Pushed to the extremes.', 'Their probabilities are too close to 0 and 1.')
K.quiz('m', 'class_weight="balanced" on a rare positive class usually', ['Lowers recall', 'Raises recall and lowers precision', 'Changes nothing', 'Raises both always'], 1, 'Misses cost more.', 'The model flags more positives.')
K.quiz('h', 'Isotonic calibration differs from Platt scaling because it', ['Fits a straight line', 'Fits any increasing step function, so it needs more data', 'Changes the ranking', 'Only works for SVMs'], 1, 'Non parametric.', 'With little data it overfits, so Platt is safer.')
K.quiz('h', 'Successive halving with &eta; = 3 starting from 81 candidates keeps, after two rounds,', ['27', '9', '3', '1'], 1, '81 &rarr; 27 &rarr; 9.', 'Each round keeps one third.')
K.quiz('h', 'Calibration changes', ['The ranking and the AUC', 'The probabilities but not the ranking or AUC', 'Only the threshold', 'The training data'], 1, 'A monotone map.', 'An increasing transform keeps the order.')
K.quiz('x', 'In the style of a Stanford CS229 exam: temperature scaling for a neural network divides the logits by T &gt; 1 to', ['Make predictions sharper', 'Soften overconfident probabilities without changing the predicted class', 'Speed up training', 'Change the argmax'], 1, 'Guo and others (2017).', 'Dividing by T keeps the order of logits.')
K.quiz('x', 'In the style of a CMU 10-701 exam: you tune 30 settings with 5 fold CV on 150 rows and report best_score_. The bias of this estimate is', ['Zero', 'Upward (optimistic)', 'Downward always', 'Undefined'], 1, 'Selection on noise.', 'Expected maximum of noisy scores exceeds the true score of the chosen model.')

K.calc('e', 'Grid: 4 values of C and 3 values of gamma. Settings?', '12', 'Multiply.', ['4 values.', '3 values.', eq('4 &times; 3 = 12')], check=12)
K.calc('e', 'That grid with 5 fold CV. Fits before the refit?', '60', 'settings &times; folds.', ['12 settings.', '5 folds.', eq('60')], check=60)
K.calc('e', 'Add a third hyperparameter with 5 values. Settings now?', '60', 'Multiply again.', ['Previous grid 12.', '5 new values.', eq('12 &times; 5 = 60')], check=60)
K.calc('m', '60 random tries. Chance at least one lands in the top 5%, 3 decimals?', '0.954', '1 &minus; 0.95<sup>n</sup>.', ['0.95<sup>60</sup> = 0.046.', '1 &minus; 0.046.', eq('0.954')], check=0.954)
K.calc('m', 'Log scale between 0.01 and 100. The middle value?', '1', 'Geometric mean.', ['log10 0.01 = &minus;2, log10 100 = 2.', 'Middle in log space is 0.', eq('10<sup>0</sup> = 1')], check=1)
K.calc('m', 'Successive halving, &eta; = 3, 81 candidates. Rounds until 1 is left (counting the first)?', '5', '81, 27, 9, 3, 1.', ['Each round divides by 3.', 'Count the stages.', eq('5 rounds')], check=5)
K.calc('m', 'Platt scaling with A = 0.5, B = 0 on p = 0.9 (s = logit p). Calibrated p?', '0.75', 'sigmoid(A logit p + B).', ['logit 0.9 = ln 9 = 2.197.', '0.5 &times; 2.197 = 1.099.', eq('sigmoid(1.099) = 0.75')], check=0.75)
K.calc('h', '1,000 rows, 50 positives, 2 classes, class_weight balanced. Weight of a positive?', '10', 'n / (K n<sub>c</sub>).', ['K n<sub>c</sub> = 2 &times; 50 = 100.', '1,000 / 100.', eq('10')], check=10)
K.calc('h', 'Nested CV: 5 outer folds, 5 inner folds, 12 settings. Inner fits (no refits)?', '300', 'Multiply all three.', ['5 &times; 5 = 25.', 'Times 12 settings.', eq('300')], check=300)
K.calc('x', 'In the style of an MIT 6.867 problem: 60% of cases predict 0.8 and are positive 70% of the time, 40% predict 0.3 and are positive 35% of the time. ECE?', '0.08', 'Weighted gaps.', ['0.6 &times; |0.8 &minus; 0.7| = 0.06.', '0.4 &times; |0.3 &minus; 0.35| = 0.02.', eq('0.06 + 0.02 = 0.08')], check=0.08)

K.assign('gridsize', 'e', 'Size of a grid',
         '<p>Write <code>grid_size(param_grid)</code> where param_grid maps each hyperparameter name to a list of values. Return the number of combinations.</p>',
         '''
def grid_size(param_grid):
    # your code here
    pass
''', [('grid_size({"C": [0.1, 1, 10, 100], "gamma": [0.001, 0.01, 0.1]})', 12), ('grid_size({"max_depth": [2, 4, 8]})', 3), ('grid_size({})', 1)],
         '''
def grid_size(param_grid):
    total = 1
    for values in param_grid.values():
        total = total * len(values)
    return total
''', 'Multiply the lengths of the lists.', '<p>An empty grid has one combination: the defaults.</p>')
K.assign('platt', 'm', 'Platt scaling',
         '<p>Write <code>platt(p, a, b)</code> that returns sigmoid(a &times; logit(p) + b), where logit(p) = ln(p / (1 &minus; p)) and sigmoid(t) = 1 / (1 + e<sup>&minus;t</sup>), rounded to 4 decimals.</p>',
         '''
import math


def platt(p, a, b):
    # your code here
    pass
''', [('platt(0.9, 0.5, 0)', 0.75), ('platt(0.5, 2, 0)', 0.5), ('platt(0.2, 1, 0)', 0.2)],
         '''
import math


def platt(p, a, b):
    t = a * math.log(p / (1 - p)) + b
    return round(1 / (1 + math.exp(-t)), 4)
''', 'Turn p into a logit, scale and shift it, then apply the sigmoid.', '<p>With a = 1 and b = 0 the probability is unchanged. With a &lt; 1 it moves towards 0.5, softening an overconfident model.</p>')
K.assign('ece', 'h', 'Expected calibration error',
         '<p>Write <code>ece(pred, labels, n_bins)</code>. Put each prediction in bin min(int(p &times; n_bins), n_bins &minus; 1). For each non empty bin take |mean prediction &minus; mean label| weighted by the share of examples in the bin. Return the sum rounded to 4 decimals.</p>',
         '''
def ece(pred, labels, n_bins):
    # your code here
    pass
''', [('ece([0.9, 0.9, 0.1, 0.1], [1, 0, 0, 0], 2)', 0.25), ('ece([0.8, 0.8, 0.8, 0.8, 0.8], [1, 1, 1, 1, 0], 5)', 0.0), ('ece([0.25, 0.75], [0, 1], 2)', 0.25)],
         '''
def ece(pred, labels, n_bins):
    bins = {}
    for p, y in zip(pred, labels):
        b = min(int(p * n_bins), n_bins - 1)
        bins.setdefault(b, []).append((p, y))
    total = 0.0
    for items in bins.values():
        mean_p = sum(p for p, _ in items) / len(items)
        mean_y = sum(y for _, y in items) / len(items)
        total = total + len(items) / len(pred) * abs(mean_p - mean_y)
    return round(total, 4)
''', 'Group by bin, compare the mean prediction with the mean label, weight by bin size.', '<p>The second test is perfectly calibrated: 0.8 predicted and 4 of 5 positive.</p>')

K.must('Hyperparameters', 'Chosen before fit (C, gamma, max_depth, learning rate). validation_curve shows under and overfitting.')
K.must('Search', 'GridSearchCV (all combinations), RandomizedSearchCV (n_iter, loguniform). Keys like svc__C. best_estimator_ is refitted.')
K.must('Smarter', 'Successive halving and Hyperband, Bayesian optimisation (Optuna). Log scales for C, gamma, alpha, learning rate.')
K.must('Honest scores', 'best_score_ is optimistic. Nested CV: cross_val_score(GridSearchCV(...), cv=outer). Or a locked test set.')
K.must('Calibration', 'CalibratedClassifierCV: sigmoid (Platt, small data) or isotonic (more data). calibration_curve, Brier, ECE. Ranking unchanged.')
K.must('Imbalance', 'class_weight="balanced" (n / (K n<sub>c</sub>)), TunedThresholdClassifierCV for the chosen metric. Judge by recall, precision, PR AUC.')

T = K.topic(
    slug='ml-tuning', topic='ml-tuning', step=(4, 'Evaluate and improve', 'ml-s4', 'Measure models honestly, estimate how they will do on new data, and tune them without fooling yourself.', 'Intermediate'),
    title='Tuning and calibration', short='Tuning', badge='4.3', minutes=55,
    lead='Learn to tune models without fooling yourself: validation curves, grid and random search on log scales, successive halving and Bayesian optimisation, nested cross validation, calibrating probabilities, and handling rare classes with weights and thresholds.',
    desc='hyperparameter, validation curve, GridSearchCV, RandomizedSearchCV, loguniform, successive halving, Hyperband, Bayesian optimisation, Optuna, nested cross validation, optimistic bias, calibration, reliability diagram, Platt scaling, isotonic regression, CalibratedClassifierCV, ECE, class_weight, TunedThresholdClassifierCV.',
    summary='Validation curves, grid and random search, halving and Bayesian search, nested CV, calibration, and class imbalance.',
    keywords=['hyperparameter tuning', 'GridSearchCV', 'RandomizedSearchCV', 'nested cross validation', 'calibration', 'Platt scaling', 'isotonic regression', 'class_weight', 'threshold tuning', 'Optuna'],
    recap='<p>Tune inside cross validation on log scales, report with nested CV or a test set, and calibrate whenever the probabilities themselves matter.</p>',
    added='2026-11-13', leet=leet_items())
