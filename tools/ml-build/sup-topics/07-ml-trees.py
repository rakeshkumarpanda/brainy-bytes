# Supervised 3.1: decision trees. Checked against Breiman, Friedman, Olshen and Stone, Classification and Regression
# Trees (1984), Quinlan, C4.5: Programs for Machine Learning (1993), Hastie, Tibshirani and Friedman, The Elements of
# Statistical Learning section 9.2, James and others, An Introduction to Statistical Learning chapter 8, Strobl and
# others, Bias in random forest variable importance measures (2007), and the scikit-learn 1.8 user guide section 1.10.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items
from mlkit import link

chapter('ml-trees')
K = Kit()

K.code('tree_iris', r'''
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier, export_text

iris = load_iris()
tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(iris.data, iris.target)
names = [n.replace(" (cm)", "") for n in iris.feature_names]
print(export_text(tree, feature_names=names, class_names=list(iris.target_names)))
print("training accuracy:", round(tree.score(iris.data, iris.target), 3))
print("a flower 5.0, 3.4, 1.5, 0.2 is:", str(iris.target_names[tree.predict([[5.0, 3.4, 1.5, 0.2]])[0]]))
''')

K.code('gini_by_hand', r'''
hours = [1, 2, 3, 4, 5, 6, 7, 8]
passed = ["no", "no", "no", "no", "yes", "no", "yes", "yes"]

def gini(labels):
    if not labels:
        return 0.0
    p = labels.count("yes") / len(labels)
    return 1 - p ** 2 - (1 - p) ** 2

print("Gini before any split:", round(gini(passed), 3))
best = None
for i in range(1, len(hours)):
    cut = (hours[i - 1] + hours[i]) / 2
    left = [passed[j] for j in range(len(hours)) if hours[j] < cut]
    right = [passed[j] for j in range(len(hours)) if hours[j] >= cut]
    weighted = (len(left) * gini(left) + len(right) * gini(right)) / len(hours)
    print("cut at", cut, " left", len(left), " right", len(right), " weighted Gini", round(weighted, 3))
    if best is None or weighted < best[1]:
        best = (cut, weighted)
print("best cut:", best[0], " Gini drops by", round(gini(passed) - best[1], 3))
''')

K.code('entropy_gain', r'''
import math

def entropy(counts):
    total = sum(counts)
    h = 0.0
    for c in counts:
        if c > 0:
            p = c / total
            h = h - p * math.log2(p)
    return h

parent = [9, 5]                       # 9 play, 5 do not play
children = {"sunny": [2, 3], "overcast": [4, 0], "rain": [3, 2]}
print("parent entropy:", round(entropy(parent), 3))
after = 0.0
for name, counts in children.items():
    share = sum(counts) / sum(parent)
    after = after + share * entropy(counts)
    print(name.ljust(8), counts, " entropy", round(entropy(counts), 3))
print("weighted entropy after the split:", round(after, 3))
print("information gain:", round(entropy(parent) - after, 3))
''')

K.code('depth_overfit', r'''
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
for depth in [1, 2, 3, 5, 8, None]:
    tree = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X_train, y_train)
    print("max_depth", str(depth).rjust(4), " leaves", str(tree.get_n_leaves()).rjust(2),
          " train", round(tree.score(X_train, y_train), 3), " test", round(tree.score(X_test, y_test), 3))
''')

K.code('pruning', r'''
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
path = DecisionTreeClassifier(random_state=0).cost_complexity_pruning_path(X_train, y_train)
alphas = path.ccp_alphas[:-1]
print("candidate alphas:", len(alphas), " from", round(float(alphas[0]), 4), "to", round(float(alphas[-1]), 4))
scores = [cross_val_score(DecisionTreeClassifier(ccp_alpha=a, random_state=0), X_train, y_train, cv=5).mean() for a in alphas]
best = float(alphas[int(np.argmax(scores))])
tree = DecisionTreeClassifier(ccp_alpha=best, random_state=0).fit(X_train, y_train)
print("best alpha:", round(best, 4), " leaves", tree.get_n_leaves(), " test accuracy", round(tree.score(X_test, y_test), 3))
''')

K.code('regression_tree', r'''
import numpy as np
from sklearn.tree import DecisionTreeRegressor

rng = np.random.default_rng(0)
x = np.sort(rng.uniform(0, 6, 80)).reshape(-1, 1)
y = np.sin(x).ravel() + rng.normal(0, 0.15, 80)
for depth in [1, 2, 5]:
    tree = DecisionTreeRegressor(max_depth=depth, random_state=0).fit(x, y)
    preds = tree.predict([[0.5], [1.5], [3.0], [4.7]])
    print("depth", depth, " leaves", str(tree.get_n_leaves()).rjust(2), " predictions", np.round(preds, 2).tolist())
''')

K.code('importance', r'''
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

data = load_breast_cancer()
rng = np.random.default_rng(0)
X = np.column_stack([data.data, rng.normal(size=len(data.data))])   # last column is pure noise
names = list(data.feature_names) + ["random noise"]
X_train, X_test, y_train, y_test = train_test_split(X, data.target, test_size=0.3, random_state=0)
tree = DecisionTreeClassifier(random_state=0).fit(X_train, y_train)
top = np.argsort(tree.feature_importances_)[::-1][:3]
print("top impurity importances:", [(str(names[i]), round(float(tree.feature_importances_[i]), 3)) for i in top])
print("impurity importance of noise:", round(float(tree.feature_importances_[-1]), 3))
perm = permutation_importance(tree, X_test, y_test, n_repeats=10, random_state=0)
print("permutation importance of noise:", round(float(perm.importances_mean[-1]), 3))
''')

K.code('instability', r'''
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.tree import DecisionTreeClassifier

data = load_breast_cancer()
X, y = data.data, data.target
rng = np.random.default_rng(1)
for trial in range(5):
    idx = rng.choice(len(X), len(X), replace=True)       # a bootstrap sample
    tree = DecisionTreeClassifier(random_state=0).fit(X[idx], y[idx])
    root = tree.tree_.feature[0]
    print("sample", trial + 1, " root question:", str(data.feature_names[root]), "<=", round(float(tree.tree_.threshold[0]), 2),
          " leaves", tree.get_n_leaves())
''')

TREE = r"""
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def build(values):
    # build a tree from a LeetCode style level order list, None means no child
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue = [root]
    i = 1
    while queue and i < len(values):
        node = queue.pop(0)
        if i < len(values) and values[i] is not None:
            node.left = TreeNode(values[i])
            queue.append(node.left)
        i = i + 1
        if i < len(values) and values[i] is not None:
            node.right = TreeNode(values[i])
            queue.append(node.right)
        i = i + 1
    return root
"""

K.lesson('idea', 'A model made of yes or no questions', f'''
<h3>The woman on the emergency line</h3>
<p>You ring the emergency number. The woman at the other end does not ask for your whole life story. She asks one question: &ldquo;Is the person breathing?&rdquo; If the answer is no, she goes one way at once. If it is yes, she asks the next one: &ldquo;Can they talk to you?&rdquo; After three or four questions she knows whether an ambulance has to come, a doctor or a taxi.</p>
<p>In front of her there is a card. On it there are only questions with two arrows, yes and no, and right at the bottom the decisions. Anybody can follow it. A new colleague can work with it on the first day. And if somebody asks afterwards why no ambulance came, one can go through the card with a finger.</p>
<p>This card is a decision tree. At the top is the first question, the root. Then it branches. At the very bottom are the leaves, and in each of them is an answer.</p>
<p>The only new thing is that here nobody writes the card. The computer looks at a few thousand old cases and works out for itself which question is the best one to ask first.</p>
{viz('mltreegrow')}
<p>The animation shows it from above. Every question is a cut, always straight, always along an edge, and a box turns into two. First take the blocks. After three cuts nearly everything is in order. Then choose the diagonal border. The tree needs a whole staircase for a single sloping line, because it can only cut horizontally and vertically. And turn the depth up to 6. Then you see tiny boxes appearing around single points. You already know what that means.</p>
{wwh('A <b>decision tree</b> predicts by asking a chain of yes or no questions about the features, such as "petal width &le; 0.8?". Each answer leads to another question until a <b>leaf</b> gives the prediction: a class for classification or a number for regression.',
     'Trees are easy to read and explain, need no feature scaling, handle numbers and categories, and capture interactions such as "only large and old houses are expensive" on their own. They are also the building block of random forests and gradient boosting, the strongest models for tabular data.',
     'Training is greedy: at the root, try every feature and every cut point, keep the question that makes the two groups purest, then repeat inside each group. Stop when a group is pure, too small, or the tree reaches its maximum depth.')}
{run('tree_iris')}
<p>Read the output like the card. Petal width 0.8 or less? Then it is a setosa, done. Otherwise, 1.75 or less? Versicolor. Otherwise virginica. Two questions, and 96 per cent of 150 flowers are right. You can remember that and use it in the garden without any computer.</p>
<p>Also notice what is missing. The flowers were measured in four places, and the tree only used one of them. Nobody told it to leave the others out. After each cut it simply looked for the best next question, and that happened to be the same column twice. So a small tree also tells you what you no longer have to measure. If the gardener only needs the width of the petal, he can leave the other three rulers at home.</p>
<p>There is hardly any other method in this whole subject of which you can say that.</p>
{note('Two questions about one feature already classify 96% of the iris flowers. The tree never looked at sepal length or petal length because petal width was always the best question. You can print any tree with export_text or draw it with plot_tree.', 'tip')}
{scene('the twenty questions game', '<p>In twenty questions a good player first asks "is it alive?" rather than "is it a giraffe?", because the first question splits the possibilities roughly in half whatever the answer. A decision tree plays the same game with the data: at every step it asks the question that tells it the most.</p>')}
{src('Breiman and others, Classification and Regression Trees (1984), Quinlan, C4.5 (1993), The Elements of Statistical Learning section 9.2, An Introduction to Statistical Learning chapter 8, Strobl and others (2007), and the scikit-learn 1.8 user guide section 1.10.')}
''', kw=['decision tree', 'CART', 'leaf', 'root', 'split', 'export_text', 'interpretable model'])

K.lesson('split', 'Choosing a split: Gini and entropy', f'''
<h3>Which question first</h3>
<p>A teacher has a box with mixed-up buttons, red ones and blue ones, large and small. She wants two boxes, each as pure as possible. She may ask one question: &ldquo;Larger than a coin?&rdquo; or &ldquo;Two holes or four?&rdquo; After every question she looks into the two boxes. If red and blue are still just as mixed as before, the question was no use. If one box is all red, it was a good one.</p>
<p>This is precisely what the tree does. It tries all the questions, for each column and each possible cut. After each it looks at how mixed the two sides are. The question with the purest sides wins. Then it goes on in the same way in each of the two boxes.</p>
<p>Imagine the box after the question &ldquo;Larger than a coin?&rdquo;. On the left 9 red and 1 blue, on the right 2 red and 8 blue. Quite good. After the question &ldquo;Two holes or four?&rdquo; there are 6 red and 4 blue on the left and 5 red and 5 blue on the right. That was wasted breath. You can see this at a glance. The computer needs a number for it, since it has to compare ten thousand such questions with one another.</p>
<p>One needs a number for &ldquo;how mixed&rdquo;. The most usual one is called Gini. Imagine that you reach into the box twice without looking. How probable is it that you get two different colours? If everything is red, 0. If it is half and half, 0.5. That is all.</p>
{viz('mlgini')}
<p>In the second animation eight students are lying in a row, with their hours and whether they passed. The cut wanders from left to right. After each step both sides are measured. Watch the weighted value fall, rise and fall again.</p>
{wwh('A split is good when each side is <b>pure</b>, mostly one class. Two common measures of impurity are the <b>Gini impurity</b> 1 &minus; &Sigma;p<sub>k</sub><sup>2</sup> and the <b>entropy</b> &minus;&Sigma;p<sub>k</sub> log<sub>2</sub> p<sub>k</sub>. Both are 0 for a pure group and largest for an even mix.',
     'The tree needs a single number to compare thousands of candidate questions. Weighting each side’s impurity by its size gives exactly that, and the drop in impurity is called the <b>information gain</b> when entropy is used.',
     'For each feature, sort the values and try the midpoint between every pair of neighbours. Compute the weighted impurity of the two sides and keep the lowest. scikit-learn uses criterion="gini" by default, criterion="entropy" or "log_loss" for entropy.')}
{run('gini_by_hand')}
<p>Before any cut it is 0.469. At 4.5 hours it falls to 0.188, the lowest value. On the left are four who all failed, perfectly pure. On the right are three who passed and one who did not.</p>
<p>The cut at 6.5 is nearly as good, 0.208. There the right side would be perfectly pure. A single student who had answered one question differently, and the tree would have started with a different one. Keep that in mind, it will become important later.</p>
{run('entropy_gain')}
<p>The second program asks the same question with another measure, entropy, the average surprise. This is a famous little table from the 1980s. 14 days on which somebody played tennis or did not. In sunny weather sometimes yes and sometimes no, in rain as well. But when it was overcast, always yes. This one pure pile makes the question valuable. The surprise falls from 0.94 to 0.694, a gain of 0.247.</p>
{note('The weather example is the classic one from Quinlan: splitting 14 days by outlook gives an information gain of 0.247 bits, because overcast days are all "play". In practice Gini and entropy choose the same split most of the time, and Gini is a little faster since it needs no logarithm.', 'exam')}
{fxs(fx('Gini impurity', 'G = 1 &minus; &Sigma;<sub>k</sub> p<sub>k</sub><sup>2</sup>', 'Chance two random picks have different classes.', key=True),
     fx('Entropy', 'H = &minus;&Sigma;<sub>k</sub> p<sub>k</sub> log<sub>2</sub> p<sub>k</sub>', 'Bits needed to say the class.', key=True),
     fx('Information gain', 'IG = H(parent) &minus; &Sigma;<sub>child</sub> (n<sub>child</sub>/n) H(child)', 'How much a split reduces impurity.', key=True))}
''', kw=['Gini impurity', 'entropy', 'information gain', 'best split', 'impurity', 'criterion'])

K.lesson('depth', 'Overfitting, depth and pruning', f'''
<h3>A card with four hundred questions</h3>
<p>The woman on the emergency line gets a new card. Somebody has worked in every single case of the last ten years. &ldquo;Is the caller called Miller? Is it Thursday? Was it raining?&rdquo; There are four hundred questions now, and for all the old calls the card gives exactly the right answer. For the next caller it is useless.</p>
<p>A tree that is allowed to grow without limits does exactly this. It goes on cutting until there is only one single point left in each box. Of course everything is right then. It has learned the archive by heart.</p>
{wwh('A tree that keeps splitting will end with one training point per leaf: 100% training accuracy and poor test accuracy. You control this by stopping early (<b>pre pruning</b>) or by growing a full tree and cutting it back (<b>post pruning</b>).',
     'Trees have very high variance. Without limits they memorise noise, as the depth table shows: training accuracy reaches 1.0 while test accuracy stalls.',
     'Pre pruning settings: max_depth, min_samples_leaf, min_samples_split, max_leaf_nodes. Post pruning: cost complexity pruning with ccp_alpha, chosen by cross validation from cost_complexity_pruning_path.')}
{run('depth_overfit')}
<p>With depth 1, a single question, the test is already at 88.9 per cent. With 5 it reaches 91.2. After that it is perfect in training, 1.0, and in the test it goes back to 90.6. The last few questions were about Miller and Thursday.</p>
<p>It is worth looking at the number of leaves as well. From depth 8 onwards it stays at 16, even if one allows more. At this point each box is already pure, and there is nothing left to cut. On messy data with half a million rows this can be a hundred thousand leaves, and then such a tree not only is wrong more often but also no longer fits into the memory.</p>
<p>There are two remedies. Either one forbids it to grow too far from the start. Or one lets it grow and then goes at it with the pruning shears. The second is often better, since a question that looks useless at first sometimes only shows its value two questions later.</p>
{run('pruning')}
<p>Every leaf now costs something. A branch may stay if it saves more mistakes than it costs. Out of 16 leaves 6 are left, and the test climbs to 91.8 per cent. Smaller and better. In a garden that is no different.</p>
{note('The full tree has 16 leaves and 0.906 test accuracy. Cost complexity pruning picks &alpha; = 0.0088, keeps only 6 leaves and scores 0.918: a smaller tree that is also more accurate on new data.', 'tip')}
{fx('Cost complexity', 'R<sub>&alpha;</sub>(T) = R(T) + &alpha; |T|', 'Training error plus a price &alpha; per leaf. Larger &alpha; gives a smaller tree.', key=True)}
''', kw=['overfitting', 'max_depth', 'min_samples_leaf', 'pruning', 'cost complexity pruning', 'ccp_alpha'])

K.lesson('regress', 'Regression trees', f'''
<h3>The stairs up the hill</h3>
<p>At a car park there is a sign. Up to 1 hour 2 euros, up to 3 hours 5 euros, up to 6 hours 8 euros, above that 12. Nobody pays 3.47. There are only steps.</p>
<p>A tree that predicts numbers is just such a sign. In every leaf there is one fixed number, the average of everybody who ended up there. So its prediction is never a slope. It is always a staircase.</p>
{wwh('A <b>regression tree</b> predicts a number: each leaf predicts the <b>mean</b> of the training targets that land in it. Splits are chosen to reduce the squared error instead of the Gini impurity.',
     'Regression trees capture jumps and thresholds, such as "price rises sharply above 100 square metres", that a straight line cannot. They are also the trees inside gradient boosting.',
     'Use DecisionTreeRegressor. The prediction is a <b>step function</b>: flat inside each leaf, jumping at each cut. A deeper tree gives more, smaller steps.')}
{run('regression_tree')}
<p>The true curve is a wave. With one question the tree only knows two numbers. 0.59 for everything on the left and minus 0.7 for everything on the right. At 0.5, 1.5 and 3.0 the same comes out, although the wave is quite different there. With depth 5 there are 23 steps, and from a distance it nearly looks like a curve again.</p>
<p>How does it decide where a step begins? In the same way as before, only with a different measure. It looks for the cut after which the numbers on the left are as close together as possible, and those on the right too. At the car park this would be the hour after which people suddenly pay differently. If there is a real jump somewhere in your data, a price limit, an age limit, a threshold in a law, then a tree finds it to the exact place. A straight line would smooth it over and never tell you.</p>
<p>And a tree never goes beyond the edge. If the most expensive flat in the training data cost 500, then there is no leaf with 510. A tree that is trained on house prices from 2015 will still be saying the prices of 2015 in 2040.</p>
{note('With depth 1 the tree knows only two numbers (0.59 and &minus;0.7), so 0.5, 1.5 and 3.0 all get the same prediction. Depth 5 has 23 steps and follows the sine curve closely, including some of its noise. A tree can never predict outside the range of the training targets, so it cannot extrapolate a trend.', 'exam')}
{fx('Leaf prediction (regression)', 'ŷ<sub>leaf</sub> = mean of y<sub>i</sub> in the leaf', 'Splits minimise &Sigma;(y &minus; ŷ<sub>leaf</sub>)<sup>2</sup>.', key=True)}
''', kw=['regression tree', 'DecisionTreeRegressor', 'step function', 'squared error split', 'extrapolation'])

K.lesson('importance', 'Feature importance', f'''
<h3>Who really held up the roof</h3>
<p>After a storm a house is still standing. Which of the pillars was the important one? One can go by how thick they are. Or one takes one out for a moment, in thought at any rate, and looks at whether anything sags.</p>
<p>With trees there are these two ways too. The first one adds up how much every column has contributed to tidying up. This falls out for free during the training. The second takes a column in the finished model and shuffles it. If the score hardly falls, nobody needed it.</p>
{wwh('Trees report a <b>feature importance</b> for each feature: the total impurity drop from all splits on that feature, scaled to add up to 1. <b>Permutation importance</b> instead measures how much the test score falls when one feature’s values are shuffled.',
     'Importances help explain a model and spot leaks. But impurity importance is measured on the training data and favours features with many distinct values, even pure noise.',
     'Read feature_importances_ for a quick look. For decisions, use sklearn.inspection.permutation_importance on held out data.')}
{run('importance')}
<p>The program has smuggled in a column that is pure dice throwing. By the first way it gets 0.009. That is little, but it is not nothing, and somebody could write a sentence about it in a report. By the second it gets minus 0.005. If one shuffles it, the model even becomes a tiny bit better. So it was not only useless but in the way.</p>
<p>The first way has a weakness that you should know. It loves columns with a great many different values. A customer number has a different value in each row, and so a tree can cut it wherever it likes. Something can always be found. So if the customer number is suddenly &ldquo;important&rdquo;, do not look for a deep reason.</p>
{note('One feature (worst concave points) carries 73% of the impurity importance. A column of pure random noise still gets 0.009 impurity importance because the full tree used it to split a few training points, while its permutation importance on test data is about 0 (&minus;0.005). Strobl and others (2007) documented this bias.', 'tip')}
''', kw=['feature importance', 'impurity importance', 'permutation importance', 'MDI', 'bias towards high cardinality'])

K.lesson('instability', 'Why one tree is not enough', f'''
<h3>A sneeze, and everything is different</h3>
<p>Do you remember the two cuts, 0.188 and 0.208? If a single student had been different, the tree would have begun with a different question. And if the first question is different, then everything after it is different.</p>
<p>That is as if a historian were to say: &ldquo;If it had not rained on that day, the war would have gone differently.&rdquo; With trees this is really so. They are nervous.</p>
{wwh('Trees are <b>unstable</b>: a small change in the training data can change the very first question, and with it the whole tree.',
     'High variance means a single tree’s predictions are noisy. This weakness is the reason ensembles exist: averaging many different trees cancels much of the noise.',
     'Train a tree on several bootstrap samples (rows drawn with replacement) and look at the root question. Supervised 3.2 averages such trees into a random forest.')}
{run('instability')}
<p>Five times the same data, only drawn slightly differently each time. Three different first questions come out, and between 12 and 19 leaves. Each of these trees is a sensible model. But if you stand in front of a board with the first one and explain that &ldquo;mean concave points&rdquo; is the most important thing in the world, then you should know that tomorrow it could be &ldquo;worst perimeter&rdquo;.</p>
<p>That sounds like a serious fault, and for a single tree it is. But somebody had the idea of turning it into a strength. If five trees make different mistakes, then let them vote. That is the next chapter.</p>
{note('Five bootstrap samples of the same data give three different root features and between 12 and 19 leaves. Each tree is a reasonable model, but they disagree. That disagreement is variance, and averaging removes it.', 'exam')}
{table(['Strength', 'Weakness'], [
    ['Easy to read and explain', 'High variance, unstable'],
    ['No scaling, handles mixed feature types', 'Axis parallel cuts, staircase for slanted boundaries'],
    ['Captures interactions and thresholds', 'Cannot extrapolate beyond the training targets'],
    ['Fast to train and predict', 'Greedy, so not the best possible tree'],
    ['Handles missing values (scikit-learn 1.3 and later)', 'Biased impurity importance']])}
''', kw=['instability', 'variance', 'bootstrap', 'ensembles', 'strengths and weaknesses'])

K.lesson('versus', 'Trees compared', f'''
<h3>The card, the sum and the neighbours</h3>
{versus('A decision tree next to models you know', ['', 'Decision tree', 'Logistic regression', 'KNN'], [
    ['Boundary', 'Axis parallel boxes', 'One straight line', 'Any shape'],
    ['Feature scaling', 'Not needed', 'Needed with a penalty', 'Needed'],
    ['Interactions', 'Found automatically', 'Only if added', 'Automatic'],
    ['Explaining a prediction', 'Follow the path of questions', 'Read the weights', 'Show the neighbours'],
    ['Variance', 'High', 'Low', 'High for small k'],
    ['Extrapolation', 'No', 'Yes', 'No']],
    'a single tree is the most readable model, and an ensemble of trees is usually the most accurate on tables.')}
<p>A tree does not need scaling. It does not mind if one column goes up to 1 and another up to a million. It only asks &ldquo;larger or smaller&rdquo;. It does not mind crooked distributions either, and it finds an &ldquo;it depends&rdquo; by itself, the wind that only counts if a ferry is coming.</p>
<p>In return it is bad at things that rise evenly. &ldquo;One euro more for every kilometre&rdquo; is one single weight for logistic or linear regression. For a tree it is a staircase with a hundred steps, and it has to learn each one separately.</p>
<p>There is a third thing in the table that people like to overlook, missing values and words. Many tree programs can deal with a hole in the table by sending it to whichever side it fits better. And a category with twenty values does not frighten them as much either. That is why trees are at home in the messy tables of offices, hospitals and warehouses, where nobody has prepared anything nicely.</p>
<p>One rule of thumb for practice. If somebody has to carry out the model by hand, or has to defend it in front of an authority, take a small tree. If only the number counts, take many of them.</p>
''', kw=['tree vs logistic regression', 'tree vs KNN', 'interpretability', 'axis parallel'])

K.lesson('maths', 'The maths, all in one place', f'''
<h3>Everything on one card</h3>
{fxs(fx('Gini impurity', 'G = 1 &minus; &Sigma;<sub>k</sub> p<sub>k</sub><sup>2</sup>', 'Two classes: G = 2p(1 &minus; p), maximum 0.5.', key=True),
     fx('Entropy', 'H = &minus;&Sigma;<sub>k</sub> p<sub>k</sub> log<sub>2</sub> p<sub>k</sub>', 'Two classes: maximum 1 bit at p = 0.5.', key=True),
     fx('Weighted impurity of a split', 'I<sub>split</sub> = (n<sub>L</sub>/n) I(L) + (n<sub>R</sub>/n) I(R)', 'Pick the split with the smallest value.', key=True),
     fx('Regression split', 'min &Sigma;<sub>i&isin;L</sub>(y<sub>i</sub> &minus; ȳ<sub>L</sub>)<sup>2</sup> + &Sigma;<sub>i&isin;R</sub>(y<sub>i</sub> &minus; ȳ<sub>R</sub>)<sup>2</sup>', 'Squared error around each side’s mean.'),
     fx('Cost complexity', 'R<sub>&alpha;</sub>(T) = R(T) + &alpha;|T|', 'Prune leaves until the price outweighs the gain.', key=True))}
{steps('Worked example: the best cut for hours studied', [
    'Eight students, 3 passed. Before splitting: p = 3/8, G = 1 &minus; 0.375<sup>2</sup> &minus; 0.625<sup>2</sup> = 0.469.',
    'Cut at 4.5: the left 4 students all failed, so G<sub>L</sub> = 0.',
    'The right 4 have 3 passes: G<sub>R</sub> = 1 &minus; 0.75<sup>2</sup> &minus; 0.25<sup>2</sup> = 0.375.',
    eq('weighted G = (4 &times; 0 + 4 &times; 0.375) / 8 = 0.1875'),
    'No other cut is lower, so the drop is 0.469 &minus; 0.188 = 0.281, as the program prints.'])}
<p>With this calculation there is one place where many go wrong. The two sides are not simply averaged. They are weighted. If there are 7 on the left and 1 on the right, the left one counts seven times as much. Otherwise the tree would always cut off a single point at the edge, since a pile with only one button is always perfectly pure.</p>
{deep('Why greedy, and what it costs', '<p>Finding the smallest tree that fits the data exactly is NP complete (Hyafil and Rivest, 1976), so every practical algorithm is greedy: it picks the best split now without looking ahead. Sometimes no single split helps but two together would, as in the XOR pattern, where the greedy tree can stop too early or choose a poor first split. CART (Breiman and others, 1984) builds binary trees with Gini or squared error and prunes with cost complexity. ID3 and C4.5 (Quinlan) use entropy, allow multiway splits on categories, and C4.5 uses the gain ratio to avoid favouring features with many values. Newer work such as optimal sparse trees (GOSDT, 2020) finds provably optimal small trees for modest data sizes.</p>')}
<h3>A second example: the vet&rsquo;s practice in Rauma</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small vet&rsquo;s practice near Rauma there are often forty people in the waiting room on a Monday morning. Henna, who works at the reception, has to decide who goes in first. Until now that has been a feeling. When she was ill for two weeks, there was chaos.</p>
<p>The vet, Oskari, takes the notes from two years, 3,100 animals. For each there is what was said at reception, and whether it really was urgent. A tree comes out of it. The first question is not &ldquo;Is it bleeding?&rdquo;, as everybody had expected. It is: &ldquo;Has it eaten since yesterday?&rdquo; Henna nods. &ldquo;I always ask that first.&rdquo;</p>
<p>The tree goes down to 14 levels. Oskari looks at the bottom. &ldquo;If the dog is older than 7.3 years and it is a Tuesday and the owner has a landline…&rdquo; He laughs and gets the shears out. Of 210 leaves 9 are left. In the test it is even slightly better than before.</p>
<p>The nine fit on one card. Henna sticks it next to the telephone. The substitute can work with it. And after a month something happens that would never have happened with a complicated model. A young vet says: &ldquo;Here it says that a cat that does not eat but drinks can wait. That&rsquo;s wrong. With tomcats that can be a blocked bladder.&rdquo; They look it up. In the data there were four such cases, too few for a branch of their own. They write it onto the card by hand.</p>
<p>With the next vote on new software somebody asks whether one could not have a neural network. It would be 2 per cent better. Oskari points to the handwritten line. &ldquo;And where do I write that then?&rdquo;</p>
<h3>A wrong belief: the first question shows the most important cause</h3>
<p>It is so tempting. The computer has examined everything and puts this question right at the top. So it must be the cause. But the first question is only the one that sorts best. The rooster crowing also sorts days and nights quite well. And with twin columns that say almost the same thing, only one gets to the top, and the other does not appear at all, although it is just as important. A tree shows how one can guess. It does not show how the world works.</p>
''', kw=['Gini formula', 'entropy formula', 'weighted impurity', 'regression split', 'cost complexity', 'CART', 'C4.5', 'NP complete'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the card to the forest</h3>
{ladder(
    '<p>A decision tree asks yes or no questions about the features until it reaches an answer. It picks each question so the groups become as pure as possible.</p>',
    '<p>Train and read trees with scikit-learn, compute Gini and entropy by hand, control depth and leaf size, prune with ccp_alpha, and use regression trees.</p>',
    '<p>Explain the bias of impurity importance, the instability and variance of trees, why greedy search is used, and how CART differs from C4.5.</p>',
    '<p>Study optimal decision trees, oblique trees that split on combinations of features, model trees with linear leaves, conditional inference trees that remove selection bias, and the theory linking tree depth to interaction order.</p>')}
<p>At first you follow a card with your finger. Then you calculate yourself which question should be at the top. After that you learn to take the shears. And finally you see that the nervousness of the tree was not a fault to be hidden, but the reason why a thousand of them together are so good.</p>
{grow('Read a tree and follow a prediction down its questions.',
      'Train, limit and prune trees, and compute impurity by hand.',
      'Analyse greedy search, importance bias and variance.')}
''', kw=['beginner', 'expert', 'optimal trees', 'oblique trees', 'model trees'])

lc(104, 'Maximum Depth of Binary Tree', 'maximum-depth-of-binary-tree', 'e', 'Depth is one more than the deeper child', 'An empty tree has depth 0. Otherwise the depth is 1 plus the larger depth of the two children. This is what max_depth limits in a decision tree.', TREE + r'''

def max_depth(root):
    if root is None:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))
''', [('max_depth(build([3, 9, 20, None, None, 15, 7]))', 3), ('max_depth(build([1, None, 2]))', 2)])
lc(112, 'Path Sum', 'path-sum', 'e', 'Subtract as you go down', 'Walk from the root, subtracting each value from the target. At a leaf, check whether what is left equals the leaf value. A decision tree prediction is also one root to leaf path.', TREE + r'''

def has_path_sum(root, target):
    if root is None:
        return False
    if root.left is None and root.right is None:
        return root.val == target
    rest = target - root.val
    return has_path_sum(root.left, rest) or has_path_sum(root.right, rest)
''', [('has_path_sum(build([5, 4, 8, 11, None, 13, 4, 7, 2, None, None, None, 1]), 22)', True), ('has_path_sum(build([1, 2, 3]), 5)', False)])
lc(102, 'Binary Tree Level Order Traversal', 'binary-tree-level-order-traversal', 'm', 'A queue, one level at a time', 'Keep a queue of the nodes on the current level. Record their values, then replace the queue with all their children. This breadth first order is how the animation grows the tree.', TREE + r'''

def level_order(root):
    if root is None:
        return []
    result = []
    level = [root]
    while level:
        result.append([node.val for node in level])
        nxt = []
        for node in level:
            if node.left:
                nxt.append(node.left)
            if node.right:
                nxt.append(node.right)
        level = nxt
    return result
''', [('level_order(build([3, 9, 20, None, None, 15, 7]))', [[3], [9, 20], [15, 7]]), ('level_order(build([]))', [])])
lc(700, 'Search in a Binary Search Tree', 'search-in-a-binary-search-tree', 'e', 'Go left or right by one comparison', 'At each node compare the value: smaller goes left, larger goes right. Each comparison is one yes or no question, exactly like a decision tree prediction.', TREE + r'''

def search_bst(root, val):
    node = root
    while node is not None and node.val != val:
        if val < node.val:
            node = node.left
        else:
            node = node.right
    return node
''', [('search_bst(build([4, 2, 7, 1, 3]), 2).val', 2), ('search_bst(build([4, 2, 7, 1, 3]), 5) is None', True)])
lc(108, 'Convert Sorted Array to Binary Search Tree', 'convert-sorted-array-to-binary-search-tree', 'e', 'Split at the middle', 'Make the middle value the root, then build the left half and the right half the same way. Splitting into two balanced halves is what a good first question does.', TREE + r'''

def sorted_array_to_bst(nums):
    if not nums:
        return None
    mid = len(nums) // 2
    root = TreeNode(nums[mid])
    root.left = sorted_array_to_bst(nums[:mid])
    root.right = sorted_array_to_bst(nums[mid + 1:])
    return root


def inorder(root):
    if root is None:
        return []
    return inorder(root.left) + [root.val] + inorder(root.right)
''', [('inorder(sorted_array_to_bst([-10, -3, 0, 5, 9]))', [-10, -3, 0, 5, 9]), ('sorted_array_to_bst([1, 3]).val', 3)])
lc(257, 'Binary Tree Paths', 'binary-tree-paths', 'e', 'Carry the path down', 'Walk down carrying the path so far. At a leaf, save it. Every root to leaf path of a decision tree is one readable rule, such as "petal width &gt; 0.8 and petal width &le; 1.75 means versicolor".', TREE + r'''

def binary_tree_paths(root):
    paths = []

    def walk(node, path):
        if node is None:
            return
        path = path + [str(node.val)]
        if node.left is None and node.right is None:
            paths.append("->".join(path))
        walk(node.left, path)
        walk(node.right, path)

    walk(root, [])
    return paths
''', [('binary_tree_paths(build([1, 2, 3, None, 5]))', ['1->2->5', '1->3']), ('binary_tree_paths(build([1]))', ['1'])])

K.lesson('leetcode', 'LeetCode practice', leet('<p>A decision tree is a binary tree. These problems practise walking trees: depth, root to leaf paths, level by level traversal, searching with one comparison per level, building a balanced tree by splitting at the middle, and listing every path as a rule. Each solution includes a small helper that builds a tree from a LeetCode style list. The page gives only a hint. Solve on LeetCode first, then compare with the downloadable solution.</p>'),
         kw=['LeetCode', 'binary tree', 'depth', 'paths', 'breadth first search', 'binary search tree'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A tree asks questions, always the one that tidies up most. Left to itself it learns everything by heart, so prune it. For numbers it builds stairs. It needs no scaling and can be read by anybody. It is nervous. And the first question is not the cause.</p>
{recap([
    'A <b>decision tree</b> predicts with a chain of yes or no questions. Leaves hold a class or the mean target.',
    'Each split minimises the weighted <b>Gini impurity</b> or <b>entropy</b>. The drop in entropy is the information gain.',
    'Training is greedy: best split at the root, then repeat in each branch.',
    'Unlimited trees overfit. Limit max_depth or min_samples_leaf, or prune with ccp_alpha chosen by cross validation.',
    'Regression trees give step functions and cannot extrapolate.',
    'Impurity importance is biased towards noisy, many valued features. Prefer permutation importance on test data.',
    'Trees are unstable (high variance). Averaging many trees fixes that.'],
    'Supervised 3.2 builds random forests: many trees on bootstrap samples with random features, averaged.')}
<p>Something for today: write a card with at most five questions for &ldquo;Do I take the umbrella with me?&rdquo; or &ldquo;What do we cook tonight?&rdquo; Give it to somebody in your family and have them decide with it for a week. Every time it is wrong, note down which question was missing. You are training a tree, just very slowly.</p>
{files('Three tasks: Gini impurity, entropy, and the best cut point on one feature.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A leaf of a classification tree predicts', ['The mean of all data', 'The majority class of its training points', 'A random class', 'The root feature'], 1, 'Vote inside the leaf.', 'Each leaf predicts its majority class.')
K.quiz('e', 'The Gini impurity of a group with only one class is', ['1', '0.5', '0', 'Undefined'], 2, 'Pure.', '1 &minus; 1<sup>2</sup> = 0.')
K.quiz('e', 'Decision trees need feature scaling', ['Always', 'Never, splits only compare values', 'Only for regression', 'Only with entropy'], 1, 'Thresholds.', 'Scaling does not change the order of values.')
K.quiz('e', 'A regression tree leaf predicts', ['The median always', 'The mean of the targets in the leaf', 'A straight line', 'The largest target'], 1, 'Squared error.', 'The mean minimises the squared error.')
K.quiz('m', 'Growing a tree until every leaf is pure usually gives', ['Underfitting', 'Overfitting', 'Perfect test accuracy', 'A linear model'], 1, 'Memorising.', 'Training accuracy 1.0, worse test accuracy.')
K.quiz('m', 'Information gain is', ['The parent entropy minus the weighted child entropy', 'The number of leaves', 'The depth', 'The Gini of the root'], 0, 'Drop in impurity.', 'IG = H(parent) &minus; &Sigma;(n<sub>c</sub>/n)H(c).')
K.quiz('m', 'Increasing ccp_alpha makes the pruned tree', ['Larger', 'Smaller', 'Unchanged', 'Deeper'], 1, 'Price per leaf.', 'Each leaf costs &alpha;, so fewer leaves survive.')
K.quiz('m', 'Why do trees struggle with a diagonal boundary?', ['They cannot use two features', 'Splits are parallel to the axes, so they need a staircase', 'They need scaling', 'They are linear'], 1, 'Look at the cuts.', 'Many small axis parallel steps approximate the slanted line.')
K.quiz('m', 'A random noise column gets some impurity importance because', ['sklearn adds it on purpose', 'Deep trees split on it to fit a few training points', 'Noise is always useful', 'Importance is random'], 1, 'Measured on training data.', 'Permutation importance on test data shows it is useless.')
K.quiz('h', 'Two bootstrap samples give trees with different root splits. This shows trees have', ['High bias', 'High variance', 'No parameters', 'Calibrated outputs'], 1, 'Sensitivity to data.', 'Averaging many trees reduces this variance.')
K.quiz('h', 'A regression tree trained on house prices from 100k to 900k predicts for a huge new house', ['Above 900k if the trend continues', 'At most 900k, a leaf mean', 'A negative value', 'An error'], 1, 'Leaves are means.', 'Trees cannot extrapolate beyond the training targets.')
K.quiz('h', 'Why are practical tree learners greedy?', ['Greedy trees are always optimal', 'Finding the optimal tree is NP complete', 'Greedy uses less memory only', 'Because of Gini'], 1, 'Hyafil and Rivest.', 'Exhaustive search over trees is infeasible.')
K.quiz('x', 'In the style of a CMU 10-601 exam: on the XOR pattern (class 1 when exactly one of two binary features is 1), the first greedy split gives an information gain of', ['1 bit', '0 bits', '0.5 bits', '2 bits'], 1, 'Each feature alone tells nothing.', 'Each child is still 50/50, so the gain is 0 even though depth 2 solves it.')
K.quiz('x', 'In the style of a Stanford CS229 exam: for two classes, Gini and entropy as functions of p are both', ['Linear', 'Concave and maximal at p = 0.5', 'Convex', 'Increasing'], 1, 'Peak in the middle.', 'Concavity ensures any split never increases the weighted impurity.')

K.calc('e', '5 yes and 5 no. Gini impurity?', '0.5', '1 &minus; &Sigma;p<sup>2</sup>.', ['p = 0.5 for each.', '0.25 + 0.25 = 0.5.', eq('1 &minus; 0.5 = 0.5')], check=0.5)
K.calc('e', '8 yes and 2 no. Gini impurity?', '0.32', 'Shares 0.8 and 0.2.', ['0.8<sup>2</sup> = 0.64.', '0.2<sup>2</sup> = 0.04.', eq('1 &minus; 0.68 = 0.32')], check=0.32)
K.calc('e', 'Entropy (bits) of a 50/50 group?', '1', '&minus;&Sigma;p log<sub>2</sub>p.', ['Each term: 0.5 &times; log<sub>2</sub> 0.5 = &minus;0.5.', 'Two terms add to &minus;1.', eq('H = 1')], check=1)
K.calc('m', 'Entropy (bits) with p = 0.25, 3 decimals?', '0.811', 'Two terms.', ['&minus;0.25 log<sub>2</sub> 0.25 = 0.5.', '&minus;0.75 log<sub>2</sub> 0.75 = 0.311.', eq('0.5 + 0.311 = 0.811')], check=0.811)
K.calc('m', 'Split of 8: left 4 pure, right 4 with Gini 0.375. Weighted Gini?', '0.1875', 'Weight by size.', ['Left: 4 &times; 0 = 0.', 'Right: 4 &times; 0.375 = 1.5.', eq('1.5 / 8 = 0.1875')], check=0.1875)
K.calc('m', 'Parent entropy 1. Two equal halves each with entropy 0.811. Information gain, 3 decimals?', '0.189', 'Parent minus weighted children.', ['Weighted children: 0.5 &times; 0.811 + 0.5 &times; 0.811 = 0.811.', '1 &minus; 0.811.', eq('0.189')], check=0.189)
K.calc('m', 'A full binary tree of depth 3. Number of leaves?', '8', '2<sup>depth</sup>.', ['Depth 1: 2 leaves.', 'Each level doubles.', eq('2<sup>3</sup> = 8')], check=8)
K.calc('h', 'A regression leaf holds targets 3, 5 and 10. Prediction?', '6', 'Mean.', ['Sum 18.', '3 targets.', eq('18 / 3 = 6')], check=6)
K.calc('h', 'Cost complexity with training error 0.1, &alpha; = 0.01 and 6 leaves?', '0.16', 'R + &alpha;|T|.', ['&alpha;|T| = 0.06.', 'Add R = 0.1.', eq('0.16')], check=0.16)
K.calc('x', 'In the style of an MIT 6.036 problem: 100 rows with distinct values and 5 numeric features. How many candidate splits does the root search check?', '495', 'n &minus; 1 per feature.', ['99 midpoints per feature.', '5 features.', eq('5 &times; 99 = 495')], check=495)

K.assign('gini', 'e', 'Gini impurity',
         '<p>Write <code>gini(labels)</code> for a list of class labels. Return 1 &minus; &Sigma;p<sub>k</sub><sup>2</sup>, rounded to 4 decimals, and 0.0 for an empty list.</p>',
         '''
def gini(labels):
    # your code here
    pass
''', [('gini(["a", "a", "b", "b"])', 0.5), ('gini(["a", "a", "a"])', 0.0), ('gini(["a", "b", "c"])', 0.6667)],
         '''
def gini(labels):
    if not labels:
        return 0.0
    counts = {}
    for c in labels:
        counts[c] = counts.get(c, 0) + 1
    total = 0.0
    for k in counts.values():
        total = total + (k / len(labels)) ** 2
    return round(1 - total, 4)
''', 'Count each class, then subtract the squared shares from 1.', '<p>Three equal classes give 1 &minus; 3 &times; (1/3)<sup>2</sup> = 0.667.</p>')
K.assign('entropy', 'm', 'Entropy in bits',
         '<p>Write <code>entropy(labels)</code> that returns &minus;&Sigma;p<sub>k</sub> log<sub>2</sub> p<sub>k</sub>, rounded to 4 decimals.</p>',
         '''
import math


def entropy(labels):
    # your code here
    pass
''', [('entropy(["y", "y", "n", "n"])', 1.0), ('entropy(["y", "y", "y", "n"])', 0.8113), ('entropy(["a", "a"])', 0.0)],
         '''
import math


def entropy(labels):
    counts = {}
    for c in labels:
        counts[c] = counts.get(c, 0) + 1
    h = 0.0
    for k in counts.values():
        p = k / len(labels)
        h = h - p * math.log2(p)
    return round(h, 4) + 0.0
''', 'Count, turn counts into shares, add &minus;p log<sub>2</sub> p.', '<p>A pure group has entropy 0 and a 50/50 group 1 bit.</p>')
K.assign('bestcut', 'h', 'The best cut on one feature',
         '<p>Write <code>best_cut(xs, ys)</code>. xs are numbers, ys are their class labels. Try the midpoint between every pair of neighbouring distinct sorted values. Return the cut with the lowest weighted Gini impurity (left is x &lt; cut). If two cuts tie, return the smaller one.</p>',
         '''
def best_cut(xs, ys):
    # your code here
    pass
''', [('best_cut([1, 2, 3, 4, 5, 6, 7, 8], ["n", "n", "n", "n", "y", "n", "y", "y"])', 4.5), ('best_cut([1, 2, 6, 7], ["a", "a", "b", "b"])', 4.0), ('best_cut([3, 1, 2], ["b", "a", "b"])', 1.5)],
         '''
def impurity(labels):
    if not labels:
        return 0.0
    counts = {}
    for c in labels:
        counts[c] = counts.get(c, 0) + 1
    return 1 - sum((k / len(labels)) ** 2 for k in counts.values())


def best_cut(xs, ys):
    values = sorted(set(xs))
    best = None
    best_score = None
    for i in range(1, len(values)):
        cut = (values[i - 1] + values[i]) / 2
        left = [ys[j] for j in range(len(xs)) if xs[j] < cut]
        right = [ys[j] for j in range(len(xs)) if xs[j] >= cut]
        score = (len(left) * impurity(left) + len(right) * impurity(right)) / len(xs)
        if best_score is None or score < best_score - 1e-12:
            best = cut
            best_score = score
    return best
''', 'Sort the distinct values, try each midpoint, and keep the lowest weighted Gini.', '<p>The first test is the chapter’s hours studied example. The third shows the values do not need to be sorted.</p>')

K.must('Model', 'A chain of yes or no questions. Leaf = majority class (classification) or mean (regression). No scaling needed.')
K.must('Impurity', 'Gini 1 &minus; &Sigma;p<sup>2</sup>, entropy &minus;&Sigma;p log<sub>2</sub>p. Split minimises (n<sub>L</sub>/n)I(L) + (n<sub>R</sub>/n)I(R). IG = drop in entropy.')
K.must('Overfitting', 'Full trees memorise. Use max_depth, min_samples_leaf, max_leaf_nodes, or ccp_alpha from cost_complexity_pruning_path with CV.')
K.must('Regression', 'Step function, minimises squared error, cannot extrapolate.')
K.must('Importance', 'feature_importances_ (impurity, biased to many valued features). permutation_importance on test data is safer.')
K.must('Weakness', 'High variance, axis parallel cuts, greedy. Fixed by ensembles: forests (3.2) and boosting (3.3).')

T = K.topic(
    slug='ml-trees', topic='ml-trees', step=(3, 'Trees and ensembles', 'ml-s3', 'Ask the data a chain of yes or no questions, then combine hundreds of such trees into the strongest models for tables.', 'Intermediate'),
    title='Decision trees: a chain of yes or no questions', short='Decision trees', badge='3.1', minutes=55,
    lead='Learn how a decision tree chooses its questions with Gini impurity and entropy, why full trees overfit and how pruning helps, regression trees, feature importance and its traps, and why one tree is unstable.',
    desc='decision tree, CART, Gini impurity, entropy, information gain, best split, greedy algorithm, max_depth, min_samples_leaf, cost complexity pruning, ccp_alpha, regression tree, step function, feature importance, permutation importance, instability, variance, export_text.',
    summary='Questions chosen by Gini and entropy, overfitting and pruning, regression trees, feature importance, and instability.',
    keywords=['decision tree', 'Gini impurity', 'entropy', 'information gain', 'pruning', 'ccp_alpha', 'regression tree', 'feature importance', 'CART', 'DecisionTreeClassifier'],
    recap='<p>A tree asks the most informative question first and repeats. It is readable and needs no scaling, but it overfits and wobbles unless you limit or average it.</p>',
    added='2026-11-13', leet=leet_items())
