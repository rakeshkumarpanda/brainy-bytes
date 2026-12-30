# MLOps 1.2: the MLOps lifecycle and reproducible projects. Checked against Google Cloud, MLOps: Continuous delivery
# and automation pipelines in machine learning (maturity levels 0, 1 and 2), Sculley and colleagues, Hidden technical
# debt in machine learning systems (NeurIPS 2015), Breck and colleagues, The ML test score (IEEE Big Data 2017),
# Kreuzberger, Kuhl and Hirschl, Machine learning operations (MLOps): overview, definition, and architecture (IEEE
# Access 2023), Huyen, Designing machine learning systems (O'Reilly 2022), and the DVC and MLflow documentation.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow, term, leet_items
from mlkit import link

chapter('mlops-lifecycle')
K = Kit()
K.code('seeds', r'''
# Same code, same data, different results? Randomness hides in the data split and in the model.
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

X, y = load_breast_cancer(return_X_y=True)


def experiment(seed):
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=seed)
    model = RandomForestClassifier(n_estimators=50, random_state=seed).fit(X_tr, y_tr)
    return model.score(X_te, y_te)


print('No seed (a fresh random seed each run):')
rng = np.random.default_rng()
scores = [experiment(int(rng.integers(1_000_000))) for _ in range(5)]
print('  accuracies', [round(s, 3) for s in scores], ' spread', round(max(scores) - min(scores), 3))
print('Fixed seed 42, run 5 times:')
scores = [experiment(42) for _ in range(5)]
print('  accuracies', [round(s, 3) for s in scores], ' spread', round(max(scores) - min(scores), 3))
print('Ten different fixed seeds, to see the honest uncertainty:')
scores = np.array([experiment(s) for s in range(10)])
print(f'  mean {scores.mean():.3f}, standard deviation {scores.std():.3f}, min {scores.min():.3f}, max {scores.max():.3f}')
''', long=True)

K.code('run_record', r'''
# A run record: everything needed to explain, repeat or roll back one training run.
import hashlib
import json
import platform
from importlib.metadata import version

import numpy as np
from sklearn.datasets import load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
params = {'C': 0.5, 'max_iter': 500, 'test_size': 0.25, 'seed': 7}


def fingerprint(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()[:12]


X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=params['test_size'], random_state=params['seed'], stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression(C=params['C'], max_iter=params['max_iter']))
model.fit(X_tr, y_tr)

record = {
    'data': {'rows': len(X), 'features': X.shape[1], 'fingerprint': fingerprint(X, y)},
    'params': params,
    'metrics': {'train_accuracy': round(model.score(X_tr, y_tr), 4), 'test_accuracy': round(model.score(X_te, y_te), 4)},
    'environment': {'python': platform.python_version(), 'numpy': version('numpy'), 'scikit-learn': version('scikit-learn')},
}
print(json.dumps(record, indent=2))
''', long=True)

K.code('data_versions', r'''
# Data changes too. Version it by fingerprint, and record which data each model was trained on.
import hashlib

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)


def fingerprint(X, y):
    return hashlib.sha256(np.ascontiguousarray(X).tobytes() + np.ascontiguousarray(y).tobytes()).hexdigest()[:12]


rng = np.random.default_rng(3)
versions = {'v1 original': (X, y)}
y2 = y.copy()
flip = rng.choice(len(y), size=40, replace=False)        # v2: a labelling mistake flips 40 labels
y2[flip] = 1 - y2[flip]
versions['v2 with 40 wrong labels'] = (X, y2)
keep = rng.random(len(y)) > 0.3                           # v3: a new export loses about 30 percent of rows
versions['v3 missing rows'] = (X[keep], y[keep])

model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
for name, (Xv, yv) in versions.items():
    acc = cross_val_score(model, Xv, yv, cv=5).mean()
    print(f'{name:24s} rows {len(yv):3d}  fingerprint {fingerprint(Xv, yv)}  5 fold accuracy {acc:.3f}')
print('Same code, three data versions, three different models. Only the fingerprint tells you which one you have.')
''', long=True)


K.lesson('what', 'What MLOps is', f'''
<h3>The clock on the town hall tower</h3>
<p>In a small town a clockmaker built a clock into the tower of the town hall. On the day of the inauguration it went exactly to the second. The mayor made a speech, the brass band played, and the clockmaker went home. There was no contract for what came after that. In the first winter the oil in the works grew thick, and the clock lost two minutes a day. Nobody measured it. People only noticed that they were missing the bus more often. In March somebody asked when the clock had last been right, and nobody could say.</p>
<p>The clock had been built well. What was missing was everything after the inauguration: somebody who compares it with the radio signal each week, somebody who oils it before the winter, and a booklet in which it is written when it was adjusted and by how much.</p>
<p>A machine learning model is such a clock. It is trained, it is tested, it scores 94 percent, and everyone is pleased. Then it goes into use, and from this day on the world moves away from it. Customers behave differently, prices rise, a new product comes onto the market. The model knows nothing of this. It goes on answering, politely and at once, and a little more wrongly each week. MLOps is the name for everything that belongs to the clock after the inauguration speech.</p>
{wwh('<b>MLOps</b> (machine learning operations) is the set of practices that take a model from an experiment to a product and keep it working: versioning data, code and models, automated training pipelines, testing, deployment, monitoring and retraining. It extends <b>DevOps</b>, which does this for ordinary software, with the parts that are special to ML.',
     'In ML the behaviour comes from data as much as from code. A model can be correct on launch day and wrong a month later because the world changed, with no code change at all. Sculley and colleagues (2015) showed that the model code is a small box in a real ML system, surrounded by data collection, feature pipelines, serving and monitoring, and that most of the long term cost lives there.',
     'Treat the loop as the product: define the problem and metric, version the data, train in a repeatable pipeline that logs everything, evaluate against the current model, register the winner, deploy it, monitor it, and retrain when monitoring says so. Automate one stage at a time, starting with training.')}
<h3>The loop with eight stations</h3>
{viz('mllifecycle')}
<p>The animation shows eight stations in a circle: defining the problem, getting data, training, checking, registering, putting into service, watching and training again. It is a circle and not a line, and this is the most important thing about the picture. After the last station comes the second one.</p>
<p>Choose level 0 and go once round step by step. Everything is grey, a person is needed everywhere. Somebody exports a file by hand, somebody sends the model by email, and at the station for watching it says that nobody is watching. Now choose level 1. Six of eight stations turn green. Data, training, checking and registering happen by themselves, and the watching too. A person only decides about the goal and presses the button for the release. At level 2 this button is automatic as well, and only the goal is left to people. No machine can say what the model is good for.</p>
{table(['Level', 'What is automated', 'Typical sign'], [
    ['0: manual', 'Nothing. Notebooks, files copied by hand', 'A model is retrained a few times a year'],
    ['1: ML pipeline automation', 'Data, training, evaluation and registration run as one pipeline, retraining is triggered', 'Continuous training (CT) on new data'],
    ['2: CI/CD pipeline automation', 'The pipeline itself is tested, built and deployed by CI/CD', 'Many models updated safely every week']])}
<p>The levels come from a guide by Google Cloud, and they are often misunderstood as school marks. They are not. For a model that is trained again once a year, level 0 with a good booklet is entirely reasonable. The level has to fit how quickly the world changes and how many models you look after.</p>
{fxs(fx('An ML system', 'behaviour = code + data + model + configuration', 'All four need versions.', key=True),
     fx('Continuous training', 'new data &rarr; retrain &rarr; evaluate &rarr; register &rarr; deploy', 'The loop of level 1.', key=True),
     fx('Automation share', 'automated stages / all stages', 'A rough maturity measure.'))}
<p>Take the first of the three formulas with you. With ordinary software the behaviour depends on the code. If nobody changes the code, it does the same tomorrow as today. With machine learning it depends on code, data, model and settings together. If one of the four changes, the behaviour changes, and if you want to know later why, you must have written down all four.</p>
{scene('A churn model that went stale', 'A telecom company launched a model that predicted which customers would leave, with 90 percent precision. Six months later a competitor launched a cheap plan, customer behaviour changed and precision fell to 60 percent, but nobody noticed because nothing watched the model. With MLOps, a monitor would have flagged the change in input data within days and triggered retraining on recent customers.')}
<p>What is remarkable about this story is that nothing broke down. There was no error message, no red light. A normal program that is broken usually stops. A model that is broken goes on answering. That is why it needs somebody to watch it, much more than ordinary software does.</p>
{src('Google Cloud, MLOps: Continuous delivery and automation pipelines in machine learning, Sculley and colleagues, Hidden technical debt in machine learning systems (NeurIPS 2015), and Kreuzberger, Kuhl and Hirschl (IEEE Access 2023).')}
''', kw=['MLOps', 'DevOps', 'lifecycle', 'maturity levels', 'continuous training', 'technical debt', 'pipeline'])

K.lesson('repro', 'Reproducibility: seeds and run records', f'''
<h3>Two cakes from the same recipe</h3>
<p>Two sisters bake the same cake for a birthday. Same recipe, same shop, same oven. One cake is higher. Immediately the talk begins about who whisked better. Perhaps neither of them did. The eggs were not equally large, one tin stood further back in the oven, and one of the two opened the door once. If you bake the same cake five times, you get five heights. Only when you know how much the height varies by itself can you say whether a new recipe is really better.</p>
<p>A model is such a cake. You divide the data into a part for training and a part for testing, and this division is made by chance. Some models also begin with random numbers. If you run the program twice, you get two scores, although nobody has changed one letter.</p>
{viz('mlseeds')}
<p>Let the animation run with &ldquo;Not set&rdquo;. Forty points, always the same ones. Only the ten test points, the ones with a circle, are drawn afresh in each run. Look at the bars on the right, they are of different lengths. Then switch to the fixed seed 42. The same ten points are circled five times, and five bars are equally long.</p>
<p>A seed is a starting number for the random generator. A computer cannot throw dice. It calculates a long series of numbers that looks random, and the series depends on nothing but the starting number. Same start, same series. So 42 is not a lucky number. 7 or 2026 would do just as well.</p>
{wwh('A run is <b>reproducible</b> when the same code, data, configuration and environment give the same result. Randomness hides in data splits, model initialisation, bagging and shuffling, and a <b>random seed</b> fixes it. A <b>run record</b> stores everything about one run: data version, parameters, metrics and package versions.',
     'Without reproducibility you cannot tell whether a change helped, debug a model that misbehaves in production, or prove to an auditor how a decision was made. With it you can rerun any past model exactly and roll back to it.',
     'Set <code>random_state</code> (or seed NumPy, Python and PyTorch) and keep the seed in the configuration. Report the spread over several seeds, not one lucky number. Save a run record for every training run, which tools such as MLflow do for you.')}
<h3>Repeatable is not the same as right</h3>
{run('seeds')}
<p>The program trains the same model on the same data. In the first block without a fixed seed. The five scores lie somewhere between 0.95 and 0.98, and they will be different ones when you run it. In the second block with seed 42, five times the same result, 0.972. The third block takes ten different seeds and calculates the mean and the spread.</p>
<p>Now comes the point that is easily missed. Seed 42 gives 0.972, and in the last line it says that 0.972 is the highest of all ten values. Whoever writes only &ldquo;accuracy 97.2 percent&rdquo; in their report has not lied. They have shown the highest of the ten cakes. Honest is &ldquo;on average 95.6 percent, with a spread of 1.4&rdquo;. So a fixed seed helps you to repeat a run. It does not make the run typical.</p>
<p>There is a simple rule from this. If a new model is better by 0.004, and the spread is 0.014, you know nothing yet. Train both with ten seeds and compare the averages.</p>
{note('The first block changes every time you run it, which is the point. With the seed fixed at 42, five runs give exactly the same accuracy, 0.972, five times. Over ten different seeds the accuracy has mean 0.956 and standard deviation 0.014, ranging from 0.937 to 0.972, so a difference of 0.01 between two models trained once means nothing.', 'exam')}
<h3>The slip of paper with everything on it</h3>
{run('run_record')}
<p>In a laboratory each sample glass carries a label: what is in it, when it was filled, by whom, from which bottle. A glass without a label is thrown away, however valuable the contents are, because nobody can do anything with it any more.</p>
<p>The program writes such a label for a training run. Go through the output from top to bottom. Under data it says how many rows there were, 178, and next to it a short string, <code>3a28849ef236</code>. This is the fingerprint, and the next lesson explains it. Under params are the settings that a person has chosen, among them the seed. Under metrics are the scores. And under environment are the versions of Python and of the libraries, because a new version can calculate a little differently.</p>
<p>Look at the two scores as well. 1.0 on the training data and 0.9778 on the test data. The first number says that the model has understood everything it was allowed to learn from. Only the second says something about new wines. With 45 test wines, 0.9778 means exactly one mistake.</p>
{note('The record says the wine data had 178 rows and 13 features with fingerprint 3a28849ef236, lists the parameters (C = 0.5, seed 7), the metrics (test accuracy 0.9778) and the Python, NumPy and scikit-learn versions. With this one JSON file, anyone can rebuild and check the model.', 'tip')}
<p>The label costs a dozen lines of code. Later in this subject a tool named MLflow does this by itself. It is good to have written it by hand once, for then you know what the tool is doing.</p>
{src('Pineau and colleagues, Improving reproducibility in machine learning research (JMLR 2021), the scikit-learn glossary entry for random_state, and the MLflow tracking documentation.')}
''', kw=['reproducibility', 'random seed', 'random_state', 'run record', 'experiment tracking', 'variance across seeds'])

K.lesson('versions', 'Versioning data and models', f'''
<h3>Which of the five files was it</h3>
<p>Everybody knows the folder with the files report, report_new, report_new2, report_final and report_final_really. Whoever comes back after half a year does not know which one was sent. The names say something about the hopes of the writer and nothing about the content.</p>
<p>With data it is worse, since nobody looks into it. A file customers.csv lies on the shared drive. On Monday somebody replaces it with a fresh export in which one region is missing by mistake. It has the same name, nearly the same size, and no program complains. On Tuesday the model is trained again. On Friday the scores are worse, and three people search the code for a mistake that does not exist.</p>
{wwh('<b>Data versioning</b> gives every dataset a fixed identity, usually a content <b>fingerprint</b> (a hash), so you always know which data trained which model. Tools such as <b>DVC</b> keep large files outside Git and store their hashes in Git. A <b>model registry</b> stores each trained model with its version, metrics, data version and stage (for example staging or production). <b>Lineage</b> is the chain from raw data to deployed model.',
     'Data changes silently: a new export drops rows, a labelling mistake flips classes, a column changes its units. The code stays the same but the model changes, and without versions nobody can explain why accuracy moved or go back to the last good model.',
     'Hash the data at every pipeline step and save the hash in the run record. Commit small data and DVC pointer files to Git. Register every model that passes evaluation, with tags for the code commit and the data fingerprint, and promote or roll back by changing the registry stage, not by copying files.')}
<p>A fingerprint solves this. A calculation goes over every single byte of the file and makes a short string out of it, a hash. If the file stays the same, the string stays the same, on every computer in the world. If a single number changes in one of a million rows, a completely different string comes out. The name of a file can lie. The fingerprint is made from the content and cannot.</p>
<h3>Three times the same code</h3>
{run('data_versions')}
<p>Three data sets go through exactly the same program. The first is the original with 569 rows. In the second, 40 of the labels were turned round, as happens when somebody mixes up two columns. In the third, about thirty percent of the rows are missing.</p>
<p>Compare the first two lines carefully. The number of rows is the same, 569. The column names are the same too. Whoever only checks whether the file &ldquo;looks right&rdquo; sees no difference. Yet accuracy falls from 0.981 to 0.882. Only the fingerprint is different, and it is entirely different. In the third line the accuracy only sinks to 0.975, and this is a different kind of danger. It is so little that one would take it for chance, and in reality almost a third of the customers are missing.</p>
{note('The original breast cancer data gives a 5 fold accuracy of 0.981. Flipping 40 labels (7 percent) drops it to 0.882 with the same number of rows. Losing about 30 percent of the rows (399 left) gives 0.975. Each version has a different fingerprint, so the run record shows exactly which one a model saw.', 'exam')}
<h3>Where the large file goes</h3>
<p>Git is made for text, that is for code. A data file of two gigabytes does not belong in it, because Git keeps every version for ever and each colleague would have to download all of them. DVC solves this like a cloakroom. The coat hangs in the back, and you carry a small number in your pocket. The large file lies in a store, for example in cloud storage. In Git there is only a tiny file with the fingerprint.</p>
{term(['pip install dvc', 'git init && dvc init', 'dvc add data/customers.csv          # writes data/customers.csv.dvc with the hash', 'git add data/customers.csv.dvc data/.gitignore', 'git commit -m "Data version 1"', 'dvc push                             # uploads the file to remote storage (S3, GCS, Azure, a drive)'], 'Versioning a dataset with DVC (every system)')}
<p><code>dvc add</code> calculates the fingerprint and writes the small slip of paper. The two Git lines after that put the slip into the book. <code>dvc push</code> carries the coat to the cloakroom. If you go back to an old state of the code later, the old slip is lying there too, and DVC can fetch exactly the data that belonged to it.</p>
{table(['What', 'Versioned with', 'Example'], [
    ['Code and configs', 'Git', 'Commit a1b2c3d'],
    ['Data', 'Fingerprint, DVC or lakeFS', 'customers.csv, hash 25e2eb7b7a87'],
    ['Environment', 'requirements.txt, lock file, Docker image tag', 'ml-api:1.4.0'],
    ['Model', 'Model registry', 'churn-model version 7, stage production'],
    ['Experiments', 'Tracking server', 'MLflow run 3f9e, accuracy 0.981']])}
<p>In the table each thing has its own place, and the last column shows what an entry looks like. In the row about the model you read of a stage named production. In newer versions of MLflow the fixed stages are being replaced by freely chosen names, called aliases, for example champion. The idea behind it stays the same: a sign that points to one version and that can be moved to another one in a second. That is why going back is so quick. You do not copy any files. You only move the sign.</p>
<p>If you now put all the slips together, a chain is created. This model came from that run, the run used this code and those data, and the data came from that export. In the technical language this chain is called lineage. In a dairy it is the number on the yoghurt pot that leads back to the farm.</p>
{src('The DVC documentation (Data Version Control), Google, Rules of machine learning (rule 4 onwards), and the MLflow model registry documentation.')}
''', kw=['data versioning', 'fingerprint', 'hash', 'DVC', 'model registry', 'lineage', 'rollback'])

K.lesson('project', 'A project layout that grows into production', f'''
<h3>A kitchen in which others can cook too</h3>
<p>In a shared flat with one very good cook, the kitchen is arranged in his head. The salt is behind the pasta, since he once put it there. He finds everything with his eyes closed. If he is ill, nobody else can cook. In a restaurant kitchen it is different. Knives here, boards there, everything labelled. The new assistant finds the salt on the first evening. She is not better than the friend in the shared flat. The order is better.</p>
<p>Most projects begin as the kitchen in the shared flat. One notebook, named Untitled3, in which everything happens. As long as you alone work on it and only this week, there is nothing wrong with that.</p>
{wwh('A good ML project separates <b>data</b>, <b>notebooks</b> for exploring, <b>source code</b> for anything that must run again, <b>configs</b> for parameters, <b>tests</b>, and <b>models</b> or reports produced by runs. Settings live in config files, not inside the code.',
     'Notebooks are perfect for exploring and terrible for production: cells run out of order, results hide in outputs, and they are hard to test or review. Moving reusable steps into small functions in src makes them testable and lets a pipeline call them.',
     'Start from a standard layout, keep raw data read only, put every step (load, clean, features, train, evaluate) in its own function, and test data and model as well as code. The ML test score asks for tests of features, data, the model and the infrastructure.')}
<p>The trouble with a notebook is that you can run the pieces in any order. You run piece 5, change something in piece 2, run 2 again and forget that 3 and 4 depended on it. On the screen you see a wonderful result that nobody will ever get again, not even you. Before you trust a notebook, restart it and run everything from top to bottom. If the result is still there, it was real.</p>
<h3>A layout you can copy</h3>
{term(['ml-project/', '  data/raw/            # never edited, versioned with DVC', '  data/processed/', '  notebooks/           # exploring only', '  src/', '    data.py            # load and clean', '    features.py', '    train.py           # reads configs/train.yaml, writes a run record', '    evaluate.py', '  configs/train.yaml', '  tests/', '    test_data.py       # schema, ranges, missing values', '    test_model.py      # accuracy above a floor, invariance checks', '  models/              # outputs, not in Git', '  requirements.txt', '  README.md'], 'A layout that works on every system')}
<p>Three things in this layout are worth more than the rest. The first is <code>data/raw</code>. What lies there is never changed. If a value is wrong, you do not correct it in the file. You write a line of code that corrects it, and the result goes into <code>data/processed</code>. In this way one can always see what was delivered and what you have made of it.</p>
<p>The second is <code>configs/train.yaml</code>. The settings, such as the seed or the size of the test part, are in there and not in the middle of the code. Whoever wants to try something does not need to search through a program for it. And the file with the settings can be put into the run record as a whole.</p>
<p>The third is the separation of <code>notebooks</code> and <code>src</code>. In the first folder you are allowed to make a mess. What has proved itself there is rewritten as a small function and moves over into the second. This move is the real step from experiment to product.</p>
<h3>Tests that ask about more than the code</h3>
{table(['Test type', 'Checks', 'Example'], [
    ['Data tests', 'Schema, ranges, missing values, label balance', 'age between 0 and 120'],
    ['Feature tests', 'Transformations do what they claim', 'Scaled column has mean near 0 on training data'],
    ['Model tests', 'Quality floor, behaviour on known cases', 'Accuracy at least 0.9, prediction unchanged when the name changes'],
    ['Infrastructure tests', 'Pipeline runs end to end, model loads and serves', 'Training on 100 rows finishes, API returns a valid answer']])}
<p>An ordinary test asks whether a function calculates correctly. Here there are three more kinds. A data test looks at what comes in. An age of 340 is a typing mistake, and it should be noticed before the training and not after. A feature test looks at what your preparation has made of it. A model test asks whether the finished model behaves sensibly.</p>
<p>The example in the row about the model tests is worth thinking about. You take an application for a loan, change nothing but the name, and look at whether the answer remains the same. If it does not, the model has learned something from the name that it was not supposed to learn. No accuracy score in the world would have told you this.</p>
{src('Cookiecutter Data Science (DrivenData), Breck and colleagues, The ML test score: a rubric for ML production readiness (2017), and Huyen, Designing machine learning systems (2022) chapter 10.')}
''', kw=['project structure', 'cookiecutter', 'configs', 'notebooks vs scripts', 'ML test score', 'data tests', 'model tests'])

K.lesson('versus', 'DevOps, MLOps and DataOps compared', f'''
<h3>Three neighbours in one house</h3>
<p>The three words sound alike, and in many companies they sit in the same corridor. DevOps takes care that programs get to the customers quickly and safely. DataOps takes care that the data are fresh and correct every morning. MLOps needs both and has one more child, the model.</p>
<p>Imagine a bakery with a delivery service. One person looks after the delivery vans, that they start and arrive on time. One looks after the flour, that it is delivered and is of good quality. And one looks after the sourdough, which is alive, has to be fed, and tastes different in summer from winter. If the bread is bad, it can lie with any of the three. That is why they have to talk to each other.</p>
{versus('Three operations disciplines', ['', 'DevOps', 'MLOps', 'DataOps'], [
    ['What it ships', 'Software', 'Models and the pipelines that make them', 'Data products and pipelines'],
    ['What changes behaviour', 'Code', 'Code, data and model', 'Data and transformations'],
    ['Testing', 'Unit and integration tests', 'Plus data tests and model quality gates', 'Data quality checks'],
    ['After release', 'Uptime and errors', 'Plus drift, accuracy and fairness', 'Freshness and quality of data'],
    ['Typical tools', 'Git, CI/CD, Docker, Kubernetes', 'Plus MLflow, DVC, feature stores, registries', 'Airflow, dbt, data contracts']],
    'MLOps reuses everything from DevOps and adds versioning of data and models, training pipelines and model monitoring.')}
<p>In a small team one person does all three. It still helps to know which hat you have on at the moment. &ldquo;The page is slow&rdquo; is a question for DevOps. &ldquo;Since yesterday the postcodes are missing&rdquo; is one for DataOps. &ldquo;The page is fast, the data are complete, and the suggestions have been odd since May&rdquo; is one for MLOps.</p>
<h3>A second example: the ferry canteen in Turku</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Eetu cooks on a ferry that goes from Turku across to the islands. Each morning he has to decide how many portions of salmon soup he will prepare. Too few, and people are hungry. Too many, and he throws good fish away. His niece Saana studies computer science, and in the summer she builds him a model. It gets the weekday, the weather and the number of bookings, and says how many portions will be eaten. In August it is wrong by six portions on average. Eetu had been wrong by fifteen.</p>
<p>Saana goes back to university. The model runs on an old laptop in the galley. In November Eetu writes to her that he now throws away more than before. She asks for the program, and he sends her the notebook. She opens it and cannot make the August result again. In the notebook there is no seed. The file with the data has since been overwritten. She does not remember whether she had left out the two days with the storm.</p>
<p>She begins again and does it properly this time, and it takes her three evenings. On the first she saves the raw data in their own folder, which nobody writes to, and lets the program write down a fingerprint. On the second she moves the training out of the notebook into a small program with a fixed seed. After each run it writes a label with the data, the settings, the score and the versions. On the third she writes a comparison. Each Sunday the program looks at how far off the forecast was in the past week and sends Eetu one line.</p>
<p>Now she can also see what had happened. In summer there were tourists, and they eat soup. In autumn there are people going to work, and they bring sandwiches. The model had learned from summer only. Nothing in it was broken. It was a clock that had been set in August.</p>
<p>Since then it has been trained again on the first of every month with the last twelve months. When in February a new model was worse than the old one, Saana looked at the two labels side by side. The fingerprint of the data was different, and the number of rows was too low. A week was missing in the export. She put the old model back with one line and fetched the missing week. Eetu noticed nothing of all this, and that is how it should be.</p>
<p>By the measure of the first lesson they are somewhere between level 0 and level 1. For one ferry this is quite enough.</p>
<h3>A wrong belief: MLOps is something for large companies</h3>
<p>When people hear the word, they think of server halls and of teams with thirty people. So they put it off until later. But the most important parts cost nothing. A fixed seed is one number. A label is twelve lines. A folder that nobody writes to is a decision.</p>
<p>It is precisely the small project that needs these things. In a large company somebody will remember how it was. If you work alone, and only at weekends, then the colleague who has forgotten everything is you in three months.</p>
''', kw=['DevOps vs MLOps', 'DataOps', 'comparison'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>How far you go</h3>
<p>At first the insight is enough that a model with a good score is not finished. Then come the small habits, seed, label, fingerprint and a tidy folder. With these you are ahead of many projects that are in use today.</p>
<p>Somebody with experience builds the training as a pipeline which starts by itself, and writes tests for data and model. And somebody who carries the responsibility for many teams thinks about how each of them can find out within a minute which model is answering at the moment and what it was made from.</p>
{ladder(
    '<p>A model is not finished when it scores well once. It needs to be rebuilt, shipped, watched and improved, again and again.</p>',
    '<p>Fix seeds, write run records, version data by fingerprint, keep code in a clean layout with tests, and explain the three maturity levels.</p>',
    '<p>Build level 1 training pipelines with tracking and a registry, version data with DVC, and add data, model and infrastructure tests to CI.</p>',
    '<p>Design level 2 platforms: CI/CD for pipelines, feature stores, lineage across teams, governance and audit, and the cost of ML technical debt.</p>')}
{grow('Explain the MLOps loop.',
      'Make experiments reproducible and versioned.',
      'Design automated ML platforms.')}
''', kw=['beginner', 'expert', 'ML platform'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A model is not a product but the start of a loop. Its behaviour comes from code, data, model and settings, and you have to be able to say afterwards what each of these four was.</p>
<p>Fix the seed so that you can repeat a run. Then use several seeds in order to see how much of the score is chance. Give each run a label and each data set a fingerprint. And let somebody look at the clock once a week.</p>
{recap([
    '<b>MLOps</b> versions, tests, deploys, monitors and retrains ML systems. It adds data and model concerns to DevOps.',
    'The lifecycle loops: problem, data, train, evaluate, register, deploy, monitor, retrain. <b>Levels 0, 1 and 2</b> automate more of it.',
    'Fix <b>random seeds</b>, report the spread over several seeds, and save a <b>run record</b> with data fingerprint, parameters, metrics and versions.',
    'Version <b>data</b> by hash (DVC), <b>models</b> in a registry, code in Git and the environment in requirements or images, so every model has a <b>lineage</b>.',
    'Keep a clean project layout, move notebook code into tested functions, and test data, features, model and infrastructure.'],
    'MLOps 2.1 builds a full scikit-learn pipeline and saves it as one file ready to serve.')}
<p>Something for today: take any small program that trains a model and run it three times without a seed. Write down the three scores. The difference between the largest and the smallest is your personal warning sign. Every improvement that is smaller than this you should not believe for the time being.</p>
{files('Three tasks: a data fingerprint, picking the best run, and the spread of scores over seeds.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'MLOps is mainly about', ['Writing faster models', 'Taking models to production and keeping them working', 'Drawing charts', 'Collecting labels'], 1, 'Operations.', 'Versioning, deployment, monitoring, retraining.')
K.quiz('e', 'Setting random_state in scikit-learn makes a run', ['More accurate', 'Repeatable', 'Faster', 'Smaller'], 1, 'Same seed, same result.', 'Not better, just repeatable.')
K.quiz('e', 'A model registry stores', ['Raw data', 'Trained models with versions, metrics and stage', 'Passwords', 'Notebooks'], 1, 'Versions of models.', 'Promote or roll back there.')
K.quiz('e', 'At MLOps maturity level 0', ['Everything is automated', 'Every step is done by hand', 'Only deployment is manual', 'There is no model'], 1, 'Manual.', 'Most teams start here.')
K.quiz('m', 'Why can a deployed model get worse with no code change?', ['Python slows down', 'The data in the world changes, so the patterns it learned no longer hold', 'Files decay', 'The model forgets'], 1, 'Data drift.', 'Monitoring catches it.')
K.quiz('m', 'A data fingerprint is', ['The file name', 'A hash of the data content that changes if any value changes', 'The number of rows', 'The upload date'], 1, 'Content hash.', 'Stored in the run record.')
K.quiz('m', 'DVC keeps large data files', ['Inside Git', 'Outside Git, with small pointer files holding their hashes in Git', 'Only on your laptop', 'In the model'], 1, 'Pointer files.', 'dvc push sends data to remote storage.')
K.quiz('m', 'Ten seeds give accuracies with standard deviation 0.014. Model B beats A by 0.004 on one seed. You should', ['Ship B at once', 'Treat it as noise until it holds across many seeds', 'Delete A', 'Lower the seed'], 1, 'Smaller than the spread.', 'Compare means over seeds.')
K.quiz('m', 'Level 1 MLOps adds', ['Nothing', 'An automated training pipeline with continuous training', 'Only a new UI', 'Manual email of models'], 1, 'Pipeline automation.', 'Level 2 adds CI/CD for the pipeline.')
K.quiz('h', 'Sculley and colleagues (2015) argued that in real ML systems', ['The model code is most of the work', 'The model code is a small part, and the surrounding data and serving code holds most of the debt', 'Data never changes', 'Testing is unnecessary'], 1, 'Hidden technical debt.', 'Glue code, pipeline jungles, entanglement.')
K.quiz('h', 'Which is a model test rather than a code test?', ['A function returns a list', 'Accuracy on a held out set stays above 0.9 and predictions do not change when only the name changes', 'The file exists', 'Linting passes'], 1, 'Quality and behaviour.', 'From the ML test score.')
K.quiz('h', 'Lineage lets you answer', ['Which colour the dashboard is', 'Which code, data and parameters produced the model in production', 'How fast the GPU is', 'Who wrote Python'], 1, 'Data to model chain.', 'Needed for audits and rollbacks.')
K.quiz('x', 'In the style of a Google Cloud ML engineer exam: new labelled data arrives weekly and the pipeline code changes rarely. The most useful first investment is', ['Manual retraining every quarter', 'Continuous training: an automated pipeline triggered by new data, with evaluation gates', 'A bigger model', 'Turning monitoring off'], 1, 'Level 1.', 'CI/CD for code can come later.')
K.quiz('x', 'In the style of an AWS ML specialty question: an auditor asks how a loan decision from March was made. You need', ['The current model only', 'The registered model version, its training data fingerprint, code commit and parameters', 'The newest data', 'A new model'], 1, 'Lineage and run records.', 'Versions of everything.')

K.calc('e', 'A loop has 8 stages and 6 run automatically. Fraction automated?', '0.75', 'Automated over all.', ['Automated stages: 6.', 'All stages: 8.', eq('6 / 8 = 0.75')], check=0.75)
K.calc('e', 'Five runs without a seed scored 0.9, 0.8, 1.0, 0.8 and 0.9. Spread (highest minus lowest)?', '0.2', 'Max minus min.', ['Highest 1.0.', 'Lowest 0.8.', eq('1.0 &minus; 0.8 = 0.2')], check=0.2)
K.calc('m', 'Mean of those five scores?', '0.88', 'Add and divide by 5.', ['0.9 + 0.8 + 1.0 + 0.8 + 0.9 = 4.4.', 'There are 5 runs.', eq('4.4 / 5 = 0.88')], check=0.88)
K.calc('m', 'Population standard deviation of those five scores?', '0.0748', 'Square root of the average squared gap.', ['Gaps from 0.88: 0.02, &minus;0.08, 0.12, &minus;0.08, 0.02.', 'Squares add to 0.028, and 0.028 / 5 = 0.0056.', eq('&radic;0.0056 = 0.0748')], check=0.0748, tol=0.0005)
K.calc('m', 'Ten seeds give a standard deviation of 0.014. Standard error of the mean accuracy?', '0.0044', '&sigma; / &radic;n.', ['n = 10, &radic;10 = 3.162.', 'Divide.', eq('0.014 / 3.162 = 0.0044')], check=0.0044, tol=0.0001)
K.calc('m', 'A fingerprint keeps 12 hexadecimal characters. How many bits is that?', '48', 'Each hex character is 4 bits.', ['One hex digit has 16 values = 4 bits.', '12 digits.', eq('12 &times; 4 = 48 bits')], check=48)
K.calc('h', 'Three versions of a 2 GB dataset. Full copies cost 6 GB. A content store keeps v1 fully plus changes of 0.1 GB and 0.3 GB. GB saved?', '3.6', 'Full copies minus deduplicated size.', ['Deduplicated: 2 + 0.1 + 0.3 = 2.4 GB.', 'Full copies: 3 &times; 2 = 6 GB.', eq('6 &minus; 2.4 = 3.6 GB')], check=3.6)
K.calc('h', 'Accuracy starts at 92 and drops 0.5 points per week. With retraining every 8 weeks, accuracy just before a retrain?', '88', 'Linear decay.', ['8 weeks &times; 0.5 = 4 points lost.', 'Start at 92.', eq('92 &minus; 4 = 88')], check=88)
K.calc('h', 'A labelling mistake flips 40 of 569 labels. Percentage of wrong labels?', '7.03', 'Part over whole times 100.', ['40 / 569 = 0.0703.', 'Times 100.', eq('7.03 percent')], check=7.03, tol=0.005)
K.calc('x', 'In the style of an experiment design question: model A has mean accuracy 0.956 and B 0.962 over seeds, each with standard deviation 0.014 for one run. z score of one run each, using &sigma;&radic;2 for the difference?', '0.303', 'Difference over its standard deviation.', ['Difference 0.962 &minus; 0.956 = 0.006.', 'Its standard deviation: 0.014 &times; &radic;2 = 0.0198.', eq('0.006 / 0.0198 = 0.303, far below 2, so not significant')], check=0.303, tol=0.002)

K.assign('data_fingerprint', 'e', 'A data fingerprint',
         '<p>Write <code>data_fingerprint(rows)</code> that returns the first 12 characters of the SHA-256 hash of <code>repr(rows)</code> encoded as UTF-8. Use <code>hashlib</code>.</p>',
         """
import hashlib


def data_fingerprint(rows):
    # your code here
    pass
""", [('data_fingerprint([[1, 2], [3, 4]])', '1e258794ed04'), ('data_fingerprint([[1, 2], [3, 5]])', '23f12147ee03'), ('data_fingerprint([])', '4f53cda18c2b')],
         """
import hashlib


def data_fingerprint(rows):
    return hashlib.sha256(repr(rows).encode('utf-8')).hexdigest()[:12]
""", 'hashlib.sha256 takes bytes, so encode the repr text, then take hexdigest()[:12].', '<p>Change one value (4 to 5 in the second test) and the whole fingerprint changes, which is what makes it a reliable version id.</p>')
K.assign('best_run', 'm', 'Pick the best run',
         '<p>Write <code>best_run(runs, metric, higher_is_better)</code>. <code>runs</code> is a list of dictionaries with a <code>\'name\'</code> and metric values. Return the name of the run with the best value of <code>metric</code>. If two are equal, keep the first.</p>',
         """
def best_run(runs, metric, higher_is_better):
    # your code here
    pass
""", [("best_run([{'name': 'a', 'acc': 0.95}, {'name': 'b', 'acc': 0.97}], 'acc', True)", 'b'),
      ("best_run([{'name': 'a', 'rmse': 3.1}, {'name': 'b', 'rmse': 2.4}, {'name': 'c', 'rmse': 2.4}], 'rmse', False)", 'b'),
      ("best_run([{'name': 'x', 'acc': 0.9}], 'acc', True)", 'x')],
         """
def best_run(runs, metric, higher_is_better):
    best = runs[0]
    for r in runs[1:]:
        better = r[metric] > best[metric] if higher_is_better else r[metric] < best[metric]
        if better:
            best = r
    return best['name']
""", 'Keep the best so far and replace it only when a later run is strictly better in the right direction.', '<p>Accuracy is better when higher, errors such as RMSE when lower. Tracking tools ask the same question when you sort runs.</p>')
K.assign('seed_spread', 'm', 'Mean and spread over seeds',
         '<p>Write <code>seed_spread(scores)</code> that returns <code>[mean, std]</code> of the scores, using the population standard deviation (divide by n), both rounded to 4 decimals.</p>',
         """
def seed_spread(scores):
    # your code here
    pass
""", [('seed_spread([0.9, 0.8, 1.0, 0.8, 0.9])', [0.88, 0.0748]), ('seed_spread([0.5, 0.5])', [0.5, 0.0]), ('seed_spread([1.0, 0.0])', [0.5, 0.5])],
         """
import math


def seed_spread(scores):
    n = len(scores)
    mean = sum(scores) / n
    std = math.sqrt(sum((s - mean) ** 2 for s in scores) / n)
    return [round(mean, 4), round(std + 0.0, 4)]
""", 'Average the scores, then take the square root of the average squared distance from that mean.', '<p>Report a model as mean plus or minus standard deviation over seeds, for example 0.956 &plusmn; 0.014.</p>')

K.must('MLOps', 'Version, test, deploy, monitor and retrain ML. DevOps plus data and models.')
K.must('Levels', '0 manual, 1 automated training pipeline (continuous training), 2 CI/CD for the pipeline.')
K.must('Reproducible', 'Fix seeds, report spread over seeds, save run records: data fingerprint, params, metrics, versions.')
K.must('Versions', 'Code in Git, data by hash (DVC), models in a registry, environment in requirements or images. Lineage.')
K.must('Tests', 'Data, features, model quality and behaviour, infrastructure. Notebooks to tested functions.')
K.must('Why it matters', 'Models decay as data changes. Hidden technical debt lives outside the model code.')

T = K.topic(
    slug='mlops-lifecycle', topic='mlops-lifecycle', step=(1, 'Set up and plan', 'mlops-s1', 'Get your computer ready on macOS, Windows, Linux or ChromeOS, and learn what MLOps is and how to make a project reproducible.', 'Beginner'),
    title='The MLOps lifecycle and reproducible projects', short='MLOps lifecycle', badge='1.2', minutes=45,
    lead='See the whole loop from data to monitoring at three levels of automation, then make runs repeatable with seeds and run records, version data and models, and lay out a project that can grow into production.',
    desc='MLOps, DevOps, lifecycle, maturity levels, continuous training, technical debt, reproducibility, random seed, run record, data versioning, fingerprint, DVC, model registry, lineage, project structure, ML test score, data tests, model tests.',
    summary='The MLOps loop and maturity levels, seeds and run records, data and model versioning, and project layout.',
    keywords=['MLOps', 'lifecycle', 'maturity levels', 'reproducibility', 'random seed', 'run record', 'data versioning', 'DVC', 'model registry', 'lineage'],
    recap='<p>A model is a loop, not a file. Make every run repeatable, give data and models versions, and automate the loop one stage at a time.</p>',
    added='2026-11-14', leet=leet_items())
