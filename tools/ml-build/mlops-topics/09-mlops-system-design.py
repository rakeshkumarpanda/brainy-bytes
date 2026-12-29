# MLOps 4.1: designing an ML system end to end. Checked against Huyen, Designing Machine Learning Systems (2022),
# Kleppmann, Designing Data-Intensive Applications (2017) for capacity and latency, Sculley and colleagues, Hidden
# technical debt in machine learning systems (2015), Breck and colleagues, The ML test score (2017) for training-serving
# skew, Kohavi, Tang and Xu, Trustworthy Online Controlled Experiments (2020) for sample size and peeking, Covington,
# Adams and Sargin, Deep neural networks for YouTube recommendations (2016) for two stage retrieval and ranking, and
# Google's SRE workbook chapter on canarying releases.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, term, show, leet_items
from mlkit import link, ossteps

chapter('mlops-system-design')
K = Kit()
K.code('capacity_plan', r'''
# Back of the envelope sizing for a real time recommendation model, the first step of an ML system design.
import math

daily_users = 10_000_000          # people who open the app each day
requests_per_user = 20            # feed refreshes per user per day
peak_factor = 3                   # the busiest hour is 3 times the daily average
latency_s = 0.040                 # one prediction takes 40 ms on one worker
workers_per_replica = 4           # parallel workers in one container
headroom = 0.6                    # run replicas at 60 percent load so a spike or a lost replica is safe

avg_qps = daily_users * requests_per_user / 86_400
peak_qps = avg_qps * peak_factor
per_replica = workers_per_replica / latency_s                       # Little's law: throughput = concurrency / time
replicas = math.ceil(peak_qps / (per_replica * headroom))
print(f'average {avg_qps:,.0f} requests/s, peak {peak_qps:,.0f} requests/s')
print(f'one replica serves {per_replica:.0f} requests/s, so {replicas} replicas at {headroom:.0%} load')

candidates, ranked = 1_000_000, 50                                  # catalogue size and items shown
rank_cost = 1e-6                                                    # the ranking model needs 1 microsecond per item
print(f'Ranking all {candidates:,} items would take {candidates * rank_cost * 1000:,.0f} ms per request.',
      f'Retrieve 500 candidates cheaply first, and ranking takes {500 * rank_cost * 1000:.1f} ms. Show the top {ranked}.')

bytes_per_log = 2_000                                               # features, prediction and id of one request
per_day_gb = daily_users * requests_per_user * bytes_per_log / 1e9
print(f'Prediction logs: {per_day_gb:,.0f} GB a day, {per_day_gb * 90 / 1000:,.1f} TB for 90 days of training data')
''', long=True)

K.code('skew_check', r'''
# Training-serving skew: the same feature computed two different ways in training and in the live service.
import numpy as np
from sklearn.linear_model import LogisticRegression

rng = np.random.default_rng(1)
n = 20000
spend_30d = rng.gamma(2.0, 40.0, n)                                 # money spent in the last 30 days
visits_30d = rng.poisson(6, n)
missing = rng.random(n) < 0.15                                      # new customers have no spend history
churn = (rng.random(n) < 1 / (1 + np.exp(0.03 * (spend_30d - 60) + 0.25 * (visits_30d - 6)))).astype(int)


tr, te = slice(0, 15000), slice(15000, n)
FILL = np.median(spend_30d[tr][~missing[tr]])                      # learned once, from training rows only


def features_training(spend, visits, miss):
    """The data scientist's notebook: missing spend filled with the training median, spend in pounds."""
    s = np.where(miss, FILL, spend)
    return np.column_stack([s, visits])


def features_serving_buggy(spend, visits, miss):
    """The backend team's rewrite: missing spend becomes 0, and spend arrives in pence."""
    s = np.where(miss, 0.0, spend * 100)
    return np.column_stack([s, visits])


model = LogisticRegression(max_iter=1000).fit(features_training(spend_30d[tr], visits_30d[tr], missing[tr]), churn[tr])
offline = model.score(features_training(spend_30d[te], visits_30d[te], missing[te]), churn[te])
online = model.score(features_serving_buggy(spend_30d[te], visits_30d[te], missing[te]), churn[te])
print(f'offline accuracy (training features): {offline:.3f}')
print(f'online accuracy (serving features):   {online:.3f}')
p_off = model.predict_proba(features_training(spend_30d[te], visits_30d[te], missing[te]))[:, 1]
p_on = model.predict_proba(features_serving_buggy(spend_30d[te], visits_30d[te], missing[te]))[:, 1]
print(f'mean predicted churn: offline {p_off.mean():.3f}, online {p_on.mean():.3f}')
a = features_training(spend_30d[te], visits_30d[te], missing[te])
b = features_serving_buggy(spend_30d[te], visits_30d[te], missing[te])
differ = ~np.isclose(a, b).all(axis=1)
print(f'parity test (same raw rows through both paths): {differ.mean():.1%} of rows differ, so it fails before release')
print('Fix: one feature function, or a feature store, shared by training and serving.')
''', long=True)

K.code('ab_test', r'''
# Online A/B test of a new model: how many users you need, the test itself, and why peeking every day lies.
import numpy as np
from scipy.stats import norm

p_a, lift = 0.050, 0.005                       # old model converts 5.0 percent, we hope for 5.5 percent
alpha, power = 0.05, 0.80
z_a, z_b = norm.ppf(1 - alpha / 2), norm.ppf(power)
p_bar = p_a + lift / 2
n = int(np.ceil((z_a + z_b) ** 2 * 2 * p_bar * (1 - p_bar) / lift ** 2))
print(f'users needed per group: {n:,}   (z {z_a:.2f} and {z_b:.2f})')


def z_test(conv_a, conv_b, n_a, n_b):
    pa, pb = conv_a / n_a, conv_b / n_b
    pool = (conv_a + conv_b) / (n_a + n_b)
    z = (pb - pa) / np.sqrt(pool * (1 - pool) * (1 / n_a + 1 / n_b))
    return z, 2 * (1 - norm.cdf(abs(z)))


rng = np.random.default_rng(7)
conv_a, conv_b = rng.binomial(n, p_a), rng.binomial(n, p_a + lift)
z, p = z_test(conv_a, conv_b, n, n)
print(f'one real test: A {conv_a / n:.4f}  B {conv_b / n:.4f}  z {z:.2f}  p {p:.4f}  ->',
      'ship B' if p < alpha else 'no clear winner')

# 2000 A/A tests: both groups get the SAME model, so every "significant" result is a false alarm
days, per_day, sims = 20, n // 20, 2000
end_only = peeking = 0
for _ in range(sims):
    a = rng.binomial(per_day, p_a, days).cumsum()
    b = rng.binomial(per_day, p_a, days).cumsum()
    seen = per_day * np.arange(1, days + 1)
    pvals = [z_test(a[d], b[d], seen[d], seen[d])[1] for d in range(days)]
    end_only += pvals[-1] < alpha
    peeking += min(pvals) < alpha
print(f'false alarms when you look once at the end: {end_only / sims:.1%}')
print(f'false alarms when you stop on the first day with p < 0.05: {peeking / sims:.1%}')
''', long=True)

K.code('load_test', r'''
# A small load test for a model API, using only the Python standard library.
#   python load_test.py                                  tests a built-in demo server (4 workers, 20 ms a prediction)
#   python load_test.py --url http://127.0.0.1:8000/predict   tests your own FastAPI or Docker service from MLOps 2.2 and 2.3
import argparse
import json
import statistics
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLOWER = {'sepal_length': 5.9, 'sepal_width': 3.0, 'petal_length': 5.1, 'petal_width': 1.8}
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # talk to the server directly
WORKERS = threading.Semaphore(4)                                     # the demo server can work on 4 requests at once


class DemoModel(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        with WORKERS:                                                # extra requests wait in a queue here
            time.sleep(0.020)                                        # pretend the model needs 20 ms
        body = json.dumps({'species': 'virginica', 'probability': 0.97}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):                                    # keep the terminal quiet
        pass


class DemoServer(ThreadingHTTPServer):
    request_queue_size = 128                                         # the default backlog of 5 is too small for 16 users


def one_call(url):
    data = json.dumps(FLOWER).encode()
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    start = time.perf_counter()
    with NO_PROXY.open(req, timeout=10) as r:
        r.read()
    return (time.perf_counter() - start) * 1000


def run_level(url, users, total):
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=users) as pool:
        ms = sorted(pool.map(lambda _: one_call(url), range(total)))
    seconds = time.perf_counter() - start
    pct = lambda q: ms[min(len(ms) - 1, int(q * len(ms)))]
    return total / seconds, statistics.median(ms), pct(0.95), pct(0.99)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', help='the /predict address of a running service')
    ap.add_argument('--requests', type=int, default=300)
    args = ap.parse_args()
    url, server = args.url, None
    if not url:
        server = DemoServer(('127.0.0.1', 0), DemoModel)              # port 0: the system picks a free port
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/predict'
        print('No --url given, so testing the built-in demo server: 4 workers, 20 ms a prediction')
    one_call(url)                                                    # warm up
    print(f'{"users":>5s} {"req/s":>7s} {"p50 ms":>7s} {"p95 ms":>7s} {"p99 ms":>7s}')
    for users in [1, 2, 4, 8, 16]:
        rps, p50, p95, p99 = run_level(url, users, args.requests)
        print(f'{users:5d} {rps:7.0f} {p50:7.1f} {p95:7.1f} {p99:7.1f}')
    print("Little's law: requests/s is about users / latency until the workers are full.")
    print('After that, more users only make every request wait longer.')
    if server:
        server.shutdown()


if __name__ == '__main__':
    main()
''', long=True)

WHY_LOAD = 'A load test needs real network calls to a server on your machine, which a browser page cannot make.'
REAL_RUN = term(['$ docker run -d --rm --name lt -p 8000:8000 iris-api:1.0.0',
                 '$ curl http://127.0.0.1:8000/health',
                 '{"status":"ok","model_version":"1.0.0"}',
                 '$ python load_test.py --url http://127.0.0.1:8000/predict --requests 200',
                 'users   req/s  p50 ms  p95 ms  p99 ms',
                 '    1     446     2.1     2.7     3.6',
                 '    2     792     2.3     3.4     4.2',
                 '    4    1060     3.5     5.8     7.9',
                 '    8    1182     6.3    10.3    11.7',
                 '   16    1180    12.1    19.1    20.5',
                 '$ docker stop lt'], 'A real run against the Docker image from MLOps 2.3 (Linux)')

LT_MAC = ('<ol><li>Start Docker Desktop, then start the image you built in MLOps 2.3. Without Docker, start the FastAPI service from MLOps 2.2 with <code>uvicorn fastapi_serve:app --port 8000 --workers 4</code>. Both accept the same flower fields.</li>'
          '<li>Wait until the health check answers, then run the load test in a second Terminal window.</li>'
          '<li>Compare the table with the real run below. Apple Silicon Macs are usually faster than the cloud machine used for this page.</li></ol>'
          + term(['docker run -d --rm --name lt -p 8000:8000 iris-api:1.0.0', 'curl http://127.0.0.1:8000/health', 'python3 load_test.py --url http://127.0.0.1:8000/predict', 'docker stop lt'], 'Terminal (macOS)'))
LT_WIN = ('<ol><li>Start Docker Desktop (it uses WSL 2), then run the container in PowerShell. Or start the FastAPI service with uvicorn as in MLOps 2.2, which also runs on Windows.</li>'
          '<li>Use <code>127.0.0.1</code> rather than <code>localhost</code>. On Windows localhost may try the IPv6 address first, which adds a delay to every request and spoils the timings.</li>'
          '<li>In PowerShell <code>curl</code> is an alias of Invoke-WebRequest, so type <code>curl.exe</code> to get the real curl.</li></ol>'
          + term(['docker run -d --rm --name lt -p 8000:8000 iris-api:1.0.0', 'curl.exe http://127.0.0.1:8000/health', 'python load_test.py --url http://127.0.0.1:8000/predict', 'docker stop lt'], 'PowerShell (Windows)'))
LT_LINUX = ('<p>Docker commands need <code>sudo</code> unless your user is in the docker group (log out and in again after adding it). Close other heavy programs while measuring, because they share the same CPU.</p>'
            + term(['sudo usermod -aG docker $USER        # once, then log out and in', 'docker run -d --rm --name lt -p 8000:8000 iris-api:1.0.0', 'curl http://127.0.0.1:8000/health', 'python3 load_test.py --url http://127.0.0.1:8000/predict', 'docker stop lt'], 'Terminal (Linux)'))
LT_CHROME = ('<p>Docker Desktop does not run on ChromeOS. Start the FastAPI service from MLOps 2.2 with uvicorn inside the Linux environment and test it from a second Linux terminal. The Linux environment has fewer CPU cores than the Chromebook itself, so expect lower numbers.</p>'
             + term(['source .venv/bin/activate', 'uvicorn fastapi_serve:app --port 8000 --workers 2 &', 'python3 load_test.py --url http://127.0.0.1:8000/predict', 'kill %1                               # stop the server'], 'Terminal (ChromeOS Linux)'))

K.lesson('frame', 'Start with the problem, then size the system', f'''
<h3>The kitchen for a wedding with four hundred guests</h3>
<p>Zuzka cooks well. At her table there is room for six, and everybody asks for a second helping. Now her cousin asks her to cook for her wedding, for four hundred. Zuzka does not take out her recipe book first. She takes a pencil. Four hundred portions of goulash at 300 grams are 120 kilograms. Her largest pot holds ten. So she would have to cook twelve times, two and a half hours each time. That makes thirty hours. The party begins at six.</p>
<p>She has not yet peeled a single onion, and she already knows the most important thing. The recipe is not the difficulty. She needs larger pots, or more stoves, or a dish that can be prepared the day before.</p>
<p>With a model it is just the same. In the chapters so far you have cooked for six. Everything worked on your laptop. Now it is to be used by ten million people, and the first question is not which model. The first question is how many, how fast and how fresh.</p>
{wwh('<b>ML system design</b> is the plan for everything around a model: data pipelines, features, training, serving, evaluation and monitoring, sized for real traffic.',
     'In production the model is a small part of the code. Most failures come from the system around it: slow serving, features that differ between training and serving, or a rollout with no way back. Interviews at large companies test exactly this.',
     'Turn every requirement into a number, do quick arithmetic for traffic, latency and storage, and let those numbers choose the design.')}
{steps('A framework for any ML system design question', [
    'Clarify the goal: the business metric (for example watch time or fraud losses) and the ML task that serves it (ranking, classification).',
    'Write the requirements: how many users, how fast an answer must be, how fresh the data, what a wrong answer costs, privacy and fairness limits.',
    'Design the data: where labels come from, which features, how they are computed for training and for serving.',
    'Choose the model: start with a simple baseline, then the model that fits the latency and the data.',
    'Design serving: batch or online, one stage or retrieval then ranking, and how many replicas.',
    'Plan evaluation: offline metrics first, then a shadow run, a canary and an online A/B test.',
    'Plan operations: monitoring, retraining and rollback (MLOps 3.1 and 3.2).'])}
<p>Notice how late the model comes in this list. It is only the fourth of seven points. Many people begin with it, because it is the interesting part. But if the answer has to be there in ten milliseconds, half of all models are out from the start. And if nobody can say where the right answers for learning are to come from, there is nothing to choose at all.</p>
<h3>Doing sums on the back of an envelope</h3>
{run('capacity_plan')}
<p>The program does what Zuzka did with her pencil. Ten million people open the app and look at twenty pages each. That is two hundred million requests a day. A day has 86,400 seconds, so on average there are 2,315 per second. But people do not come evenly. In the evening it is three times as many, 6,944. One has to build for the evening, not for the average. A restaurant that has enough chairs for the average of a day has half of its guests standing at eight in the evening.</p>
<p>Then it says how much one kitchen manages. Four workers, each busy for 40 milliseconds with one request, make a hundred per second. If one lets them work at only sixty percent so that there is room for a rush, one needs 116 kitchens. This number is not exact. It does not have to be. It says that three will not do and that a thousand would be a waste.</p>
<p>The second half is more surprising. In the catalogue there are a million articles. To score a single one takes a millionth of a second. That sounds like nothing. For all of them it is a whole second, and nobody waits that long. So it is done in two steps. First a quick and rough method fishes out five hundred that might fit. Then the good model looks only at these, and that takes half a millisecond. A librarian works in the same way. She does not read all the books in the house in order to recommend one to you. She goes to the right shelf and thinks carefully there.</p>
{note('Ten million daily users with 20 requests each average 2,315 requests per second and peak at 6,944. One replica with 4 workers at 40 ms handles 100 per second, so 116 replicas keep each at 60 percent load. Ranking a million items per request would take a full second, which is why recommenders retrieve 500 candidates first.', 'exam')}
{fxs(fx('Average load', 'QPS = daily requests / 86,400', 'A day has 86,400 seconds.', key=True),
     fx('Little&rsquo;s law', 'L = &lambda; &times; W', 'Requests in the system = arrival rate &times; time each one spends. So throughput = workers / latency.', key=True),
     fx('Replicas', 'replicas = &lceil; peak QPS / (per replica QPS &times; target load) &rceil;', 'A target load of 0.6 leaves room for spikes and a failed replica.'))}
<p>Do these sums aloud when somebody asks you in an interview. Nobody expects the right number. They want to see that you ask how many guests are coming before you begin to talk about goulash.</p>
{src('Huyen, Designing Machine Learning Systems (2022) chapters 1 and 2, and Kleppmann, Designing Data-Intensive Applications (2017) chapter 1.')}
''', kw=['ML system design', 'requirements', 'capacity planning', 'QPS', "Little's law", 'replicas', 'back of the envelope'])

K.lesson('serve', 'Batch, online and streaming predictions', f'''
<h3>Three kinds of weather report</h3>
<p>There is the calendar on the kitchen wall that says &ldquo;July, mostly dry&rdquo;. It was printed a year ago, costs nothing and is good enough for planning a holiday. There is the telephone call to the weather station: &ldquo;Can I set out in the boat now?&rdquo; One gets an answer at once, for this place and this hour. And there is the siren at the harbour. Nobody asks it. It goes off by itself as soon as the wind passes a certain strength.</p>
<p>These are the three ways in which a model can deliver its answers. Calculated ahead for everybody, on request, or whenever something happens.</p>
{versus('Three ways to deliver predictions', ['', 'Batch', 'Online (on request)', 'Streaming'], [
    ['When it predicts', 'On a schedule, for everyone', 'When a request arrives', 'When an event arrives'],
    ['Latency', 'Hours, results read from a table', 'Milliseconds', 'Seconds'],
    ['Feature freshness', 'As old as the last run', 'Request data plus stored features', 'Features updated from the event stream'],
    ['Example', 'Nightly churn scores for the sales team', 'Fraud check during a payment', 'Live delivery time estimates'],
    ['Main risk', 'Stale scores, wasted work for inactive users', 'Tail latency and cost', 'Complex pipelines (Kafka, Flink)']],
    'Many systems mix them: batch for heavy features, online for the final score.')}
<p>One rarely has to choose only one of them. A usual mixture looks like this. During the night the slow things are calculated, for example what somebody has bought in the past year. During the day, when the person opens the page, only the little that is new is added and the final score is calculated. The calendar on the wall and the telephone call together.</p>
<h3>The same word for two different things</h3>
{wwh('<b>Training-serving skew</b> means the model sees features in production that were computed differently from the ones it was trained on. A <b>feature store</b> keeps one definition of each feature and serves it both to training jobs (as of a past date) and to the live service (the latest value).',
     'Skew is silent. The service answers, the offline score looked great, and the live accuracy is poor. It is one of the most common reasons why a model that won offline loses online.',
     'Compute every feature with one shared function or a feature store, log the features the service actually used, and add a parity test that sends the same raw rows through the training path and the serving path.')}
<p>There is a mistake that nearly every team makes once. The person who trains the model calculates a column in a notebook, for example the money spent in the last thirty days. Later somebody else builds the service and calculates the same column again, in different code. It has the same name. It is only not the same number.</p>
<p>Two carpenters agree on a board with a length of twelve. The one means inches, the other centimetres. Both have measured carefully. On the building site the board does not fit, and each of them can prove that he did everything right.</p>
{run('skew_check')}
<p>In the program the two differences are quite ordinary ones. In the training a missing value was filled with the middle one, in the service with zero. In the training the amounts are in pounds, in the service in pence. The model scores 0.730 in the test and 0.550 in use. There is no error message. The service answers with 200 throughout.</p>
<p>The most important line is the second from the bottom. The same raw rows are sent through both paths, and the results are compared. In a hundred percent of the rows they differ. This test takes no knowledge of machine learning, no labels and no waiting for weeks. It is a comparison of two numbers. Whoever runs it once before the release will not have this chapter&rsquo;s most expensive problem.</p>
{note('The model scored 0.730 offline. The serving code filled missing spend with 0 instead of the training median and received spend in pence, not pounds, so live accuracy fell to 0.550 and the mean predicted churn collapsed from 0.435 to 0.124. A parity test on the same raw rows finds the difference on 100 percent of rows before release.', 'warn')}
<p>The better remedy is not to have two paths in the first place. One function that both use. In large companies there is a shared store for it, a feature store, in which each column has exactly one definition.</p>
{deep('Two stage recommenders', '<p>Large recommenders answer in two stages. <b>Retrieval</b> picks a few hundred candidates out of millions with a cheap method, such as nearest neighbours of a user embedding in a vector index. <b>Ranking</b> scores only those candidates with a heavier model that uses many features. Some systems add a third <b>re-ranking</b> step for business rules such as diversity and freshness. The capacity program above shows why: at 1 microsecond an item, ranking everything takes 1,000 ms, ranking 500 candidates takes 0.5 ms.</p>')}
{src('Huyen (2022) chapter 7, Covington, Adams and Sargin, Deep neural networks for YouTube recommendations (2016), and Breck and colleagues, The ML test score (2017).')}
''', kw=['batch prediction', 'online prediction', 'streaming', 'training-serving skew', 'feature store', 'parity test', 'retrieval and ranking'])

K.lesson('rollout', 'Shadow, canary and rollback', f'''
<h3>The new bridge and the lorries</h3>
<p>When a new bridge is finished, it is not opened with a ribbon and a traffic jam. First come lorries full of gravel, without any passengers, and engineers lie underneath with measuring instruments. Then one lane is opened. Then the second. And the old bridge is left standing beside it for a few months. It costs money and it is ugly, and still nobody would tear it down on the first day.</p>
<p>A new model has passed all the tests. But tests are gravel. They cannot show everything that real people do.</p>
{viz('mlrollout')}
<p>In the animation begin with &ldquo;A good model&rdquo; and watch the share of the users grow from stage to stage. Then choose &ldquo;A model with a hidden bug&rdquo;. In the first stage, shadow, it sees all the requests, but nobody sees its answers. There it looks perfectly healthy. Only when one percent of the users really act on its answers does the fault show up. The limit is broken, and within seconds everyone is back on the old version. About a thousand requests were affected and not a hundred thousand.</p>
<p>That is the whole idea. One cannot prevent every mistake. One can decide beforehand how many people it is allowed to reach.</p>
{wwh('A <b>shadow deployment</b> sends a copy of live requests to the new model and logs its answers without showing them. A <b>canary</b> gives the new model to a small share of users and grows the share step by step. A <b>guardrail</b> is a metric with a limit, such as error rate or latency, checked after every step.',
     'Offline tests never cover everything real users do. A gradual rollout limits how many people a bad model can hurt, and an automatic rollback fixes it in seconds instead of hours.',
     'Run in shadow first to compare answers and latency. Then route 1, 5, 25, 50 and 100 percent of traffic, check the guardrails at each step, and keep the old version deployed until the new one has been stable for a while.')}
{table(['Strategy', 'Users see the new model', 'Good for', 'Watch out for'], [
    ['Shadow', 'No', 'Latency, crashes, agreement with the old model', 'Cannot measure user reactions, doubles compute'],
    ['Canary', 'A small growing share', 'Catching bugs with little harm', 'Small shares need time to show rare problems'],
    ['Blue-green', 'All at once, with an instant switch back', 'Simple, fast rollback', 'No gradual exposure'],
    ['A/B test', 'A fixed random half (or share)', 'Measuring the effect on a business metric', 'Needs enough users and a fixed plan'],
    ['Multi-armed bandit', 'More traffic to the version that is winning', 'Many variants, short campaigns', 'Harder to read the final effect']])}
<p>The five ways in the table are not competitors. Often one follows another. First in the shadow, to see whether it is fast enough and does not crash. Then a small share, to see whether anything goes wrong. And then a proper comparison with two groups, to see whether it is any better at all. The first two answer the question &ldquo;does it do any harm&rdquo;. Only the third answers the question &ldquo;does it do any good&rdquo;.</p>
<p>Three things have to be settled before the first stage begins. Which number is the limit. How long one waits at each stage. And who, or better what, switches back. If it says &ldquo;then we will have a look&rdquo;, then at the decisive moment nobody will want to be the one who spoils the release. A program has no such scruples.</p>
{src('Google, The Site Reliability Workbook (2018), chapter 16, Canarying releases.')}
''', kw=['shadow deployment', 'canary release', 'guardrail metric', 'rollback', 'blue-green deployment', 'multi-armed bandit'])

K.lesson('abtest', 'A/B testing a new model', f'''
<h3>Tasting the soup too often</h3>
<p>A cook wants to know whether his soup tastes better with thyme. He asks each guest and counts. After the first ten it stands at seven to three for thyme. He is delighted, stops counting and changes the menu. If he had gone on asking, it would have been fifty to fifty after a hundred guests. The seven to three was chance, and he stopped at exactly the moment at which chance was on his side.</p>
<p>This is the most common way of deceiving oneself with a comparison, and it does not feel like deceit at all. One looks every day, and one stops when the result is good.</p>
{viz('mlpeek')}
<p>In the animation forty comparisons run at the same time, and in none of them is there any difference. Both groups get the same model. The lines wander up and down by chance alone. Choose &ldquo;Check once, on day 20&rdquo; first. At the end only a few lines lie outside the band, as is to be expected. Then &ldquo;Check every day&rdquo;. Now it counts if a line has touched the edge even once, on any day. There are far more of these. Each of them would have been announced as a victory.</p>
{wwh('An <b>A/B test</b> assigns users at random to the old model (A) or the new one (B) and compares a metric such as conversion. A <b>two proportion z test</b> says whether the difference is larger than chance. The <b>sample size</b> is fixed before the test from the smallest lift worth detecting.',
     'Offline gains often vanish online, because users react to the model and the offline metric is only a proxy. A randomised test is the only reliable way to measure the real effect, but only if it is run honestly.',
     'Choose the metric, the smallest lift that matters (minimum detectable effect, MDE), &alpha; and power. Compute n per group, run until both groups reach n, then test once. Watch guardrail metrics during the test, but do not stop early because the p value looks good.')}
<h3>Working out beforehand how many one has to ask</h3>
{run('ab_test')}
<p>The first line answers a question that has to be asked before the start. Up to now five out of a hundred visitors buy something. We hope for five and a half. How many people do we need in order to see such a small difference at all. The answer is 31,235 in each group. People are always shocked by this number. It becomes understandable if one thinks of the noise. In a group of a thousand, 50 buyers are expected, but 43 or 58 would also be quite normal. In this noise a difference of five cannot be heard.</p>
<p>Then comes a real comparison. 4.98 percent against 5.37, and a p value of 0.0289. It lies below 0.05, so the new one wins. And then the program plays through two thousand comparisons between two identical models. Whoever looks once at the end is wrong in 4.4 percent of the cases. That is roughly what was promised. Whoever looks every day and stops at the first good value is wrong in 22 percent. More than one victory in five, out of nothing.</p>
{note('To detect a lift from 5.0 to 5.5 percent with &alpha; = 0.05 and 80 percent power you need 31,235 users per group. In 2,000 A/A tests a single look at the end gave 4.4 percent false alarms, close to the promised 5. Stopping on the first day with p &lt; 0.05 gave 22.0 percent, more than four times as many.', 'exam')}
{fxs(fx('Sample size per group', 'n = (z<sub>1&minus;&alpha;/2</sub> + z<sub>1&minus;&beta;</sub>)&sup2; &middot; 2 p&#772;(1 &minus; p&#772;) / &delta;&sup2;', 'p&#772; is the average rate, &delta; the lift. Halving &delta; needs four times the users.', key=True),
     fx('Two proportion z test', 'z = (p<sub>B</sub> &minus; p<sub>A</sub>) / &radic;( p(1 &minus; p)(1/n<sub>A</sub> + 1/n<sub>B</sub>) )', 'p is the pooled rate of both groups.', key=True),
     fx('Many looks', 'P(at least one false alarm) &le; 1 &minus; (1 &minus; &alpha;)<sup>k</sup>', 'An upper limit for k looks. Real looks share data, so the true rate is lower but still far above &alpha;.'))}
<p>Keep the first formula in mind in this form: a difference half as large needs four times as many people. That is why one rarely tests tiny improvements by themselves. And if you cannot get so many people together, say so beforehand. A comparison that is too small does not answer &ldquo;no&rdquo;. It answers &ldquo;I do not know&rdquo;, and it is often heard as &ldquo;no&rdquo;.</p>
<p>You are allowed to look every day, by the way, at the numbers that warn you of harm. If the new model causes crashes, you stop at once. Only the victory may not be declared early.</p>
{src('Kohavi, Tang and Xu, Trustworthy Online Controlled Experiments (2020) chapters 2, 17 and 18.')}
''', kw=['A/B test', 'minimum detectable effect', 'sample size', 'statistical power', 'z test', 'peeking', 'A/A test', 'sequential testing'])

K.lesson('load', 'Load test your model service on your own computer', f'''
<h3>How many people can the raft carry</h3>
<p>On the raft it says &ldquo;at most 8 persons&rdquo;. Somebody worked this out at a desk. A careful raftsman nevertheless lets people get on one after the other on the first day, close to the bank, and watches the waterline. With six it lies well. With nine the first feet get wet. Now he knows it, and not merely from a sign.</p>
<p>Your calculation from the first lesson is the sign. It said that one worker manages so many requests. A load test lets the people get on.</p>
{wwh('A <b>load test</b> sends many requests at once to a service and records throughput (requests per second) and latency percentiles at growing numbers of simultaneous users.',
     'Capacity plans are guesses until you measure. A load test shows the real requests per second of one replica, the number you divide the peak by, and the point where latency starts to climb.',
     'Start the service from MLOps 2.2 or the Docker image from MLOps 2.3, run the load test against it, and find the number of users where requests per second stop growing. Use that, with headroom, in the capacity plan.')}
{local('load_test', WHY_LOAD)}
<p>The program sends requests to a small practice server which can work on four at the same time and needs 20 milliseconds for each. First comes one user, then two, four, eight, sixteen. The numbers are a little different in each run. Watch how they move.</p>
<p>From one to four users the number of requests per second grows with them, and the waiting time stays the same. There is room on the raft. From eight on the number of requests hardly grows any more. It sticks just below two hundred. But the waiting time doubles, and with sixteen it doubles again. The four workers are busy, and everybody else is standing in the queue. More users do not bring more output from here on. They only bring more waiting.</p>
<p>This bend is the number that you are looking for. Not the largest possible throughput but the point at which the waiting begins.</p>
{note('The built-in demo server can work on 4 requests at once, each taking 20 ms, so Little&rsquo;s law predicts 4 / 0.020 = 200 requests per second. The test gets close to 200 with 4 users and stays just under 200 with 8 and 16 users, while the median latency rises from about 21 ms to about 40 ms and then higher. Past the saturation point, more users only add waiting time. Timings change a little on every run.', 'exam')}
{ossteps('Start the model service and load test it', LT_MAC, LT_WIN, LT_LINUX, LT_CHROME)}
{REAL_RUN}
<p>These are measurements of the real container from the chapter on Docker. Look for the bend yourself. Between four and eight users it still rises a little, from 1,060 to 1,182, and after that no more. So one such container manages almost twelve hundred requests per second, much more than the hundred in our example with 40 milliseconds, because this small model calculates so quickly.</p>
{note('The real FastAPI container from MLOps 2.3 levelled off at about 1,180 requests per second from 8 users, while its p50 went from 2.1 ms to 12.1 ms at 16 users. For the 6,944 requests per second peak, that machine would need about 10 such replicas at 60 percent load, a number you can now defend.', 'tip')}
<p>One word of warning. Test only services that belong to you, and never the one that real people are using at the moment. A load test looks from outside exactly like an attack.</p>
{src('Python documentation: http.server, urllib.request and concurrent.futures.')}
''', kw=['load test', 'throughput', 'saturation', 'latency percentiles', 'concurrency', 'ThreadPoolExecutor'])

K.lesson('case', 'Worked design: real time fraud detection', f'''
<h3>A whole design, thought through once</h3>
<p>Now all of it comes together. Read the task first and then put the page aside for ten minutes. Write down on a sheet what you would ask and how you would begin.</p>
{scene('A payment company asks for a fraud model', '<p>Every card payment must be approved or blocked within 100 ms, at a peak of 3,000 payments a second. Fraud is about 0.1 percent of payments. A missed fraud costs the full amount, and a wrongly blocked payment costs an angry customer. Fraud labels arrive weeks later, when customers dispute charges.</p>')}
<p>Begin with what hurts. If a fraud is missed, the whole amount is gone. If an honest customer is stopped, she stands at the till with a full trolley and is embarrassed. So there are two sorts of mistake, and they do not cost the same. Now the number of 0.1 percent. A model that always says &ldquo;no fraud&rdquo; is right in 99.9 percent of the cases. It is worthless. So accuracy is the wrong measure, and this sentence belongs right at the beginning of every answer.</p>
<p>Then the time. A hundred milliseconds for everything, including the way there and back. Perhaps twenty are left for the model. With 3,000 payments per second and 20 milliseconds each, sixty are being worked on at any moment. At sixty percent load one needs a hundred workers.</p>
<p>Then the most awkward thing. The truth arrives weeks later. So in the first days after a release one cannot know whether the model recognises fraud. What can one measure in the meantime. The share of the blocked payments. If it jumps from 0.2 to 2 percent overnight, something is wrong, whatever the truth will be later.</p>
{table(['Part of the design', 'Choice', 'Why', 'Chapter'], [
    ['Metric', 'Fraud losses saved, with a cap on wrongly blocked good payments', 'Accuracy is useless at 0.1 percent fraud', 'ML 2.x metrics'],
    ['Features', 'Payment amount, merchant, card history counts over 1 hour and 30 days', 'History counts come from a feature store, updated from the payment stream', 'This chapter'],
    ['Model', 'Gradient boosted trees, a few milliseconds per payment', 'Strong on tabular data, fast, explainable with SHAP', 'MLOps 3.3'],
    ['Serving', 'Online, inside the payment flow, rules as a fallback', 'Must decide before the payment completes', 'MLOps 2.2'],
    ['Rollout', 'Shadow for two weeks, then canary with guardrails on block rate', 'Fraud labels are slow, so start with safe signals', 'This chapter'],
    ['Monitoring', 'Score PSI, block rate, latency p99, dispute rate when labels arrive', 'Fraudsters adapt, so concept drift is certain', 'MLOps 3.2'],
    ['Retraining', 'Weekly through the tested pipeline and the registry gate', 'New fraud patterns appear all the time', 'MLOps 3.1']])}
<p>Compare the table with your sheet. It does not matter whether you have chosen the same things. What matters is whether you have a reason in each row. The word &ldquo;because&rdquo; is worth more than the name of any tool.</p>
<p>Look at the row about serving once more, at &ldquo;rules as a fallback&rdquo;. If the model does not answer in time, the payment still has to be decided. A few simple rules, such as &ldquo;small amounts at a shop where the customer often buys are allowed&rdquo;, are then better than an error message. Good designs always answer the question of what happens when the clever part is missing.</p>
{note('Interviewers look for the trade-offs, not one right answer. Say what you would measure, what you would try first, and how you would know it failed.', 'tip')}
<h3>A second example: the ski bus of Tirano</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the valley near Tirano a bus company runs shuttle buses to the ski slopes. Each morning Fabrizio decides how many buses he sends to which stop. Too few, and families stand in the snow. Too many, and empty buses drive up the mountain. He has asked his niece Chiara, who has finished her studies, whether a model could help him.</p>
<p>She comes with a sheet of paper and asks him questions for an hour. How early does he have to decide. By five in the morning, as the drivers get up then. How many stops. Thirty four. What is worse, one bus too many or one too few. One too few, by a long way, because these people do not come back. How does he know afterwards what would have been right. The drivers count the passengers, and since last winter they also note how many had to stay behind.</p>
<p>After this hour the design is nearly finished, and the word model has not yet been spoken. Thirty four stops, once a day, at four in the morning. No service has to run, no server waits for requests. A small program calculates at night and sends a table to his telephone. Whoever had begun with the tools would have built him a web service with three containers.</p>
<p>For the first model she takes the average of the past three Saturdays, or of the past three weekdays. She calls it the baseline. The second one also looks at the snow report and the school holidays. In the test with last winter&rsquo;s data it leaves only half as many people standing.</p>
<p>But Fabrizio does not simply switch over. For two weeks he goes on deciding himself, and the table is only compared with it in the evening. In the first week it is badly wrong once, on a day on which a race takes place. Nobody had told the model about it. Chiara adds a column for special events. In the third week he follows the table at six of the stops, and at the others he decides himself. At the end of January it is all of them.</p>
<p>In February there is a week in which the buses to one of the villages are always half empty. The column for the snow comes from the weather service, and there somebody has changed it from centimetres to metres in the new version. For the model there was hardly any snow left. Chiara compares the numbers of the night with those from the training, sees the factor of a hundred within five minutes, and writes a check that looks at this every night.</p>
<p>In all, the model consists of forty lines. The questions, the comparison, the check and the slow switching over took nine tenths of the time. That is the usual ratio.</p>
<h3>A wrong belief: a good design has many boxes</h3>
<p>In drawings from large companies there are thirty boxes with arrows between them, and one gets the impression that this is what it has to look like. But every box is something that can break down at night. These companies did not begin with thirty. They added one each time they could no longer do without it.</p>
<p>A good design is the simplest one that fulfils the numbers. If you leave out a box and can say why, that is a better sign than three more that you could not explain.</p>
''', kw=['fraud detection', 'case study', 'class imbalance', 'real time features', 'fallback rules', 'design interview'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>How far you go</h3>
<p>At the beginning you see that the model is only one part and that before it there are questions and after it there is a round to be made.</p>
<p>Then you do the sums. How many per second, how many workers, how many people for a comparison. Someone with experience prevents the two paths from differing, releases in stages and waits with the victory until the number of people has been reached. And someone who leads the design reviews of others mainly asks questions, and usually the first one is what this is all for.</p>
{ladder(
    '<p>See a model as one part of a bigger system that collects data, answers users and needs watching.</p>',
    '<p>Size a system with QPS, Little&rsquo;s law and replicas, choose batch or online serving, and load test a service.</p>',
    '<p>Prevent training-serving skew, roll out with shadow and canary steps, and run an A/B test with a fixed sample size.</p>',
    '<p>Design multi stage recommenders and real time feature pipelines, use sequential tests and variance reduction such as CUPED, and lead design reviews.</p>')}
{grow('Explain the parts of an ML system.',
      'Size, serve and safely release a model.',
      'Design and defend a complete ML system in an interview or at work.')}
''', kw=['beginner', 'expert', 'CUPED', 'sequential testing'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Take the pencil first. How many guests, how fast, how fresh, and which mistake costs more. These numbers choose the design for you.</p>
<p>One definition for each column, for training and for use. Let new things out in small steps, with a limit that was fixed beforehand and a way back. Compare honestly, with a number of people that you worked out earlier, and look for the winner once. And measure where the raft begins to sink before the guests get on.</p>
{recap([
    'Turn requirements into numbers: 10 million users &times; 20 requests is 2,315 per second on average, 6,944 at peak, 116 replicas at 60 percent load.',
    'Choose batch, online or streaming serving. Retrieve cheaply, then rank: 500 candidates take 0.5 ms instead of 1,000 ms.',
    '<b>Training-serving skew</b> took accuracy from 0.730 to 0.550. Share one feature function or a feature store and add a parity test.',
    'Release in steps: shadow, canary with guardrails, automatic rollback. A/B test with a fixed n (31,235 per group). Peeking raised false alarms from 4.4 to 22 percent.',
    'Load test on your own computer: throughput levels off at workers / latency, and after that only waiting time grows.'],
    'Coming next: revising every MLOps chapter for interviews and certification exams.')}
<p>Something for today: choose an app that you use every day and in which something is recommended to you. Estimate on a sheet of paper how many people open it per day, how many requests per second that makes in the evening, and how many workers would be necessary at 40 milliseconds each. It takes five minutes, and you will never look at the app again as before.</p>
{files('Three tasks: replicas from traffic, A/B test sample size, and a canary guardrail check.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why size a system with numbers before choosing a design?', ['It looks professional', 'Traffic, latency and storage numbers decide which designs are possible', 'Numbers are required by law', 'It makes the model more accurate'], 1, 'Numbers choose the design.', '6,944 peak requests per second.')
K.quiz('e', 'Batch prediction fits best when', ['Answers are needed within 50 ms', 'Scores can be computed ahead of time, such as nightly churn scores', 'Every request is unique', 'Data changes every second'], 1, 'Ahead of time.', 'Results are read from a table.')
K.quiz('e', 'A shadow deployment', ['Shows the new model to all users', 'Sends copies of requests to the new model and only logs its answers', 'Deletes the old model', 'Trains in the background'], 1, 'Users never see it.', 'Good for latency and crashes.')
K.quiz('e', 'Little&rsquo;s law says throughput is about', ['latency / workers', 'workers / latency', 'workers &times; latency', 'users &times; workers'], 1, 'L = &lambda;W.', '4 / 0.020 = 200 per second.')
K.quiz('m', 'Training-serving skew is', ['A model too big for the server', 'Features computed differently in training and in serving', 'A slow network', 'Too few training rows'], 1, 'Same name, different value.', '0.730 offline, 0.550 online.')
K.quiz('m', 'The best protection against skew is', ['A bigger model', 'One shared feature definition or a feature store, plus a parity test', 'More epochs', 'Higher learning rate'], 1, 'One definition, tested.', 'Same raw rows through both paths.')
K.quiz('m', 'Why do large recommenders retrieve candidates before ranking?', ['Ranking every item is too slow for the latency budget', 'Retrieval is more accurate', 'Ranking needs no features', 'To save disk'], 0, 'Cost per item.', '1,000 ms against 0.5 ms.')
K.quiz('m', 'During a canary, the guardrail error rate is broken at 1 percent of traffic. The right action is', ['Wait for 100 percent', 'Roll back to the old version at once', 'Retrain during the canary', 'Turn off monitoring'], 1, 'Limit the harm.', 'Only about 1,000 requests were affected.')
K.quiz('m', 'On Windows, why test 127.0.0.1 instead of localhost?', ['localhost is forbidden', 'localhost may try IPv6 first and add a delay to each request', 'It is faster to type', 'Docker needs it'], 1, 'Name resolution.', 'The delay spoils the timings.')
K.quiz('h', 'An A/B test checks the p value daily and stops at the first p &lt; 0.05. The false alarm rate', ['Stays at 5 percent', 'Rises well above 5 percent', 'Falls to 0', 'Is unknown'], 1, 'Many looks.', '22 percent in 2,000 A/A tests.')
K.quiz('h', 'Halving the minimum detectable effect changes the sample size by', ['Half', 'Double', 'About four times', 'No change'], 2, 'n grows with 1/&delta;&sup2;.', 'Small effects are expensive to detect.')
K.quiz('h', 'Load testing shows requests per second flat from 8 to 16 users while latency doubles. The service', ['Has a memory leak', 'Is saturated: all workers are busy and requests queue', 'Is idle', 'Needs a bigger model'], 1, 'Past saturation.', 'Add replicas or workers.')
K.quiz('x', 'In the style of a FAANG ML design interview: fraud labels arrive 6 weeks late. Which first rollout plan is best?', ['Full launch and wait for labels', 'Shadow mode with score and block rate monitoring, then a canary with guardrails', 'An A/B test on fraud labels only', 'No rollout plan'], 1, 'Use fast safe signals first.', 'Labels confirm later.')
K.quiz('x', 'In the style of a Stanford CS329S exam: which change makes an online A/B test valid when you must look at results every day?', ['Use a smaller &alpha; on the last day only', 'Use a sequential test designed for repeated looks', 'Stop when p &lt; 0.05', 'Use the training loss'], 1, 'Alpha spending or always valid p values.', 'Plain z tests assume one look.')

K.calc('e', '10 million users each make 20 requests a day. Average requests per second?', '2315', 'Daily requests over seconds in a day.', ['10,000,000 &times; 20 = 200,000,000 requests a day.', 'A day has 86,400 seconds.', eq('200,000,000 / 86,400 = 2,315 per second')], check=2315, tol=0.5)
K.calc('e', 'A replica has 4 workers and each prediction takes 40 ms. Requests per second for one replica?', '100', 'Little&rsquo;s law.', ['Throughput = workers / latency.', '40 ms = 0.040 s.', eq('4 / 0.040 = 100 per second')], check=100)
K.calc('e', 'A canary gets 1 percent of 100,000 requests an hour. Requests to the new model in one hour?', '1000', 'Share times total.', ['1 percent = 0.01.', 'Total: 100,000.', eq('0.01 &times; 100,000 = 1,000')], check=1000)
K.calc('m', 'Peak load is 6,944 requests a second, each replica serves 100, and replicas run at 60 percent load. Replicas needed?', '116', 'Divide, then round up.', ['Usable per replica: 100 &times; 0.6 = 60.', '6,944 / 60 = 115.7.', eq('round up: 116 replicas')], check=116)
K.calc('m', '200 million requests a day are logged at 2 KB each. Gigabytes per day?', '400', 'Requests times size.', ['2 KB = 2,000 bytes.', '200,000,000 &times; 2,000 = 4 &times; 10<sup>11</sup> bytes.', eq('4 &times; 10<sup>11</sup> / 10<sup>9</sup> = 400 GB')], check=400)
K.calc('m', 'A ranker needs 1 microsecond per item. Milliseconds to rank 500 retrieved candidates?', '0.5', 'Items times cost.', ['500 &times; 1 &mu;s = 500 &mu;s.', '1,000 &mu;s = 1 ms.', eq('500 &mu;s = 0.5 ms')], check=0.5)
K.calc('m', 'Each group has 31,235 users, A converts 5.0 percent and B 5.5 percent, pooled rate 0.0525. z statistic?', '2.8016', 'Difference over the pooled standard error.', ['Variance term: 0.0525 &times; 0.9475 &times; (2 / 31,235) = 3.185 &times; 10<sup>&minus;6</sup>.', 'Standard error: &radic;(3.185 &times; 10<sup>&minus;6</sup>) = 0.0017847.', eq('z = 0.005 / 0.0017847 = 2.8016')], check=2.8016, tol=0.0005)
K.calc('h', 'Sample size per group with z values 1.96 and 0.84, p&#772; = 0.0525 and &delta; = 0.005?', '31199.28', 'n = (z<sub>a</sub> + z<sub>b</sub>)&sup2; &middot; 2p&#772;(1 &minus; p&#772;) / &delta;&sup2;.', ['(1.96 + 0.84)&sup2; = 2.8&sup2; = 7.84.', '2 &times; 0.0525 &times; 0.9475 = 0.0994875, and &delta;&sup2; = 0.000025.', eq('7.84 &times; 0.0994875 / 0.000025 = 31,199.28, so 31,200 users (the program used exact z values and got 31,235)')], check=31199.28, tol=0.01)
K.calc('h', '16 users keep requests going and the service completes 196 per second. Average time per request in ms (Little&rsquo;s law)?', '81.6', 'W = L / &lambda;.', ['L = 16 requests in the system.', '&lambda; = 196 per second.', eq('W = 16 / 196 = 0.0816 s = 81.6 ms')], check=81.6, tol=0.05)
K.calc('x', 'In the style of an experimentation exam: if 5 looks at an A/A test were independent, each at &alpha; = 0.05, what is the chance of at least one false alarm?', '0.2262', 'One minus the chance of none.', ['No false alarm on one look: 0.95.', 'None on 5 looks: 0.95<sup>5</sup> = 0.7738.', eq('1 &minus; 0.7738 = 0.2262')], check=0.2262, tol=0.0005)

K.assign('replicas_needed', 'e', 'Replicas from traffic',
         '<p>Write <code>replicas_needed(daily_requests, peak_factor, per_replica, load)</code>. Compute the peak requests per second (daily requests / 86,400 &times; peak factor) and return the number of replicas needed so that each runs at no more than <code>load</code> of its capacity <code>per_replica</code>. Round up.</p>',
         """
def replicas_needed(daily_requests, peak_factor, per_replica, load):
    # your code here
    pass
""", [('replicas_needed(200_000_000, 3, 100, 0.6)', 116), ('replicas_needed(86_400, 1, 1, 1.0)', 1), ('replicas_needed(864_000, 2, 5, 0.5)', 8), ('replicas_needed(0, 3, 100, 0.6)', 0)],
         """
import math


def replicas_needed(daily_requests, peak_factor, per_replica, load):
    peak = daily_requests / 86_400 * peak_factor
    return math.ceil(peak / (per_replica * load) - 1e-9)
""", 'Peak load over usable capacity per replica, then math.ceil.', '<p>The tiny 1e&minus;9 guards against floating point results such as 1.0000000002 turning into 2 replicas. Real systems also add one spare replica per zone.</p>')
K.assign('ab_sample_size', 'm', 'A/B test sample size',
         '<p>Write <code>ab_sample_size(p, delta)</code> for a base rate <code>p</code> and a lift <code>delta</code>. Use p&#772; = p + delta / 2, z values 1.96 and 0.8416, and return the users needed per group, n = (1.96 + 0.8416)&sup2; &middot; 2p&#772;(1 &minus; p&#772;) / delta&sup2;, rounded up.</p>',
         """
def ab_sample_size(p, delta):
    # your code here
    pass
""", [('ab_sample_size(0.05, 0.005)', 31235), ('ab_sample_size(0.10, 0.02)', 3843), ('ab_sample_size(0.5, 0.1)', 389)],
         """
import math


def ab_sample_size(p, delta):
    p_bar = p + delta / 2
    return math.ceil((1.96 + 0.8416) ** 2 * 2 * p_bar * (1 - p_bar) / delta ** 2)
""", 'Compute p&#772;, then the formula, then math.ceil.', '<p>Notice how the answer explodes for small lifts: detecting 0.5 points on a 5 percent rate needs over 31,000 users per group.</p>')
K.assign('canary_check', 'm', 'A canary guardrail check',
         '<p>Write <code>canary_check(stages, guard, min_requests)</code>. <code>stages</code> is a list of (requests, errors) pairs, one per rollout step. Return the index of the first stage whose error rate is above <code>guard</code> and that has at least <code>min_requests</code> requests, or &minus;1 if every stage passes.</p>',
         """
def canary_check(stages, guard, min_requests):
    # your code here
    pass
""", [('canary_check([(1000, 24), (5000, 120)], 0.012, 500)', 0), ('canary_check([(1000, 6), (5000, 31), (25000, 150)], 0.012, 500)', -1), ('canary_check([(100, 5), (5000, 80)], 0.012, 500)', 1), ('canary_check([], 0.012, 500)', -1)],
         """
def canary_check(stages, guard, min_requests):
    for i, (requests, errors) in enumerate(stages):
        if requests >= min_requests and errors / requests > guard:
            return i
    return -1
""", 'Loop with enumerate and skip stages that are too small to judge.', '<p>The minimum request count stops a single unlucky error in a tiny stage from triggering a rollback. Production systems use a statistical test instead of a fixed count.</p>')

K.must('Design framework', 'Goal and metric, requirements as numbers, data and features, baseline model, serving, offline then online evaluation, monitoring and retraining.')
K.must('Sizing', 'QPS = daily requests / 86,400, times a peak factor. Little&rsquo;s law: throughput = workers / latency. Replicas = ceil(peak / (capacity &times; load)).')
K.must('Serving modes', 'Batch (scheduled, stale), online (ms, tail latency), streaming (fresh features). Retrieve then rank for big catalogues.')
K.must('Skew', 'Same feature, different code in training and serving. One definition or feature store, logged features, parity test.')
K.must('Safe release', 'Shadow, canary 1 to 100 percent with guardrails, automatic rollback, keep the old version ready.')
K.must('A/B tests', 'n = (z<sub>a</sub> + z<sub>b</sub>)&sup2; 2p&#772;(1 &minus; p&#772;) / &delta;&sup2;. Fix n first, test once. Peeking: 4.4 to 22 percent false alarms.')

T = K.topic(
    slug='mlops-system-design', topic='mlops-system-design', step=(4, 'Design and certify', 'mlops-s4', 'Design a complete ML system from requirements to rollout, and revise every MLOps chapter for interviews and certification exams.', 'Expert'),
    title='Designing an ML system end to end', short='ML system design', badge='4.1', minutes=60,
    lead='Turn requirements into traffic, latency and storage numbers, choose batch, online or streaming serving, prevent training-serving skew, release with shadow and canary steps, run an honest A/B test, and load test a model service on your own computer.',
    desc='ML system design, requirements, capacity planning, QPS, Little\'s law, replicas, batch prediction, online prediction, streaming, retrieval and ranking, feature store, training-serving skew, parity test, shadow deployment, canary release, guardrail metrics, rollback, blue-green, A/B testing, sample size, minimum detectable effect, peeking, sequential testing, load testing, fraud detection case study.',
    summary='Sizing with QPS and Little\'s law, serving modes, skew, shadow and canary releases, A/B test sample size and peeking, and a local load test.',
    keywords=['ML system design', 'capacity planning', "Little's law", 'feature store', 'training-serving skew', 'canary release', 'A/B testing', 'load testing'],
    recap='<p>Start from the goal and the numbers, design data, serving and rollout around them, and prove each step with measurements before real users depend on it.</p>',
    added='2026-11-14', leet=leet_items())
