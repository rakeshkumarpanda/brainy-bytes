# Supervised 2.2: k nearest neighbours. Checked against James, Witten, Hastie and Tibshirani, An Introduction to
# Statistical Learning (2nd edition) chapters 2.2.3 and 4.7.6, Hastie, Tibshirani and Friedman, The Elements of
# Statistical Learning chapter 13.3, Cover and Hart, Nearest Neighbor Pattern Classification (IEEE Trans. Information
# Theory, 1967), Beyer and others, When Is Nearest Neighbor Meaningful? (ICDT 1999), and the scikit-learn 1.8 user
# guide section 1.6 (nearest neighbours).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items
from mlkit import link

chapter('ml-knn')
K = Kit()

K.code('knn_by_hand', r'''
import math

# (height_cm, weight_kg) -> T-shirt size
people = [((158, 58), "M"), ((160, 59), "M"), ((163, 61), "M"), ((165, 64), "L"),
          ((168, 66), "L"), ((170, 68), "L"), ((160, 64), "L"), ((163, 59), "M")]
new = (161, 61)

distances = []
for (h, w), size in people:
    d = math.sqrt((h - new[0]) ** 2 + (w - new[1]) ** 2)
    distances.append((round(d, 2), size))
distances.sort()
print("sorted distances:", distances)

k = 3
votes = {}
for d, size in distances[:k]:
    votes[size] = votes.get(size, 0) + 1
print("votes of the", k, "nearest:", votes)
print("prediction:", max(votes, key=votes.get))
''')

K.code('choose_k', r'''
from sklearn.datasets import make_moons
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier

X, y = make_moons(n_samples=300, noise=0.35, random_state=0)
for k in [1, 3, 7, 15, 31, 101]:
    model = KNeighborsClassifier(n_neighbors=k)
    train = model.fit(X, y).score(X, y)
    cv = cross_val_score(model, X, y, cv=5).mean()
    print("k =", str(k).rjust(3), " training accuracy", round(train, 3), " cross validated", round(cv, 3))
''')

K.code('distance_metrics', r'''
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

a = np.array([1.0, 2.0, 3.0])
b = np.array([2.0, 4.0, 6.5])

print("Euclidean (L2):", round(np.sqrt(np.sum((a - b) ** 2)), 3))
print("Manhattan (L1):", round(np.sum(np.abs(a - b)), 3))
print("Chebyshev (max):", round(np.max(np.abs(a - b)), 3))
for p in [1, 2, 3]:
    print("Minkowski p =", p, ":", round(np.sum(np.abs(a - b) ** p) ** (1 / p), 3))
print("cosine similarity:", round(cosine_similarity([a], [b])[0, 0], 4), " (same direction, so close to 1)")
''')

K.code('knn_regression', r'''
import numpy as np
from sklearn.model_selection import KFold, cross_val_score
from sklearn.neighbors import KNeighborsRegressor

rng = np.random.default_rng(0)
x = np.sort(rng.uniform(0, 10, 80)).reshape(-1, 1)
y = np.sin(x.ravel()) + rng.normal(0, 0.2, 80)

for weights in ["uniform", "distance"]:
    model = KNeighborsRegressor(n_neighbors=7, weights=weights)
    score = cross_val_score(model, x, y, cv=KFold(5, shuffle=True, random_state=0), scoring="r2").mean()
    print(weights.ljust(8), "weights, cross validated R2:", round(score, 3))
model = KNeighborsRegressor(n_neighbors=7).fit(x, y)
print("prediction at x = 1.6:", round(model.predict([[1.6]])[0], 3), " true sin(1.6) =", round(np.sin(1.6), 3))
''')

K.code('curse_of_dimensions', r'''
import numpy as np

rng = np.random.default_rng(1)
for dims in [2, 10, 100, 1000]:
    points = rng.uniform(0, 1, (500, dims))
    query = rng.uniform(0, 1, dims)
    d = np.sqrt(((points - query) ** 2).sum(axis=1))
    print("dimensions", str(dims).rjust(4), " nearest", round(d.min(), 2), " farthest", round(d.max(), 2),
          " ratio", round(d.min() / d.max(), 3))
''')

K.code('similar_items', r'''
import numpy as np
from sklearn.neighbors import NearestNeighbors

movies = np.array([[9, 1, 0], [8, 2, 1], [1, 9, 8], [0, 8, 9], [5, 5, 5]])   # action, romance, drama scores
names = ["Fast Cars", "Big Chase", "Love Letters", "Rainy Days", "Mixed Bag"]

nn = NearestNeighbors(n_neighbors=3).fit(movies)
dist, idx = nn.kneighbors([movies[0]])
print("most similar to", names[0], ":", [names[i] for i in idx[0][1:]], " distances", np.round(dist[0][1:], 2).tolist())
''')

K.code('knn_grid_search', r'''
from sklearn.datasets import load_wine
from sklearn.model_selection import GridSearchCV
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
pipe = Pipeline([("scale", StandardScaler()), ("knn", KNeighborsClassifier())])
grid = GridSearchCV(pipe, {"knn__n_neighbors": [1, 3, 5, 7, 9, 15], "knn__weights": ["uniform", "distance"], "knn__p": [1, 2]}, cv=5)
grid.fit(X, y)
print("best settings:", grid.best_params_)
print("best cross validated accuracy:", round(grid.best_score_, 3))
''')

K.lesson('idea', 'Ask the neighbours', f'''
<h3>The mushroom in the basket</h3>
<p>Somebody comes back from the forest with a basket and holds up a mushroom that he does not know. His grandmother has been collecting for sixty years. She turns it round and says: &ldquo;Show me the others.&rdquo; Then she lays it next to those that she does know. This one looks very similar, and this one too, and that one almost. &ldquo;All three are chanterelles. So this one is a chanterelle as well.&rdquo;</p>
<p>She has not named a rule. She has not said anything about gills or the shape of the stem. She has only compared, and trusted that things that look alike are alike.</p>
<p>This is the oldest method in the world, and in machine learning it is called k nearest neighbours, KNN for short. For a new case one looks for the <code>k</code> most similar old ones and asks them. If it is about a kind, they vote. If it is about a number, one takes the average.</p>
<p>(With real mushrooms please do not do this at home. A poisonous one can look like an edible one, and one wrong vote is enough. We will come back to this weakness.)</p>
{viz('mlknn')}
<p>In the animation a new point lies in the middle between A and B. Go through step by step. From the new point the distances to all the others are measured, all of them, without exception. Then they are sorted. Then the nearest three are allowed to vote. Change <code>k</code> to 1 and see whether the answer flips. Then to 9, where nearly everybody has a say. Then drag the point somewhere else by typing in different numbers.</p>
{wwh('<b>k nearest neighbours</b> (KNN) predicts the class of a new example by finding the k training examples closest to it and taking a majority vote. For numbers, it averages their values instead.',
     'It needs no training and makes no assumption about the shape of the boundary, so it can follow any pattern if there is enough data. It is easy to explain ("these 5 similar customers all left") and it is the idea behind recommendation ("people similar to you liked...") and similarity search.',
     'Store all the training examples. For a new point, compute its distance to every stored example, sort, keep the k smallest, and vote. The two choices that matter are k and the distance measure, and the features must be scaled so that no feature dominates the distance.')}
{run('knn_by_hand')}
<p>Eight people with their height, their weight and the size of their T-shirt. Somebody new is 161 centimetres tall and weighs 61 kilograms. The three nearest are at distances of 2.0, 2.24 and 2.83, and all three wear M. So M.</p>
<p>But look at the fourth in the list, 3.16, an L. It is only slightly further away. If two of the three had been an L, the answer would have been different. The method has no idea how close it was. It only counts hands.</p>
<p>And notice what is missing from this program. There is no training. No learning, no weights, no loss. The &ldquo;model&rdquo; is the list of eight people itself. This is why it is also called a lazy method. It does all of its work only when somebody asks.</p>
{scene('choosing a restaurant in a new town', '<p>You do not know the town, so you ask the five people standing closest to you which restaurant is good. If four say "the dosa place", you go there. You did not build any theory of food, you just trusted the nearest opinions. KNN works exactly like that.</p>')}
{src('James, Witten, Hastie and Tibshirani, An Introduction to Statistical Learning chapters 2.2.3 and 4.7.6, Hastie, Tibshirani and Friedman, The Elements of Statistical Learning chapter 13.3, Cover and Hart (1967), Beyer and others (1999), and the scikit-learn 1.8 user guide section 1.6.')}
''', kw=['k nearest neighbours', 'KNN', 'majority vote', 'lazy learning', 'instance based learning', 'distance'])

K.lesson('k', 'Choosing k', f'''
<h3>How many people do you ask</h3>
<p>You are in an unfamiliar town and want to know which way it is to the station. If you ask one person, you get a clear answer. But perhaps it is a tourist too. If you ask seven, one wrong answer does not matter, the others outvote it. If you ask the whole town, you will hear what people on the other side of the river think about your question, and that has nothing more to do with you.</p>
<p>So <code>k</code> is the question of how many people you ask. It is the only real screw that this method has.</p>
{viz('mlkregions')}
<p>The second animation colours the whole area according to who would win there. With <code>k = 1</code> it looks like a map after a hundred years of border disputes. Small islands everywhere, every single odd point has its own little kingdom. With larger <code>k</code> the borders become smooth. With a very large one they become too simple. Watch the two numbers while it does so. The one for the training is at 100 per cent right at the start, and it is a lie.</p>
{wwh('<b>k</b> is the number of neighbours that vote. Small k follows the training data closely, large k smooths it.',
     'k = 1 always gets 100% on the training data, because every point is its own nearest neighbour, but it copies every noisy point (overfitting). A very large k ignores local patterns and predicts the majority class everywhere (underfitting).',
     'Try a range of k values with cross validation and pick the best. For two classes use an odd k to avoid ties. A rule of thumb starting point is k &asymp; &radic;n, but always check with cross validation.')}
{run('choose_k')}
<p>Why a lie? With <code>k = 1</code> you ask each point: &ldquo;Who is your nearest neighbour?&rdquo; And the answer is: &ldquo;I am.&rdquo; So it is always right. This says nothing. In the honest test it is 86 per cent. With seven it is 91.3, that is the best value here. With 101 of the 300 points it goes down to 82.</p>
<p>For two classes one likes to take an odd number, 3, 5 or 7. Then there is no draw. That is not a deep law, it only saves an argument.</p>
<p>The right column also shows something comforting. Between 7 and 31 hardly anything changes, 91.3, 90.7, 90.7. So you do not have to hit the perfect number. It is enough to stay out of the two ditches at the side. If somebody spends a day on the question of whether 9 or 11 is better, they could have spent that day on better data.</p>
<p>As a first guess many people take the square root of the number of examples. With 300 rows that is about 17. This is no law either, but it is a sensible place from which to start looking in both directions.</p>
{note('In the program, k = 1 scores 1.0 on training data but only 0.86 in cross validation. The best is around k = 7 (0.913), and k = 101 underfits (0.82). Training accuracy is useless for choosing k.', 'exam')}
''', kw=['choosing k', 'k = 1', 'overfitting', 'underfitting', 'bias variance', 'odd k', 'cross validation'])

K.lesson('distance', 'Distance measures and scaling', f'''
<h3>What does near mean</h3>
<p>Two people can argue for a long time about whether two things are similar, and both can be right. A lemon and a banana are similar in colour. A lemon and an orange are similar in taste. As long as nobody says what it is about, the word similar is empty.</p>
<p>A flat is 300 metres from the school. As the crow flies. There is a railway line in between, and the next bridge is two kilometres away. Is the school near?</p>
<p>Everything in this method depends on what one means by near. There is no learning that could later put a bad measure right. The measure is the model.</p>
<p>Think of a few everyday cases. If you want to find people with a similar taste in music, the number of songs they have heard is unimportant, the direction counts, so the cosine. If you want to compare two addresses in a city, take the taxi. If you want to compare two parts from a machine and a single dimension that is off makes the part useless, then take the greatest single difference. The question is always: when would a human being say that these two are alike?</p>
{wwh('KNN needs a <b>distance</b>. <b>Euclidean</b> is the straight line, <b>Manhattan</b> adds the differences along each axis (city blocks), <b>Minkowski</b> with power p covers both, and <b>cosine</b> compares directions and ignores length.',
     'The distance decides who counts as a neighbour. Euclidean suits measurements in comparable units, Manhattan is less sensitive to one big difference, and cosine suits text and other count vectors where length means "longer document", not "different topic".',
     'Pick the metric that matches what "similar" means for your data. Always scale numeric features first (StandardScaler): income in thousands would swamp age in years. In scikit-learn, set metric and p in KNeighborsClassifier.')}
{run('distance_metrics')}
<p>The same two points, measured in several ways. 4.153 as the crow flies, 6.5 along the streets, 3.5 if one only counts the greatest single difference. And 0.9993 for the direction, so practically the same. All are correct. Which one is good depends on what you want to compare.</p>
<p>The three lines with <code>p</code> show that crow and taxi are basically the same formula, in which only one number is different. The larger <code>p</code>, the more the largest single difference decides.</p>
{fxs(fx('Minkowski distance', 'd(a, b) = (&Sigma; |a<sub>i</sub> &minus; b<sub>i</sub>|<sup>p</sup>)<sup>1/p</sup>', 'p = 1 Manhattan, p = 2 Euclidean, p &rarr; &infin; Chebyshev (largest difference).', key=True),
     fx('Cosine similarity', 'cos(a, b) = a&middot;b / (||a|| ||b||)', '1 means the same direction. Cosine distance = 1 &minus; cos.', key=True))}
<p>And now something that you must not forget with this method. Imagine that you are comparing people by height in metres and income in euros. Two people with a difference of 30 centimetres, a giant and a small person, are &ldquo;0.3&rdquo; apart. Two people with 100 euros of difference in income are &ldquo;100&rdquo; apart. For the method the height simply does not exist.</p>
{note('Foundations 3.2 showed scaling raise KNN accuracy on the wine data from 0.691 to 0.949. Scaling is not optional for KNN.', 'warn')}
''', kw=['Euclidean distance', 'Manhattan distance', 'Minkowski', 'Chebyshev', 'cosine similarity', 'feature scaling', 'metric'])

K.lesson('regress', 'KNN for numbers and weighted votes', f'''
<h3>What will the house cost</h3>
<p>An estate agent has to value a house. She does not open a book of formulas. She looks at what was sold in the surrounding area last year. &ldquo;The one across the road, 310. Two doors down, 295. The one on the corner was 340, but it has a large garden.&rdquo; Then she takes the middle, and she trusts the one across the road more than the one on the corner.</p>
<p>That is KNN for numbers. Average instead of vote. And the second half of her sentence is the refinement: whoever is nearer gets more weight.</p>
{wwh('<b>KNeighborsRegressor</b> predicts a number as the average of the k nearest targets. With <b>weights="distance"</b>, closer neighbours count more (weight 1/d) in both classification and regression.',
     'Many targets are numbers (price, temperature). Distance weighting also helps when the k neighbours are at very different distances: the one right next to the new point should matter more than one far away.',
     'Find the k nearest, then average their targets, optionally weighted by 1/distance. The prediction curve is a smooth staircase that follows the data without any formula.')}
{run('knn_regression')}
<p>The data is a wavy line with a little noise. No straight line in the world could follow that. KNN does not mind, since it has no idea that there should be a line. At 1.6 it says 1.01, and the truth is 1.0.</p>
<p>Equal votes for everybody reach 0.848, with weights by distance it is 0.893. This makes sense at the edges and in curves especially. If one only has neighbours on one side, the near ones ought to count more.</p>
{fx('Weighted KNN prediction', 'ŷ = &Sigma; (1/d<sub>i</sub>) y<sub>i</sub> / &Sigma; (1/d<sub>i</sub>) over the k nearest', 'If some d<sub>i</sub> = 0, that point’s value is used directly.', key=True)}
<p>The difference between the two lines of output is also a small lesson about fairness. &ldquo;Everybody has one vote&rdquo; sounds just. But somebody who stands right next to the place knows more about it than somebody who can only just see it. In a vote about a kind it is the same. If two are very near and say A, and three are quite far away and say B, then with equal votes B wins, and with weights A does.</p>
<p>One thing this method can never do: say something that lies outside what it has seen. If the most expensive house in the list cost 500, then it will never say 510. An average cannot be larger than the largest value. The straight line from the first chapter could do that. Sometimes this is an advantage and sometimes a disaster.</p>
''', kw=['KNN regression', 'KNeighborsRegressor', 'distance weighting', 'weights distance', 'local average'])

K.lesson('curse', 'The curse of dimensionality', f'''
<h3>A very large, very empty house</h3>
<p>Imagine a corridor one hundred metres long with a hundred people in it. There is one about every metre. Everybody has a close neighbour.</p>
<p>Now a sports field, a hundred by a hundred metres, the same hundred people. It is already rather empty. The next one is about five or ten metres away.</p>
<p>Now a cube, a hundred metres high as well, and the hundred people float in it. One would have to shout to find anybody.</p>
<p>With every new direction there is more room, and the same number of people are lost in it. A table with a hundred columns has a hundred directions. This is what is called the curse of dimensionality.</p>
{wwh('In many dimensions, all points end up at almost the same distance from each other. The nearest neighbour is then hardly nearer than the farthest point, so "nearest" stops meaning "similar".',
     'KNN depends completely on distances. With hundreds of features, most of them noise, KNN gets slow and inaccurate.',
     'The program puts 500 random points in a cube and measures the nearest and farthest distance from a query point. In 2 dimensions the nearest is 30 times closer than the farthest. In 1,000 dimensions the ratio is 0.9: everything is about equally far. Fix it by selecting features or reducing dimensions (PCA, Unsupervised 2.1) before KNN.')}
{run('curse_of_dimensions')}
<p>Five hundred points each time. With two dimensions the nearest is 0.04 away and the farthest 1.06. That is a huge difference, &ldquo;near&rdquo; means something. With 1,000 dimensions the nearest is at 12.2 and the farthest at 13.53. Everybody is about equally far away from everybody. The question &ldquo;who is closest to me&rdquo; has an answer, but it does not mean anything any more.</p>
<p>This is the reason why with pictures and texts one does not simply use KNN on the raw numbers. First a network turns the picture into a short description of a few hundred numbers in which similar things really do lie next to each other. Then one looks for neighbours.</p>
{deep('How fast the data must grow', '<p>To keep a neighbourhood that holds a fraction r of uniform data in d dimensions, its side must be r<sup>1/d</sup> of the whole range. For r = 1% and d = 10 that is 0.63, so the "local" neighbourhood spans 63% of every feature’s range, which is not local at all. Keeping the same density needs data that grows exponentially in d. Beyer and others (1999) proved that for many distributions the ratio of farthest to nearest distance goes to 1 as d grows.</p>')}
''', kw=['curse of dimensionality', 'high dimensions', 'distance concentration', 'PCA before KNN', 'feature selection'])

K.lesson('search', 'Similarity search and tuning', f'''
<h3>More like this one</h3>
<p>&ldquo;People who liked this also liked…&rdquo; Behind this sentence there is the same question as with the grandmother and the mushroom. Only nobody votes. One simply wants to see the neighbours.</p>
{wwh('<b>NearestNeighbors</b> finds the k most similar items without predicting anything. It is the core of "more like this" features. Fast search structures (k-d tree, ball tree) and approximate methods (used in vector databases) avoid comparing against every item.',
     'Brute force KNN compares a query with all n items, which is too slow for millions of items or for answering many queries per second.',
     'k-d trees split the space into boxes so whole boxes can be skipped, and work well up to about 20 dimensions. For embeddings with hundreds of dimensions, approximate nearest neighbour indexes (HNSW, IVF) trade a tiny bit of accuracy for huge speed. For tuning, put the scaler and KNN in a Pipeline and search k, weights and p together with GridSearchCV.')}
{run('similar_items')}
<p>Five films, each with three numbers for action, romance and drama. The nearest to &ldquo;Fast Cars&rdquo; is &ldquo;Big Chase&rdquo; at 1.73. The next is &ldquo;Mixed Bag&rdquo; at 7.55. This second one is no longer really similar, it is only the least dissimilar. The method always gives you as many neighbours as you order, even when there are no more. That is why it is worth looking at the distance as well, and not only at the name.</p>
<p>If one has a hundred million songs and has to compare each of them for every question, it takes too long. So one builds signposts. &ldquo;The ones in this corner cannot possibly be close, do not even look there.&rdquo; The more modern signposts now and then overlook the very nearest one, but they find a very near one in a thousandth of the time. This is exactly what a vector database does, and it sits behind many of the assistants that look things up in documents.</p>
{run('knn_grid_search')}
<p>The last program turns all the screws at the same time. How many neighbours, equal or weighted, crow or taxi. 24 combinations with five tests each. The winner is quite unspectacular, 7 neighbours, crow, equal votes. 96.7 per cent. And do not overlook the fact that the scaler is in the pipe. Without it one would be adjusting the tuning of a guitar that is lying in the case.</p>
''', kw=['NearestNeighbors', 'similarity search', 'k-d tree', 'ball tree', 'approximate nearest neighbour', 'HNSW', 'vector database', 'GridSearchCV'])

K.lesson('versus', 'KNN compared', f'''
<h3>The lazy one, the hard-working one and the one with the questions</h3>
{versus('KNN against a trained model', ['', 'KNN', 'Logistic regression', 'Decision tree'], [
    ['Training time', 'None (just store)', 'Fast', 'Fast'],
    ['Prediction time', 'Slow: compare with all n examples', 'Very fast', 'Very fast'],
    ['Memory', 'Keeps the whole training set', 'One weight per feature', 'The tree'],
    ['Boundary', 'Any shape', 'Straight', 'Boxes'],
    ['Needs scaling', 'Yes, essential', 'Yes', 'No'],
    ['Many features', 'Suffers badly (curse of dimensionality)', 'Fine with a penalty', 'Fine'],
    ['Explanation', 'Shows similar examples', 'Weights and odds ratios', 'Rules']],
    'KNN is a great baseline and similarity tool for small, low dimensional, scaled data.')}
<p>The most important difference is in the first two rows of the table. Other models work hard once and are then fast for ever. KNN does nothing at first, and then has to go through the entire archive for every question. With 500 rows nobody notices that. With 50 million it is a problem.</p>
<p>In return it has something that no other has. If a new example comes along, you put it in the list, and that is it. It counts immediately. No new training. And you can always show why: &ldquo;Because of these three here.&rdquo; This is an explanation that anybody can check.</p>
''', kw=['KNN vs logistic regression', 'lazy vs eager learning', 'prediction cost', 'memory'])

K.lesson('maths', 'The maths, all in one place', f'''
<h3>Everything on one card</h3>
{fxs(fx('KNN classification', 'ŷ = most common class among the k nearest N<sub>k</sub>(x)', 'Majority vote.', key=True),
     fx('KNN regression', 'ŷ = (1/k) &Sigma;<sub>i &isin; N<sub>k</sub>(x)</sub> y<sub>i</sub>', 'Local average.', key=True),
     fx('Euclidean distance', 'd = &radic;&Sigma;(a<sub>i</sub> &minus; b<sub>i</sub>)<sup>2</sup>', 'The default.', key=True),
     fx('Cost of brute force prediction', 'O(n &times; d) per query', 'n stored examples, d features.', key=True),
     fx('Cover and Hart bound', 'R* &le; R<sub>1NN</sub> &le; 2R*(1 &minus; R*) as n &rarr; &infin;', 'With endless data, 1-NN errs at most twice the best possible error R* (two classes).'))}
{steps('Worked example: KNN by hand', [
    'New person (161, 61). Distances to the 8 people, sorted: 2.0 M, 2.24 M, 2.83 M, 3.16 L, 4.24 M, ...',
    'k = 3: the three nearest are M, M, M.',
    eq('Votes M = 3, L = 0, so the prediction is M'),
    'k = 4 would add an L: votes M = 3, L = 1, still M. The distance 2.0 comes from (163, 61): &radic;((163 &minus; 161)<sup>2</sup> + 0) = &radic;4 = 2.'])}
<p>In this example <code>k = 4</code> would have brought in the first L, and it would still have remained at M. Three to one. Only from <code>k = 8</code>, when all are allowed to vote, is it four to four, a draw. This also shows that with large <code>k</code> the place where you are standing no longer plays any role at all.</p>
{deep('Why KNN works in the limit', '<p>As n grows and k grows but k/n shrinks, the k nearest neighbours of x crowd into a tiny ball around x, and their labels become a sample from P(y | x). A majority vote over a growing sample estimates the most likely class, so KNN approaches the Bayes optimal classifier (Stone, 1977). The catch is the rate: in d dimensions the error shrinks like n<sup>&minus;2/(d + 2)</sup> for smooth problems, which is painfully slow when d is large.</p>')}
<h3>A second example: the weather station of Haarlem</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a neighbourhood near Haarlem there is a repair café, and there Joost gets hold of an old weather station for the roof. It has a fault. It measures temperature, air pressure and wind, but the rain sensor is broken. The children of the neighbourhood want to know every morning: will it rain before school is over?</p>
<p>Joost has a logbook from the previous owner, 700 days, with a tick on the rainy ones. He does not build a model. He writes a tiny program: look for the five most similar days, and say how many of them were wet.</p>
<p>In the first week it is hardly better than guessing. His neighbour Fenna, who teaches maths, looks at the numbers. Pressure is around 1,013 and temperature around 12. A difference of 10 in pressure is a quite ordinary change of weather. A difference of 10 in temperature is the difference between spring and summer. &ldquo;You are weighing the two as if they were the same thing.&rdquo; They scale. After that it is right on seven out of ten days.</p>
<p>In November it gets worse again. Fenna finds the reason. In the logbook there are 500 dry days and 200 wet ones, and most of the wet ones are from summer thunderstorms. For a grey November morning there are simply no similar days. The five &ldquo;nearest&rdquo; neighbours are a long way off, but the program does not say so. It says &ldquo;4 of 5 dry&rdquo;, as cheerfully as ever.</p>
<p>So Joost adds one line. If even the nearest day is further away than a certain distance, then the display shows: &ldquo;I don&rsquo;t know a day like this.&rdquo; The children like this display best of all. On such days somebody goes up to the roof at noon and writes down what it is like. In the following year the program knows November.</p>
<h3>A wrong belief: no training means no work</h3>
<p>It sounds wonderful, a method without training. But the work has not disappeared. It has moved. It is in the choice of the columns, in the scaling, in the distance, and in cleaning. A single wrongly labelled example has no effect at all on a straight line with ten thousand points. Here it sits in its place for ever and gives everybody who comes past the wrong answer. Whoever is lazy in learning has to be careful in collecting.</p>
''', kw=['KNN formula', 'Cover Hart', 'Bayes error', 'consistency', 'convergence rate', 'complexity'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the vote to the map</h3>
{ladder(
    '<p>To label something new, find the most similar examples you already know and copy their most common label.</p>',
    '<p>Scale features, choose k with cross validation, pick Euclidean, Manhattan or cosine distance, use distance weights, and run KNN for both classes and numbers.</p>',
    '<p>Explain the bias and variance effect of k, the curse of dimensionality, the cost of prediction, and when to use k-d trees, ball trees or approximate search.</p>',
    '<p>Know the Cover and Hart bound, consistency of KNN, metric learning (learning the distance itself, for example large margin nearest neighbour), and approximate nearest neighbour indexes such as HNSW behind vector databases.</p>')}
<p>On the first step you count votes. On the second you know why the columns have to be scaled and why a small <code>k</code> lies to itself. Then you understand the empty house with its thousand dimensions. And at the top you see that a great many modern systems, from music suggestions to the search in documents, are basically still doing what the grandmother did with the mushroom. Only their basket is larger, and somebody has thought very hard about what &ldquo;similar&rdquo; is supposed to mean.</p>
{grow('Predict a class by asking the nearest examples.',
      'Tune k, the metric and weights in a scaled pipeline.',
      'Reason about high dimensions, search structures and the theory of nearest neighbour rules.')}
''', kw=['beginner', 'expert', 'metric learning', 'HNSW', 'consistency'])

lc(973, 'K Closest Points to Origin', 'k-closest-points-to-origin', 'm', 'Nearest neighbours with a heap', 'Keep a max heap of the k closest points seen so far (store negative squared distances). Push each point and pop when the heap grows past k. Squared distance is enough, no square root needed.', r'''
import heapq


def k_closest(points, k):
    heap = []
    for x, y in points:
        d = x * x + y * y
        heapq.heappush(heap, (-d, x, y))
        if len(heap) > k:
            heapq.heappop(heap)
    return sorted([[x, y] for d, x, y in heap])
''', [('k_closest([[1, 3], [-2, 2]], 1)', [[-2, 2]]), ('k_closest([[3, 3], [5, -1], [-2, 4]], 2)', [[-2, 4], [3, 3]])])
lc(658, 'Find K Closest Elements', 'find-k-closest-elements', 'm', 'Binary search for the start of the window', 'The answer is a window of k neighbours in the sorted list. Binary search its left edge: if x is closer to arr[mid + k] than to arr[mid], move right.', r'''
def find_closest_elements(arr, k, x):
    low = 0
    high = len(arr) - k
    while low < high:
        mid = (low + high) // 2
        if x - arr[mid] > arr[mid + k] - x:
            low = mid + 1
        else:
            high = mid
    return arr[low:low + k]
''', [('find_closest_elements([1, 2, 3, 4, 5], 4, 3)', [1, 2, 3, 4]), ('find_closest_elements([1, 1, 2, 3, 4, 5], 4, -1)', [1, 1, 2, 3])])
lc(1637, 'Widest Vertical Area Between Two Points Containing No Points', 'widest-vertical-area-between-two-points-containing-no-points', 'e', 'Sort along one axis, then look at neighbours', 'Only x matters. Sort the x values and take the largest gap between neighbouring values. Sorting first is also how a k-d tree splits points along one axis.', r'''
def max_width_of_vertical_area(points):
    xs = sorted(p[0] for p in points)
    best = 0
    for i in range(1, len(xs)):
        best = max(best, xs[i] - xs[i - 1])
    return best
''', [('max_width_of_vertical_area([[8, 7], [9, 9], [7, 4], [9, 7]])', 1), ('max_width_of_vertical_area([[3, 1], [9, 0], [1, 0], [1, 4], [5, 3], [8, 8]])', 3)])
lc(1030, 'Matrix Cells in Distance Order', 'matrix-cells-in-distance-order', 'e', 'Sort by Manhattan distance', 'List every cell and sort by |r &minus; r0| + |c &minus; c0|. This is exactly how KNN orders candidates before taking the first k.', r'''
def all_cells_dist_order(rows, cols, r_center, c_center):
    cells = []
    for r in range(rows):
        for c in range(cols):
            cells.append([r, c])
    cells.sort(key=lambda cell: abs(cell[0] - r_center) + abs(cell[1] - c_center))
    return cells
''', [('all_cells_dist_order(1, 2, 0, 0)', [[0, 0], [0, 1]]), ('all_cells_dist_order(2, 2, 0, 1)', [[0, 1], [0, 0], [1, 1], [1, 0]])])
lc(1584, 'Min Cost to Connect All Points', 'min-cost-to-connect-all-points', 'm', 'Manhattan distances and a minimum spanning tree', 'Grow a tree from point 0. Keep, for every point outside the tree, its cheapest Manhattan distance to the tree, and add the cheapest point each round (Prim’s algorithm, O(n<sup>2</sup>)).', r'''
def min_cost_connect_points(points):
    n = len(points)
    in_tree = [False] * n
    cheapest = [float("inf")] * n
    cheapest[0] = 0
    total = 0
    for step in range(n):
        best = -1
        for i in range(n):
            if not in_tree[i] and (best == -1 or cheapest[i] < cheapest[best]):
                best = i
        in_tree[best] = True
        total = total + cheapest[best]
        bx, by = points[best]
        for i in range(n):
            if not in_tree[i]:
                d = abs(points[i][0] - bx) + abs(points[i][1] - by)
                if d < cheapest[i]:
                    cheapest[i] = d
    return total
''', [('min_cost_connect_points([[0, 0], [2, 2], [3, 10], [5, 2], [7, 0]])', 20), ('min_cost_connect_points([[3, 12], [-2, 5], [-4, 1]])', 18)])
lc(719, 'Find K-th Smallest Pair Distance', 'find-k-th-smallest-pair-distance', 'h', 'Binary search on the distance, count with two pointers', 'Sort. For a guess distance g, count pairs with difference at most g using a sliding window. The answer is the smallest g with at least k such pairs.', r'''
def smallest_distance_pair(nums, k):
    s = sorted(nums)
    low = 0
    high = s[-1] - s[0]
    while low < high:
        mid = (low + high) // 2
        count = 0
        left = 0
        for right in range(len(s)):
            while s[right] - s[left] > mid:
                left = left + 1
            count = count + right - left
        if count >= k:
            high = mid
        else:
            low = mid + 1
    return low
''', [('smallest_distance_pair([1, 3, 1], 1)', 0), ('smallest_distance_pair([1, 1, 1], 2)', 0), ('smallest_distance_pair([1, 6, 1], 3)', 5)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>KNN is "measure distances, sort, take the k smallest". These problems practise each part: keep the k closest with a heap, find a window of k nearest values with binary search, sort along one axis, order cells by distance, connect points by their distances, and find the k-th smallest distance. The page gives only a hint. Solve on LeetCode first, then compare with the downloadable solution.</p>'),
         kw=['LeetCode', 'k closest', 'heap', 'Manhattan distance', 'binary search', 'minimum spanning tree'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Look for the most similar ones and ask them. Always scale beforehand. A small <code>k</code> is nervous, a large one is indifferent, and only an honest test tells you which is right. In many dimensions near means nothing any more. And always look at how far away the neighbours are, because the method will never say by itself that it does not know anybody like that.</p>
{recap([
    '<b>KNN</b> stores the training data and predicts by a majority vote (classes) or an average (numbers) of the k nearest examples.',
    'Small k overfits (k = 1 is 100% on training data), large k underfits. Choose k by cross validation, odd for two classes.',
    '<b>Scale features</b> first. Pick the distance: Euclidean, Manhattan, Minkowski p, or cosine for text and counts.',
    'weights="distance" lets closer neighbours count more.',
    'The <b>curse of dimensionality</b>: in many dimensions all distances look alike. Reduce features first.',
    'No training cost but slow predictions, O(n d) per query. k-d trees and approximate search speed it up.'],
    'Supervised 2.3 is naive Bayes, a classifier built straight from Bayes rule and counting.')}
<p>Something for today: think of a decision that you made recently by comparing. A holiday, a jacket, a doctor. Which three &ldquo;neighbours&rdquo; did you have in mind? According to which two features were they similar to the new case? And was there a third feature that you forgot and that would have changed the choice of neighbours?</p>
{files('Three tasks: Euclidean distance, a KNN vote, and KNN regression.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How does KNN classify a new point?', ['Fits a line', 'Majority vote of the k closest training points', 'Picks a random class', 'Uses a tree'], 1, 'Neighbours.', 'It votes among the k nearest.')
K.quiz('e', 'With k = 1, training accuracy is', ['0%', '100%', '50%', 'Random'], 1, 'Each point is its own neighbour.', 'Every training point finds itself at distance 0.')
K.quiz('e', 'KNN training time is', ['Very long', 'Almost none, it only stores the data', 'Exponential', 'Same as prediction'], 1, 'Lazy learner.', 'All the work happens at prediction time.')
K.quiz('e', 'Before KNN you should', ['Remove the labels', 'Scale the features', 'Square the target', 'Shuffle the columns'], 1, 'Distances.', 'Features in large units would dominate the distance.')
K.quiz('m', 'Manhattan distance between (1, 2) and (4, 6) is', ['5', '7', '25', '3'], 1, '|Δx| + |Δy|.', '3 + 4 = 7.')
K.quiz('m', 'Why choose an odd k for two classes?', ['It is faster', 'To avoid tied votes', 'Even k is not allowed', 'It increases accuracy always'], 1, 'Ties.', 'An odd number of votes cannot split evenly between two classes.')
K.quiz('m', 'Increasing k makes the decision boundary', ['More jagged', 'Smoother', 'Exactly linear', 'Disappear'], 1, 'More voters.', 'Averaging more neighbours smooths the regions.')
K.quiz('m', 'Cosine similarity is a good choice for', ['Heights and weights', 'Word count vectors of documents', 'Binary labels', 'Time stamps'], 1, 'Direction, not length.', 'A long and a short document on the same topic point the same way.')
K.quiz('m', 'weights="distance" means', ['All neighbours count the same', 'Closer neighbours count more', 'Only the farthest neighbour counts', 'Distances are squared'], 1, '1/d.', 'Votes are weighted by inverse distance.')
K.quiz('h', 'Why does KNN degrade with hundreds of noisy features?', ['It cannot store them', 'Distances become nearly equal, so neighbours are not really similar', 'k must be larger than d', 'Scaling stops working'], 1, 'Curse of dimensionality.', 'The ratio of nearest to farthest distance approaches 1.')
K.quiz('h', 'The cost of one brute force KNN prediction with n examples and d features is', ['O(1)', 'O(n d)', 'O(d<sup>3</sup>)', 'O(log n)'], 1, 'Compare with every example.', 'n distances, each over d features.')
K.quiz('h', 'A k-d tree speeds up KNN most when', ['d is around 1,000', 'd is small, say under 20', 'k is very large', 'Data is categorical'], 1, 'Splitting space into boxes.', 'In high dimensions most boxes must be searched anyway.')
K.quiz('x', 'In the style of a Stanford CS229 exam: Cover and Hart (1967) showed that with infinite data, the 1-NN error for two classes is at most', ['The Bayes error', 'Twice the Bayes error', 'Half the Bayes error', '0.5'], 1, 'R &le; 2R*(1 &minus; R*).', 'So 1-NN is at most about twice as bad as the best possible classifier.')
K.quiz('x', 'In the style of a CMU 10-701 exam: to hold 1% of uniform data in a cube neighbourhood in 10 dimensions, each side must cover about', ['1% of the range', '10% of the range', '63% of the range', '100% of the range'], 2, 'Side = 0.01<sup>1/10</sup>.', '0.01<sup>0.1</sup> &asymp; 0.63, which is hardly local.')

K.calc('e', 'Euclidean distance from (0, 0) to (3, 4)?', '5', '&radic;(3<sup>2</sup> + 4<sup>2</sup>).', ['9 + 16 = 25.', 'Square root.', eq('5')], check=5)
K.calc('e', 'k = 5 neighbours: A, B, A, A, B. Prediction?', 'A', 'Count.', ['A appears 3 times.', 'B appears 2 times.', eq('A wins')], check='A')
K.calc('e', 'Manhattan distance from (1, 1) to (4, 5)?', '7', '|Δx| + |Δy|.', ['|4 &minus; 1| = 3.', '|5 &minus; 1| = 4.', eq('7')], check=7)
K.calc('m', 'KNN regression, k = 3 neighbours with targets 10, 12, 17. Prediction?', '13', 'Average.', ['Sum 39.', '3 neighbours.', eq('13')], check=13)
K.calc('m', 'Distance weighted vote: A at distance 1, B at 2, B at 2. Weight of A vs total B weight?', '1', 'Weights 1/d.', ['A: 1/1 = 1.', 'B: 1/2 + 1/2 = 1.', eq('A 1 vs B 1, a tie')], check=1)
K.calc('m', 'Minkowski p = 3 distance between (0, 0) and (1, 2), 3 decimals?', '2.08', '(1<sup>3</sup> + 2<sup>3</sup>)<sup>1/3</sup>.', ['1 + 8 = 9.', 'Cube root of 9.', eq('2.080')], check=round(9 ** (1 / 3), 2))
K.calc('m', 'Cosine similarity of (1, 0) and (1, 1), 3 decimals?', '0.707', 'a&middot;b / (|a||b|).', ['a&middot;b = 1.', '|a| = 1, |b| = &radic;2.', eq('1 / 1.414 = 0.707')], check=0.707)
K.calc('h', 'Brute force KNN: 1,000,000 examples, 100 features. Roughly how many subtractions for one query (in millions)?', '100', 'n &times; d.', ['One subtraction per feature per example.', '10<sup>6</sup> &times; 100 = 10<sup>8</sup>.', eq('100 million')], check=100)
K.calc('h', 'Rule of thumb k &asymp; &radic;n for n = 400. k?', '20', 'Square root.', ['&radic;400 = 20.', 'For two classes you would try 19 or 21.', eq('k &asymp; 20')], check=20)
K.calc('x', 'In the style of an MIT 6.867 problem: side length of a cube neighbourhood holding 10% of uniform data in 2 dimensions, 3 decimals?', '0.316', 'r<sup>1/d</sup>.', ['r = 0.1, d = 2.', '0.1<sup>1/2</sup>.', eq('0.316')], check=0.316)

K.assign('euclid', 'e', 'Euclidean distance',
         '<p>Write <code>euclidean(a, b)</code> for two lists of the same length. Return the distance rounded to 3 decimals.</p>',
         '''
import math


def euclidean(a, b):
    # your code here
    pass
''', [('euclidean([0, 0], [3, 4])', 5.0), ('euclidean([1, 2, 3], [1, 2, 3])', 0.0), ('euclidean([1, 1], [2, 3])', 2.236)],
         '''
import math


def euclidean(a, b):
    total = 0
    for x, y in zip(a, b):
        total = total + (x - y) ** 2
    return round(math.sqrt(total), 3)
''', 'Add up the squared differences, then take the square root.', '<p>For KNN you can skip the square root when you only compare distances, because it does not change the order.</p>')
K.assign('knnvote', 'm', 'A KNN vote',
         '<p>Write <code>knn_predict(train, labels, point, k)</code>. train is a list of points (lists), labels their classes. Return the majority class of the k nearest points by Euclidean distance. On a tie, return the class of the single nearest point.</p>',
         '''
import math


def knn_predict(train, labels, point, k):
    # your code here
    pass
''', [('knn_predict([[1, 1], [2, 2], [8, 8], [9, 9]], ["A", "A", "B", "B"], [1.5, 1.5], 3)', 'A'), ('knn_predict([[1, 1], [2, 2], [8, 8], [9, 9]], ["A", "A", "B", "B"], [7, 7], 1)', 'B'), ('knn_predict([[0, 0], [10, 10]], ["A", "B"], [4, 4], 2)', 'A')],
         '''
import math


def knn_predict(train, labels, point, k):
    pairs = []
    for p, lab in zip(train, labels):
        d = math.sqrt(sum((a - b) ** 2 for a, b in zip(p, point)))
        pairs.append((d, lab))
    pairs.sort(key=lambda t: t[0])
    votes = {}
    for d, lab in pairs[:k]:
        votes[lab] = votes.get(lab, 0) + 1
    top = max(votes.values())
    winners = [lab for lab in votes if votes[lab] == top]
    if len(winners) > 1:
        return pairs[0][1]
    return winners[0]
''', 'Compute every distance, sort, count the labels of the first k, and handle ties with the nearest point.', '<p>This is KNeighborsClassifier with algorithm="brute", written by hand.</p>')
K.assign('knnreg', 'm', 'KNN regression',
         '<p>Write <code>knn_regress(xs, ys, x, k)</code> for one feature: return the average y of the k values in xs closest to x, rounded to 3 decimals.</p>',
         '''
def knn_regress(xs, ys, x, k):
    # your code here
    pass
''', [('knn_regress([1, 2, 3, 10], [10, 12, 17, 50], 2.2, 3)', 13.0), ('knn_regress([0, 5, 10], [0, 50, 100], 9, 1)', 100.0)],
         '''
def knn_regress(xs, ys, x, k):
    pairs = sorted(zip([abs(v - x) for v in xs], ys))
    total = 0
    for d, y in pairs[:k]:
        total = total + y
    return round(total / k, 3)
''', 'Sort the (distance, y) pairs and average the first k values of y.', '<p>KNeighborsRegressor does this. With weights="distance" each y would be weighted by 1/distance.</p>')

K.must('Algorithm', 'Store data. For a query: distances to all, sort, k nearest, majority vote (or average for numbers). No training, slow prediction O(nd).')
K.must('Choosing k', 'Small k overfits, large k underfits. k = 1 gives 100% training accuracy. Cross validate, odd k for two classes.')
K.must('Distance', 'Euclidean, Manhattan, Minkowski p, cosine for text. Scale features first, always.')
K.must('Variants', 'weights="distance" (1/d). KNeighborsRegressor. NearestNeighbors for similarity search.')
K.must('High dimensions', 'Distances concentrate, nearest is barely nearer than farthest. Select features or use PCA first.')
K.must('Speed and theory', 'k-d tree and ball tree for low d, approximate search (HNSW) for embeddings. 1-NN error at most twice Bayes error.')

T = K.topic(
    slug='ml-knn', topic='ml-knn', step=(2, 'Classification', 'ml-s2', 'Predict categories: yes or no, spam or not, or which of many classes, with four very different families of models.', 'Intermediate'),
    title='k nearest neighbours: learn from similar examples', short='k nearest neighbours', badge='2.2', minutes=55,
    lead='Learn the simplest classifier of all: find the k closest examples and let them vote. Choose k, pick a distance, scale features, use KNN for numbers, see the curse of dimensionality, and speed up similarity search.',
    desc='k nearest neighbours, majority vote, lazy learning, choosing k, bias and variance, Euclidean, Manhattan, Minkowski and cosine distances, feature scaling, distance weighting, KNN regression, curse of dimensionality, NearestNeighbors, k-d tree, ball tree, approximate nearest neighbours, GridSearchCV, Cover and Hart bound.',
    summary='the KNN vote, choosing k, distance measures, scaling, KNN regression, the curse of dimensionality and fast similarity search.',
    keywords=['KNN', 'k nearest neighbours', 'distance', 'Euclidean', 'Manhattan', 'cosine similarity', 'choosing k', 'curse of dimensionality', 'scaling', 'similarity search'],
    recap='<p>KNN trusts the closest examples. Scale the features, pick k by cross validation, and keep the number of features modest.</p>',
    added='2026-11-13', leet=leet_items())
