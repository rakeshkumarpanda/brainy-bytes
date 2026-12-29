# Advanced 1.1: machine learning for security. Checked against Denning, "An Intrusion-Detection Model" (IEEE TSE
# 1987), Graham, "A Plan for Spam" (2002), Axelsson, "The Base-Rate Fallacy and the Difficulty of Intrusion
# Detection" (ACM CCS 1999, TISSEC 2000), McHugh's critique of the DARPA and KDD Cup 99 data (2000), Tavallaee et al.
# on NSL-KDD (2009), Sommer and Paxson, "Outside the Closed World" (IEEE S&P 2010), Liu, Ting and Zhou, "Isolation
# Forest" (ICDM 2008), Iglewicz and Hoaglin on the modified z score (1993), Anderson and Roth, the EMBER dataset (2018),
# the Google blog on TensorFlow in Gmail (February 2019), APWG phishing activity trends reports (2017 to 2021), and
# Lundberg and Lee on SHAP (NeurIPS 2017).
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk

chapter('cy-mlsec')
K = Kit()

K.code('spam_bayes', r'''
# Naive Bayes phishing filter, the idea behind Paul Graham's "A Plan for Spam" (2002)
import math

train = [
    ("verify your account password now", "phish"),
    ("urgent your account is suspended click here", "phish"),
    ("click here to claim your prize now", "phish"),
    ("update payment details urgent", "phish"),
    ("meeting moved to friday afternoon", "ham"),
    ("lunch tomorrow with the team", "ham"),
    ("here are the notes from the meeting", "ham"),
    ("your payment receipt for the course", "ham"),
]

counts = {"phish": {}, "ham": {}}
docs = {"phish": 0, "ham": 0}
for text, label in train:
    docs[label] += 1
    for w in text.split():
        counts[label][w] = counts[label].get(w, 0) + 1
vocab = set(counts["phish"]) | set(counts["ham"])
total = {c: sum(counts[c].values()) for c in counts}

def word_prob(w, c):
    # Laplace smoothing: add 1 so an unseen word never gives probability 0
    return (counts[c].get(w, 0) + 1) / (total[c] + len(vocab))

def log_odds(text):
    score = math.log(docs["phish"] / docs["ham"])
    for w in text.split():
        if w in vocab:
            score += math.log(word_prob(w, "phish") / word_prob(w, "ham"))
    return score

for msg in ["urgent verify your password", "notes from friday meeting", "your course payment receipt"]:
    s = log_odds(msg)
    p = 1 / (1 + math.exp(-s))
    print(f"{msg:30} log odds {s:6.2f}  P(phish) = {p:.3f}  {'PHISH' if p > 0.5 else 'ok'}")
print("\nvocabulary size:", len(vocab), " words in phish:", total["phish"], " words in ham:", total["ham"])
''')

K.code('url_features', r'''
# Phishing URL detector: hand made features plus logistic regression trained by gradient descent
import math

def entropy(s):
    """Shannon entropy in bits per character: random looking strings score high."""
    n = len(s)
    return -sum(s.count(ch) / n * math.log2(s.count(ch) / n) for ch in set(s))

def features(url):
    host = url.split("//")[-1].split("/")[0]
    return [
        len(url) / 50,                                # long URLs hide the real domain
        host.count(".") / 3,                          # many subdomains: paypal.com.secure-login.xyz
        1.0 if "@" in url or "-" in host else 0.0,    # tricks that confuse readers
        0.0 if url.startswith("https") else 1.0,      # no TLS
        sum(ch.isdigit() for ch in host) / 5,         # digits in the host name
        entropy(host) / 4,                            # random looking host
    ]

data = [
    ("https://www.google.com", 0), ("https://github.com/login", 0), ("https://mail.yahoo.com", 0),
    ("https://www.irctc.co.in", 0), ("https://en.wikipedia.org/wiki/Cat", 0), ("https://www.sbi.co.in", 0),
    ("http://paypal.com.secure-login.xq7z.top/verify", 1), ("http://192.168.10.5/bank/login", 1),
    ("http://sbi-kyc-update.in-pay.net/form", 1), ("http://amaz0n-prize.win@evil.io/claim", 1),
    ("http://login.micr0soft.verify-acc.ru", 1), ("http://x9k2q7.top/apple-id", 1),
]

w, b, lr = [0.0] * 6, 0.0, 0.5
for epoch in range(300):
    for url, y in data:
        x = features(url)
        z = sum(wi * xi for wi, xi in zip(w, x)) + b
        p = 1 / (1 + math.exp(-z))
        for i in range(6):
            w[i] -= lr * (p - y) * x[i]                # gradient of the log loss
        b -= lr * (p - y)

names = ["length", "dots", "@ or -", "no https", "digits", "entropy"]
print("learned weights:", ", ".join(f"{n} {wi:+.2f}" for n, wi in zip(names, w)))
for url in ["https://www.amazon.in/orders", "https://paypa1.com-secure-verify.xyz/login",
            "http://hdfc-netbanking.secure-update.co/login", "http://45.33.12.9/paytm"]:
    z = sum(wi * xi for wi, xi in zip(w, features(url))) + b
    print(f"{url:48} P(phish) = {1 / (1 + math.exp(-z)):.3f}")
print("\nThe https phishing URL slips through: every phish in training used http, so the model leaned on 'no https'.")
''', long=True)

K.code('anomaly_z', r'''
# Anomaly detection for user behaviour: megabytes uploaded per day by one employee
import statistics as st

uploads = [120, 135, 110, 128, 140, 118, 125, 132, 900, 122, 130, 2400, 127, 119]

mean, sd = st.mean(uploads), st.pstdev(uploads)
med = st.median(uploads)
mad = st.median([abs(x - med) for x in uploads])     # median absolute deviation

print(f"mean {mean:.1f}  sd {sd:.1f}   median {med}  MAD {mad}")
print("day  MB     z     robust z")
for day, x in enumerate(uploads, 1):
    z = (x - mean) / sd
    rz = 0.6745 * (x - med) / mad                     # Iglewicz and Hoaglin modified z score
    flag = "ALERT" if abs(rz) > 3.5 else ""
    print(f"{day:3} {x:5} {z:6.2f} {rz:9.2f}  {flag}")
print("\nThe plain z score passes 3 only on day 12: the two big days inflate the mean and sd and hide day 9.")
print("The median and MAD barely move, so the robust z score catches both.")
''')

K.code('detector_metrics', r'''
# Judging a detector: confusion matrix, precision, recall, F1 and ROC AUC on imbalanced data
scores = [0.95, 0.91, 0.88, 0.80, 0.72, 0.65, 0.61, 0.55, 0.43, 0.40, 0.33, 0.30, 0.22, 0.18, 0.10, 0.05]
labels = [1,    1,    0,    1,    0,    1,    0,    0,    0,    1,    0,    0,    0,    0,    0,    0]
# 1 = real attack, 0 = normal

def confusion(threshold):
    tp = fp = fn = tn = 0
    for s, y in zip(scores, labels):
        alert = s >= threshold
        if alert and y == 1:
            tp += 1
        elif alert and y == 0:
            fp += 1
        elif not alert and y == 1:
            fn += 1
        else:
            tn += 1
    return tp, fp, fn, tn

print("thresh  TP FP FN TN  precision recall   F1    FPR")
for t in (0.9, 0.7, 0.5, 0.3):
    tp, fp, fn, tn = confusion(t)
    prec = tp / (tp + fp)
    rec = tp / (tp + fn)
    f1 = 2 * prec * rec / (prec + rec)
    print(f" {t:.1f}    {tp:2} {fp:2} {fn:2} {tn:2}    {prec:.3f}   {rec:.3f}  {f1:.3f}  {fp / (fp + tn):.3f}")

# AUC = chance that a random attack scores higher than a random normal event
pos = [s for s, y in zip(scores, labels) if y == 1]
neg = [s for s, y in zip(scores, labels) if y == 0]
wins = sum(1 for p in pos for n in neg if p > n)
print(f"\nROC AUC = {wins} / {len(pos) * len(neg)} = {wins / (len(pos) * len(neg)):.3f}")
print("Accuracy of 'never alert':", f"{len(neg) / len(labels):.3f}", " high, yet it catches nothing.")
''')

K.code('malware_similar', r'''
# Malware family by behaviour: Jaccard similarity of the API calls seen in a sandbox, then nearest neighbour
known = {
    "ransomware A": {"FindFirstFile", "CryptEncrypt", "WriteFile", "DeleteFile", "vssadmin"},
    "ransomware B": {"FindFirstFile", "CryptGenKey", "CryptEncrypt", "WriteFile", "MoveFile"},
    "keylogger":    {"SetWindowsHookEx", "GetAsyncKeyState", "WriteFile", "InternetOpen"},
    "downloader":   {"InternetOpen", "URLDownloadToFile", "CreateProcess", "RegSetValue"},
    "text editor":  {"CreateWindow", "ReadFile", "WriteFile", "GetOpenFileName"},
}

def jaccard(a, b):
    return len(a & b) / len(a | b)

samples = {
    "sample 1": {"FindFirstFile", "CryptEncrypt", "WriteFile", "vssadmin"},
    "sample 2": {"InternetOpen", "URLDownloadToFile", "CreateProcess", "WriteFile"},
    "sample 3": {"CreateWindow", "ReadFile", "WriteFile", "GetSaveFileName"},
}
for name, calls in samples.items():
    ranked = sorted(known.items(), key=lambda kv: -jaccard(calls, kv[1]))
    best, sim = ranked[0][0], jaccard(calls, ranked[0][1])
    print(f"{name}: closest = {best:13} similarity {sim:.2f}   next = {ranked[1][0]} {jaccard(calls, ranked[1][1]):.2f}")
''')

K.code('drift_psi', r'''
# Is the world changing under the model? Population stability index (PSI) between training and today
import math

bins = ["< 1 KB", "1 to 10 KB", "10 to 100 KB", "100 KB to 1 MB", "> 1 MB"]
train = [0.10, 0.30, 0.35, 0.20, 0.05]      # share of email attachments in each size bin when the model was trained
week1 = [0.11, 0.29, 0.34, 0.21, 0.05]
week9 = [0.05, 0.15, 0.30, 0.30, 0.20]      # attackers moved to big ISO and ZIP files

def psi(expected, actual):
    total = 0
    for e, a in zip(expected, actual):
        total += (a - e) * math.log(a / e)
    return total

def verdict(v):
    return "stable" if v < 0.1 else "watch it" if v < 0.25 else "retrain now"

for name, now in [("week 1", week1), ("week 9", week9)]:
    v = psi(train, now)
    print(f"{name}: PSI = {v:.4f}  {verdict(v)}")
print("\nper bin for week 9:")
for b, e, a in zip(bins, train, week9):
    print(f"  {b:15} {e:.2f} -> {a:.2f}  adds {(a - e) * math.log(a / e):.4f}")
''')

K.lesson('idea', 'Why security teams use machine learning', f'''
<h3>How a child learns to recognise a dog</h3>
<p>Nobody explains to a child: &ldquo;A dog has four legs, a tail and weighs between two and ninety kilos.&rdquo; A cat would get through that, and a dog with three legs would not. The child sees a dog, and somebody says &ldquo;dog&rdquo;. It sees another one. After thirty dogs it points at an animal that it has never seen before, and it is right. If you ask it how it knows, it shrugs.</p>
<p>For a long time computers were taught security the first way. Somebody wrote rules: if the word &ldquo;lottery&rdquo; is in it, it is junk. The junk senders wrote &ldquo;l0ttery&rdquo;. A new rule. Then they wrote it as a picture.</p>
<p>Machine learning is the second way. You show the program thousands of examples with the word &ldquo;junk&rdquo; or &ldquo;fine&rdquo; next to them, and it works out for itself what matters.</p>
{wwh('<b>Machine learning for security</b> means training models on examples of normal activity and attacks so they can score new emails, files, logins or network flows as suspicious or safe.',
     'There is too much data for people and fixed rules alone, attackers change small details to dodge signatures, and models can spot patterns across thousands of signals at once.',
     'Collect data, label it or learn what normal looks like, turn raw data into features, train and test honestly, pick a threshold, put the model in front of analysts, take their feedback, and retrain as the world drifts.')}
<p>This is older than you might think. In 1987 Dorothy Denning described a system that learns the habits of every user and reports when something is quite different. In 2002 Paul Graham wrote an essay in which a small calculation caught more than 99 percent of his junk mail. The calculation fits on half a page, and you will do it by hand in a moment.</p>
<h3>Where it is used, and what is difficult about it</h3>
{table(['Security task', 'Typical ML approach', 'Main difficulty'], [
    ['Spam and phishing email', 'Supervised text classifiers (naive Bayes, boosted trees, transformers)', 'Attackers change words, images and links every week'],
    ['Malware detection', 'Supervised models on file features and sandbox behaviour', 'Packing and obfuscation hide features, new families keep appearing'],
    ['Intrusion and network anomaly detection', 'Unsupervised baselines, isolation forest, autoencoders', 'Normal traffic is very varied, so false alarms are common'],
    ['Card and payment fraud', 'Supervised models on transaction features', 'Fraud is rare and labels arrive weeks later after chargebacks'],
    ['User behaviour analytics (UEBA)', 'Per user baselines, peer group comparison', 'Jobs, travel and tools change what is normal'],
    ['Vulnerability triage', 'Models that predict which bugs will be exploited (for example EPSS)', 'Exploits depend on attacker choices that change']])}
<p>Read the right column from top to bottom and you will notice that it says the same thing six times. The attackers change. That is the difference between recognising dogs and recognising thieves. Dogs do not read up on how you recognise them and then put on a different coat.</p>
<h3>Most of the work is not the clever part</h3>
{viz('cymlpipe')}
<p>Eight stations, and only the fourth is the learning. Before that comes collecting, having people label it, and choosing what the program should look at. After that comes checking on mail that it has never seen, and the decision about what happens: block it above 0.95, only warn between 0.6 and 0.95. And then come the reports of the users, and the whole thing begins again from the front, every week.</p>
<p>Then choose the second product, the one for user behaviour. There nobody has written &ldquo;good&rdquo; or &ldquo;bad&rdquo; next to anything, because there are hardly any examples of the bad. There the program learns only what is normal.</p>
<p>Robin Sommer and Vern Paxson warned in 2010 that this is exactly where people deceive themselves. Building a model that is right 99 percent of the time in the laboratory is easy. Building one that somebody still wants to have on their desk after three months is not.</p>
{src('Denning (1987), Graham (2002), Axelsson (1999 and 2000), McHugh (2000), Tavallaee et al. (2009), Sommer and Paxson (2010), Liu, Ting and Zhou (2008), Iglewicz and Hoaglin (1993), Anderson and Roth, EMBER (2018), Google blog on Gmail and TensorFlow (2019), APWG reports, Lundberg and Lee, SHAP (2017).')}
''', kw=['machine learning', 'security analytics', 'Denning 1987', 'IDES', 'Paul Graham', 'A Plan for Spam', 'Gmail TensorFlow', 'UEBA', 'EPSS', 'Sommer and Paxson', 'pipeline'])

K.lesson('bayes', 'Naive Bayes: the classic spam and phishing filter', f'''
<h3>The jury with the pebbles</h3>
<p>Imagine a pair of scales. On the left it says &ldquo;false&rdquo;, on the right &ldquo;genuine&rdquo;. A letter comes in, and you read it word by word. &ldquo;Urgent.&rdquo; You know from experience that this word appears in false letters more often. You put a pebble on the left. &ldquo;Your.&rdquo; A small pebble on the left, everybody writes that. &ldquo;Notes.&rdquo; That only ever appears in genuine ones, a pebble on the right. At the end you look which side is lower.</p>
<p>That is all there is to a naive Bayes filter. How heavy a pebble is you find out by counting: how often was this word in false letters, how often in genuine ones?</p>
{viz('cymailbayes')}
<p>The filter has learned from only eight mails, four of each. Play the first one: &ldquo;urgent verify your password&rdquo;. It starts at 0, because it has seen the same number of both. &ldquo;urgent&rdquo; was twice in false ones and never in genuine ones, plus 1.10. &ldquo;verify&rdquo;, plus 0.69. &ldquo;your&rdquo;, plus 0.69. &ldquo;password&rdquo;, plus 0.69. Together 3.18. That is a chance of 96 percent for false.</p>
<p>Then choose &ldquo;click here for the meeting notes&rdquo;. Here the pebbles go back and forth, and you can watch how every word gets its say.</p>
{fxs(fx('Bayes rule for a class given the words', 'P(phish | words) &prop; P(phish) &times; &Pi; P(w<sub>i</sub> | phish)', 'The product runs over the words of the email, assumed independent given the class.', key=True),
     fx('Log odds score', 'score = log(P(phish) / P(safe)) + &Sigma; log(P(w<sub>i</sub> | phish) / P(w<sub>i</sub> | safe))', 'score above 0 means phishing is more likely, and P(phish) = 1 / (1 + e<sup>&minus;score</sup>).', key=True),
     fx('Laplace smoothing', 'P(w | c) = (count(w, c) + 1) / (N<sub>c</sub> + |V|)', '"urgent" twice in 23 phish words with 31 words in the vocabulary: 3 / 54 &asymp; 0.0556.', key=True))}
<p>The third card explains a small trick. &ldquo;urgent&rdquo; was never in a genuine letter. If you say &ldquo;chance zero&rdquo; for that, then no other word in the world can ever outweigh it, because times zero stays zero. So you pretend that every word had been seen one time more than it really was. This is called smoothing. One &ldquo;urgent&rdquo; is then a strong hint and no longer a verdict. Even a genuine boss writes &ldquo;urgent&rdquo; now and then.</p>
{deep('Why the log and why smoothing', '<p>Fifty words with probabilities near 0.01 multiply to about 10<sup>&minus;100</sup>, close to the limit of floating point numbers, while their logs simply add to about &minus;230. Smoothing is a prior belief that every word is possible in every class. With add one smoothing the estimate is the mean of a Beta (or Dirichlet) posterior with a uniform prior, which links this trick to Bayesian statistics.</p>')}
{run('spam_bayes')}
<p>Three new mails. The false one gets 0.960. The notes from Friday get 0.040. And &ldquo;your course payment receipt&rdquo; gets 0.333, which is fine, but look closely: a third. Words like &ldquo;your&rdquo; and &ldquo;payment&rdquo; occur in both kinds of letter. If you set the limit at 0.3 to be on the safe side, your receipts end up in the junk.</p>
<p>The word &ldquo;naive&rdquo; is meant seriously, by the way. The filter pretends that the words had nothing to do with each other. But &ldquo;verify&rdquo; and &ldquo;password&rdquo; go together like salt and pepper, so it counts the same thing twice. The percentages are therefore usually exaggerated. The order is right all the same, and that is what matters for sorting.</p>
''', kw=['naive Bayes', 'Bayes rule', 'log odds', 'Laplace smoothing', 'add one smoothing', 'SpamAssassin', 'Bayesian poisoning', 'image spam', 'baseline'])

K.lesson('features', 'Features and logistic regression for phishing links', f'''
<h3>What the customs officer looks at</h3>
<p>A customs officer cannot open every suitcase. In two seconds he looks at certain things: is the suitcase brand new and the coat old? Does he keep looking round? Does he say &ldquo;business trip&rdquo; and have flip flops on? None of these proves anything. Together they give a feeling, and after twenty years the feeling is good.</p>
<p>A program needs these things as numbers. They are called features. With a web address for example: how long is it, how many dots are in it, is there an @ or a hyphen, does it begin with https, how many digits are there, how jumbled are the letters.</p>
<p>Then the program needs to know how much each of them counts. It gives each one a weight, adds it all up and turns it into a number between 0 and 1. This is called logistic regression. And it finds the weights by practising. It guesses, looks at the solution, and turns each knob a tiny bit in the direction in which it would have been less wrong. A few thousand times.</p>
{fxs(fx('Logistic regression', 'p = &sigma;(z) = 1 / (1 + e<sup>&minus;z</sup>), z = w &middot; x + b', 'z = 2 gives p &asymp; 0.881, z = 0 gives p = 0.5.', key=True),
     fx('Log loss and its gradient', 'L = &minus;[y log p + (1 &minus; y) log(1 &minus; p)], &part;L/&part;w<sub>i</sub> = (p &minus; y) x<sub>i</sub>', 'p = 0.8 for a phish (y = 1) and feature 0.5: gradient (0.8 &minus; 1) &times; 0.5 = &minus;0.1, so the weight grows.', key=True),
     fx('Shannon entropy of a string', 'H = &minus;&Sigma; p<sub>c</sub> log<sub>2</sub> p<sub>c</sub>', '"aabb": two letters each with p = 0.5, so H = 1 bit per character.'))}
<p>The second card shows one such turn. The link was false, the program said 0.8. So 0.2 too little. The feature had the value 0.5. That makes minus 0.1, and the weight goes up a little.</p>
{run('url_features')}
<p>Now read the weights in the first line. The strongest is <code>no https</code> with 8.51. Then @ or hyphen with 4.71. The length counts for practically nothing. And then the four tests. Amazon gets 0.003, good. The two with <code>http</code> get 0.999, good. But <code>https://paypa1.com-secure-verify.xyz/login</code>, with a one instead of an l, gets only 0.279 and goes through.</p>
<p>What went wrong? In the examples used for practising, every false address began with <code>http</code>. So the program has learned the easiest thing that was right: no s, false. It has not learned what fraud looks like. It has learned what the fraud in this collection looked like.</p>
<p>It is like the child who had only ever seen dogs on a lead. Then a dog without a lead comes, and a cat with one.</p>
{note('Shortcut learning is one of the most common failures of security ML. A model can score 99% on a test set drawn from the same old data and still fail on next month’s attacks. Always test on data collected after the training data.', 'warn')}
<p>This is called shortcut learning, and you find it only if you test with things that came later than the ones it practised on. Whoever takes exam questions from the exercise book finds out how good somebody is at learning by heart.</p>
''', kw=['features', 'feature engineering', 'logistic regression', 'sigmoid', 'gradient descent', 'log loss', 'Shannon entropy', 'phishing URL', 'shortcut learning', 'APWG', 'domain age'])

K.lesson('anomaly', 'Anomaly detection: learning what normal looks like', f'''
<h3>The bread that always weighs the same</h3>
<p>In a village bakery a loaf weighs 500 grams. One is 495, one is 508. One day there is one with 900. You do not need to know what a &ldquo;bad loaf&rdquo; is. You do not need a collection of bad loaves. You only need to know how much loaves normally weigh, and how much they normally differ.</p>
<p>Recognising like this is called anomaly detection. It is the only thing that helps against something that nobody has seen before.</p>
<h3>When the giant hides himself</h3>
<p>The usual measure says: how many times the ordinary spread is this value away from the average? That is the z score. From about 3 on you look more closely.</p>
<p>Now an employee who uploads about 125 megabytes a day. On day 9 it is 900, on day 12 even 2,400.</p>
{run('anomaly_z')}
<p>Look at the column <code>z</code>. Day 12 gets 3.40, just over the limit. Day 9 gets 0.92. Entirely unremarkable, says the measure, although it is seven times the usual amount.</p>
<p>The reason is almost comical. The two big days are in the average themselves. They have pulled it from about 125 up to 343, and the spread to 604. It is as if a giant came into the room and said: &ldquo;I am not that big, look, on average we are all three metres tall.&rdquo; He has bent the ruler with which he is measured.</p>
<p>The last column uses a ruler that does not bend. Instead of the average, the median, the one in the middle when everybody lines up by size. If the biggest is replaced by one ten times as big, the one in the middle stays where he is. For the spread you do the same, that is the MAD. And now day 9 has 69 and day 12 has 204. Both stick out like towers.</p>
{fxs(fx('z score', 'z = (x &minus; &mu;) / &sigma;', 'x = 2400, &mu; = 343.3, &sigma; = 604.1: z &asymp; 3.40.', key=True),
     fx('Modified (robust) z score', 'M = 0.6745 (x &minus; median) / MAD, flag when |M| &gt; 3.5', 'x = 900, median 127.5, MAD 7.5: M &asymp; 69.5, a clear outlier.', key=True),
     fx('Isolation forest score', 's(x, n) = 2<sup>&minus;E[h(x)] / c(n)</sup>, c(n) = 2H(n &minus; 1) &minus; 2(n &minus; 1)/n', 'H(i) &asymp; ln i + 0.5772. n = 256: c &asymp; 10.24. E[h] = 2 gives s &asymp; 0.87, an anomaly.'))}
{deep('Why 0.6745', '<p>For normally distributed data the MAD is about 0.6745 times the standard deviation, because 0.6745 is the 75th percentile of the standard normal distribution. Multiplying by 0.6745 puts the robust score on the same scale as an ordinary z score, so 3.5 means roughly the same thing.</p>')}
<h3>Asking until he stands alone</h3>
<p>With one number this is easy. But a login has a time, a place, a device, an amount of data. What is &ldquo;far away&rdquo; there?</p>
<p>A game helps. Think of somebody in this room. I ask questions: is he taller than 1.80? Is he wearing something red? How many questions do I need until only he is left? For the man in the diver&rsquo;s suit, one. For somebody with brown hair and jeans, perhaps eight.</p>
{viz('cyiforest')}
<p>This is how an isolation forest works. Leave it at the odd login and play. One single cut, and the point is alone. On average over 100 such games it takes 2.08, which gives a score of 0.789. Close to 1 means odd. Then choose the normal one in the middle of the crowd. Cut after cut, and it is still in company. And turn the wheel for the random tree. Sometimes it takes a cut more, sometimes one less, that is why you do not play once but a hundred times.</p>
<p>Do not forget what has been measured here: strangeness. Not wickedness. The bakery trainee who bakes a loaf in the shape of a crocodile is strange as well.</p>
''', kw=['anomaly detection', 'z score', 'robust statistics', 'median', 'MAD', 'modified z score', 'Iglewicz and Hoaglin', 'isolation forest', 'path length', 'UEBA', 'baseline'])

K.lesson('metrics', 'Measuring a detector honestly', f'''
<h3>The weather forecaster in the desert</h3>
<p>In a desert it rains on one day a year. A forecaster says &ldquo;it will not rain&rdquo; every day. He is right on 364 out of 365 days, 99.7 percent. No other forecaster is as good. And he is completely useless, because the one day was the only one that mattered.</p>
<p>It is exactly like this with attacks. Whoever measures only how often a detector is right finds the one that never says anything the best.</p>
<h3>Four boxes</h3>
<p>You need two questions, not one. Precision: when it raises the alarm, how often is it right? Recall: of the real attacks, how many did it find? The first question is asked by the analyst who has to get up each time. The second is asked by the boss.</p>
{run('detector_metrics')}
<p>16 events, 5 of them real attacks. In every row the limit is lower. At 0.9 the detector raises the alarm twice, both real, precision 1. But it has overlooked three. At 0.3 it finds all five, and raises 7 false alarms as well. Go through the rows from top to bottom: the one goes up, the other goes down. You cannot have both. You can only decide.</p>
<p>And the last line is the forecaster from the desert. &ldquo;Never raise the alarm&rdquo; would be right in 69 percent of these cases.</p>
{viz('cyroc')}
<p>The picture shows why there is no perfect limit. Green is the hill of the normal ones, red the hill of the attacks, and they overlap. The limit is a line. Push it to the left, and you catch more red, and also more green. If you go through all the positions of the line and mark the two rates each time, you get a curve, the ROC curve. The area below it, the AUC, says in one number how well the two hills are separated. Here it is 0.930. 0.5 would be guessing.</p>
<p>Then choose the model that separates well. The hills move apart. That is what a better model does. Pushing the line does not make a model better.</p>
{fxs(fx('Precision and recall', 'precision = TP / (TP + FP), recall = TP / (TP + FN)', 'TP 3, FP 2, FN 2: precision 0.6, recall 0.6.', key=True),
     fx('F1 score', 'F1 = 2 &times; precision &times; recall / (precision + recall)', 'precision 0.5, recall 0.8: F1 = 0.8 / 1.3 &asymp; 0.615.', key=True),
     fx('False positive rate', 'FPR = FP / (FP + TN)', 'FP 4, TN 7: 4 / 11 &asymp; 0.364.', key=True),
     fx('AUC as a ranking chance', 'AUC = P(score of a random attack &gt; score of a random normal event)', '47 winning pairs out of 5 &times; 11 = 55: AUC &asymp; 0.855.'),
     fx('Precision from the base rate (Bayes)', 'precision = r &middot; TPR / (r &middot; TPR + (1 &minus; r) &middot; FPR)', 'r = 0.0001, TPR = 0.99, FPR = 0.01: precision &asymp; 0.0098, under 1%.', key=True))}
<h3>The number that nobody likes to hear</h3>
{viz('cybaserate')}
<p>You know this one from the chapter on the SIEM. One million events, 100 attacks, a detector with 99 percent and a false alarm rate of 1 percent. Out of 10,098 alarms 99 are real.</p>
<p>This is the reason why you should ask one question about every advertisement with &ldquo;99 percent&rdquo;. 99 percent of what, and at how many events per day?</p>
{table(['Measure', 'Question it answers', 'Who cares most'], [
    ['Precision', 'Of the alerts, how many are real?', 'SOC analysts, because false alarms waste their time'],
    ['Recall (TPR)', 'Of the attacks, how many did we catch?', 'The CISO, because missed attacks cause breaches'],
    ['FPR', 'Of normal events, how many did we flag?', 'Users whose email or files get blocked'],
    ['ROC AUC', 'How well does the score rank attacks above normal events overall?', 'Model builders comparing models'],
    ['PR AUC', 'Precision and recall together across thresholds', 'Anyone with very rare attacks, where ROC AUC can look too good']])}
<p>The last row is a tip for practice. With very rare attacks the ROC curve looks nice, because a huge number of normal events is in the denominator and forgives every mistake. The curve of precision and recall does not forgive. If a provider shows you only the first, ask for the second.</p>
''', kw=['confusion matrix', 'precision', 'recall', 'true positive rate', 'false positive rate', 'F1', 'ROC curve', 'AUC', 'PR curve', 'base rate fallacy', 'Axelsson', 'KDD Cup 99', 'NSL-KDD', 'time split'])

K.lesson('malware', 'Classifying malware by what it does', f'''
<h3>The false moustache and the walk</h3>
<p>A detective has photos of known pickpockets. If one glues on a moustache, the photo no longer fits. But a former colleague says: &ldquo;I do not look at the face. I look at the hands and at how he walks close behind people. He cannot glue that on.&rdquo;</p>
<p>Virus scanners began with photos. A fingerprint of the file, a list, done. Whoever changes one byte has a moustache.</p>
<p>Today you look at the hands as well. There are two ways:</p>
{versus('Static and dynamic malware features', ['', 'Static analysis', 'Dynamic analysis'], [
    ['How', 'Read the file without running it', 'Run it in a sandbox and record behaviour'],
    ['Features', 'Imports, section sizes and entropy, strings, headers', 'API calls, files, registry, network, processes'],
    ['Speed', 'Milliseconds, fine for every file', 'Minutes per file, so used for unknown files only'],
    ['Weakness', 'Packing and obfuscation hide the real code', 'Sandbox checks and long sleeps hide the behaviour'],
    ['Safe practice', 'Safe to run on any machine', 'Only inside an isolated sandbox with no access to real networks']],
    'Use both. Static models filter most files instantly, and dynamic analysis looks deeper at the few unknown ones.')}
<p>You read the file without starting it. That is quick and not dangerous. Or you let it run in a locked room and watch. That takes minutes, but it cannot pretend to be something else for long. Some do try. They wait for ten minutes first or check whether somebody ever moves the mouse in there.</p>
<h3>How alike are two behaviours?</h3>
<p>You write down what a program asks of the operating system, and make a set out of it. Then you compare: how much do they have in common, divided by everything that occurs in either of them. This is called Jaccard similarity.</p>
{fxs(fx('Jaccard similarity', 'J(A, B) = |A &cap; B| / |A &cup; B|', '4 calls shared, 5 calls in total: J = 0.8.', key=True),
     fx('Entropy of a file section', 'H = &minus;&Sigma; p<sub>b</sub> log<sub>2</sub> p<sub>b</sub>, at most 8 bits per byte', 'Plain code is often near 5 to 6 bits per byte. Above about 7.2 suggests packing or encryption.'))}
{run('malware_similar')}
<p>Sample 1 shares 0.80 with the family &ldquo;ransomware A&rdquo;, the next one only 0.50. That is clear. Sample 2 looks most like a downloader, with 0.60. And sample 3 most resembles a text editor. That is just as important a result. It opens files, it writes files, it shows a window. Not everything that you do not know is a pickpocket. Some people simply walk behind others because they want to go the same way.</p>
<p>The second card has another hint. Ordinary program code has about 5 to 6 bits per byte. If a section has above 7.2, it is packed or encrypted. That is like a suitcase wrapped in foil from top to bottom. It is allowed. But you look twice.</p>
''', kw=['malware classification', 'signatures', 'static features', 'dynamic features', 'sandbox', 'API calls', 'Jaccard similarity', 'nearest neighbour', 'section entropy', 'packing', 'EMBER', 'evasion'])

K.lesson('drift', 'Drift, adaptive attackers and explaining the model', f'''
<h3>The map of last summer</h3>
<p>Somebody has drawn a very good map of the sandbanks off the coast. Last summer it was right to the metre. This summer a boat runs aground with it. The map has not become worse. The sand has moved.</p>
<p>A model is a map of the sand at the time of learning. In 2022 Microsoft began to block macros in Office files from the internet. Within weeks the attackers sent large ISO and ZIP files instead of small Word files. All the filters that had learned &ldquo;small Word file is suspicious&rdquo; had a perfect map of last summer.</p>
<p>This is called drift, and it comes in more than one kind:</p>
{table(['Kind of change', 'Example', 'What to do'], [
    ['Data drift', 'Attachments move to ISO and ZIP after macros are blocked', 'Watch PSI per feature, retrain on recent data'],
    ['Concept drift', 'A once rare login country becomes normal after a new office opens', 'Refresh labels and baselines, review rules'],
    ['Adversarial adaptation', 'Phishers test emails against filters before sending', 'Retrain often, use features costly to fake, layer defences'],
    ['Label delay', 'Card fraud confirmed only after a chargeback weeks later', 'Train on matured labels, watch early proxy signals']])}
<p>The third row is special. Sand does not move because it has seen your map. Attackers buy the same filters that you have, and try out their mails on them before they send them.</p>
<h3>How you notice it in time</h3>
<p>You do not have to wait until something gets through. You compare what is coming in today with what came in when it was learning.</p>
{run('drift_psi')}
<p>Five size classes for attachments. In week 1 the sum of the differences is 0.0021, as calm as anything. In week 9 it is 0.3948, <code>retrain now</code>. The last part shows where it comes from: more than half of it, 0.2079, from the class above 1 megabyte. It has grown from 5 to 20 percent. These are the ISO files.</p>
{fxs(fx('Population stability index', 'PSI = &Sigma; (a<sub>i</sub> &minus; e<sub>i</sub>) ln(a<sub>i</sub> / e<sub>i</sub>)', 'One bin from 0.05 to 0.20: (0.15) ln 4 &asymp; 0.208. Below 0.1 stable, above 0.25 retrain.', key=True))}
<p>The measure is called PSI. Below 0.1 you leave it, between 0.1 and 0.25 you keep an eye on it, above that you act. Notice that nobody needed to know which mails were bad. A changed intake is enough.</p>
<h3>Why did it say that?</h3>
<p>One more thing belongs to it. If the filter says &ldquo;0.97&rdquo; and nothing else, the analyst can only believe it or not. If it says &ldquo;0.97, because the domain is two days old, because the sender&rsquo;s name does not go with the address and because of the attachment&rdquo;, then she can check it in half a minute. There are methods for this, one well known one is called SHAP. They share out the result among the features, like a bill among the people at the table.</p>
<p>This does not only help the analyst. If &ldquo;domain ends in .xyz&rdquo; is always at the top of the list, you have found the next shortcut.</p>
''', kw=['data drift', 'concept drift', 'population stability index', 'PSI', 'adversarial adaptation', 'macros blocked 2022', 'explainability', 'SHAP', 'human in the loop', 'retraining'])

K.lesson('versus', 'Rules, supervised and unsupervised detection compared', f'''
<h3>Three doorkeepers</h3>
<p>The first doorkeeper has a list with names. Whoever is on it does not come in. Whoever is not on it does. He never makes a mistake and never notices anything new.</p>
<p>The second has seen a thousand troublemakers and has a feeling for it. He is right about most of them, also about those who are here for the first time. But if fashion changes, he needs a while.</p>
<p>The third knows only the regulars. He looks at everybody who is not like them. He noticed the inspector, the lost tourist, and yes, also the thief.</p>
{versus('Three ways to detect attacks', ['', 'Rules and signatures', 'Supervised ML', 'Unsupervised anomaly detection'], [
    ['Learns from', 'Expert knowledge', 'Labelled attacks and normal data', 'Normal data only'],
    ['Catches', 'Known attacks exactly', 'Known attacks and close variants', 'Anything unusual, including new attacks'],
    ['False alarms', 'Low when well written', 'Medium, set by the threshold', 'High, since unusual is not always bad'],
    ['Explains itself', 'Yes, the rule is the reason', 'Needs tools such as SHAP', 'Partly, by showing what was unusual'],
    ['Breaks when', 'Attackers change a detail', 'Data drifts or labels are poor', 'Normal behaviour changes']],
    'Start with rules for known bad, add supervised models where you have good labels, and use anomaly scores as leads for analysts to investigate.')}
<p>Look at the row &ldquo;Breaks when&rdquo;. All three have a different weak point, and that is the reason to have all three. The list does the clear cases, quickly and without argument. The one with the experience does the mass of the similar ones. And the tips of the third one do not go to the police. They go to somebody who first takes a look.</p>
<p>If you are starting from nothing, begin with the list. It sounds dull after all these curves. But a good rule that everyone understands, and that finds 80 percent, beats a model that nobody looks after any more after three months.</p>
''', kw=['rules versus ML', 'signatures', 'supervised', 'unsupervised', 'layered detection'])

K.lesson('levels', 'From beginner to expert', f'''
<p>With a musical instrument you can produce a sound on the first day. After a year you play pieces. What takes ten years is hearing that something is out of tune, even though every note is right. It is the same here: calling up a model takes three lines. Noticing that a good number is false is the profession.</p>
{ladder(
    '<p>Your email app learns which messages are spam from millions of examples, and antivirus learns what bad programs look like.</p>',
    '<p>Naive Bayes with log odds and smoothing, logistic regression and gradient descent, robust z scores and isolation forest, precision, recall, F1, ROC AUC and the base rate, Jaccard similarity, PSI.</p>',
    '<p>Build detection models with time split evaluation, tune thresholds to analyst capacity, monitor drift, explain alerts with SHAP, and run feedback loops with the SOC.</p>',
    '<p>Research robustness to adaptive attackers, learning with few and noisy labels, graph and sequence models for intrusion detection, and language models as SOC assistants with their new risks.</p>')}
{grow('Explain how a spam filter learns from examples.',
      'Build and fairly measure small detectors for phishing, anomalies and malware.',
      'Run ML detection in production with feedback, drift checks and explanations.')}
''', kw=['beginner', 'expert', 'SOC assistant', 'research'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the honey cooperative of Zadar</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the hills behind Zadar in Croatia 60 beekeepers sell their honey together. Orders and invoices go through one mailbox that Mirna looks after. In spring somebody pays 4,200 euros to a false account. The mail had looked like the one from the glass supplier. Mirna&rsquo;s son Luka, who is studying, says: &ldquo;I will build you something.&rdquo;</p>
<p>He takes all the mails from the last two years, 9,000 of them. Mirna sits next to him for three evenings and says &ldquo;genuine&rdquo; or &ldquo;false&rdquo;. There are only 41 false ones. Luka lets a program learn, and at midnight it says: 99.6 percent correct. He comes into the kitchen beaming. Mirna asks: &ldquo;And how many of the 41 did it find?&rdquo; He looks. Six. It had simply said &ldquo;genuine&rdquo; almost every time.</p>
<p>He begins again. This time he counts what matters to Mirna: how many of the false ones, and how often does she have to look for nothing. He tests with the last three months, which he had not shown the program. It finds 9 out of 11 and raises 14 false alarms. In three months. &ldquo;I can live with that,&rdquo; says Mirna.</p>
<p>In June it catches a nice one. In July the alarms stop. Luka is pleased, Mirna is not. &ldquo;It is never that quiet,&rdquo; she says. He checks it, and the mails that are coming in now look different. The false ones no longer have an attachment. They have a picture with a code to scan. His program looked for attachments. It had been looking at an empty road for five weeks.</p>
<p>He builds in a small calculation that compares every Monday whether the mail still looks like it did when it was learning. And he adds the reason to every alarm: &ldquo;address is 3 days old&rdquo;, &ldquo;the account number is different from last time&rdquo;.</p>
<p>This last one becomes Mirna&rsquo;s favourite. She says one evening: &ldquo;You know, that one would have been enough.&rdquo; Luka counts it up. Of the 41 false mails from two years, 33 contained an account number that did not match the known one. No learning, no curve. One comparison with a list.</p>
<p>They keep both. The list is the first to look, the program sees the rest. And for an account number that is new, Mirna picks up the telephone.</p>
<h3>A wrong belief: &ldquo;The model is 99 percent accurate, so we can switch it to automatic&rdquo;</h3>
<p>First question: accurate with what, and how rare is the bad thing? You have seen the desert.</p>
<p>Second question: what does a mistake cost? If the program puts a mail into the junk, you fetch it out again. If it locks the account of the hospital&rsquo;s night doctor at two in the morning, that is a different kind of mistake. So you let it act by itself where it can be undone and where it is very sure, and in between a person decides.</p>
<h3>What you should take with you</h3>
<ul><li>Weigh up evidence word by word, and never let one word decide everything.</li><li>A program learns the easiest thing that was right. Test with what came later.</li><li>The average can be bent by those you are looking for. The one in the middle cannot.</li><li>Strange is not the same as bad.</li><li>Always ask two questions: how many of the alarms are real, and how many of the attacks did it find.</li><li>When it becomes quiet, look at the intake.</li><li>A list that everyone understands comes first.</li></ul>
<p>Something for today: open the junk folder of your mailbox and look at the last twenty. How many are really junk? That is the precision. And in the last week, how many got through into the inbox? With that you have a rough idea of the recall. You have just checked a detector.</p>
{recap([
    '<b>Why ML</b>: too much data and adaptive attackers. Denning 1987, Graham 2002. The loop: data, labels, features, train, validate, threshold, feedback, drift.',
    '<b>Naive Bayes</b>: score = log prior ratio + &Sigma; log(P(w | phish) / P(w | safe)), Laplace (count + 1) / (N + |V|), P = &sigma;(score).',
    '<b>Logistic regression</b>: p = &sigma;(w &middot; x + b), gradient (p &minus; y) x. Watch for shortcut learning (HTTPS phishing).',
    '<b>Anomalies</b>: z score is hidden by outliers, robust z = 0.6745 (x &minus; median) / MAD &gt; 3.5. Isolation forest s = 2<sup>&minus;E[h]/c(n)</sup>.',
    '<b>Metrics</b>: precision, recall, F1, FPR, ROC AUC as a ranking chance, the base rate fallacy (Axelsson). Time split testing.',
    '<b>Malware and drift</b>: static and dynamic features, Jaccard nearest neighbour, EMBER. PSI below 0.1 stable, above 0.25 retrain. SHAP for explanations.'],
    'Advanced 1.2: attacks on machine learning models and how to defend them.')}
{files('Three tasks: an F1 score, robust outlier detection with the median and MAD, and the population stability index.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why is accuracy a poor measure for an intrusion detector?', ['It is hard to compute', 'Attacks are rare, so never alerting already scores very high', 'It ignores the threshold', 'It only works for images'], 1, 'Think of 1 attack in 1000 events.', 'Never alerting is 99.9% accurate and catches nothing. Use precision and recall.')
K.quiz('e', 'What does Laplace smoothing do in a naive Bayes filter?', ['Removes stop words', 'Adds one to every word count so unseen words do not give probability zero', 'Makes emails shorter', 'Sorts the vocabulary'], 1, 'Add one.', 'One zero probability would wipe out all other evidence.')
K.quiz('e', 'Anomaly detection learns mainly from', ['Labelled attacks only', 'What normal activity looks like', 'Attacker forums', 'Firewall rules'], 1, 'Unusual compared to what?', 'It flags points far from normal, which may or may not be malicious.')
K.quiz('e', 'Precision answers which question?', ['How many attacks did we catch?', 'Of our alerts, how many were real attacks?', 'How fast is the model?', 'How big is the dataset?'], 1, 'TP over all alerts.', 'Recall is the share of attacks caught.')
K.quiz('m', 'Why does a naive Bayes filter add logarithms instead of multiplying probabilities?', ['Logs are more accurate in theory', 'Multiplying many small probabilities underflows to zero on a computer', 'Bayes rule needs logs', 'To make it slower'], 1, 'Fifty factors of 0.01.', 'The product is about 10<sup>&minus;100</sup>, the log sum about &minus;230.')
K.quiz('m', 'A phishing URL model trained only on HTTP phishing misses HTTPS phishing. This is called', ['Overfitting to noise', 'Shortcut learning', 'Underfitting', 'Data augmentation'], 1, 'It relied on an easy clue.', 'The clue stopped working once free certificates spread.')
K.quiz('m', 'Why use the median and MAD instead of the mean and standard deviation for anomaly detection?', ['They are faster', 'Outliers barely move them, so attacks cannot hide themselves', 'They need labels', 'They work only on text'], 1, 'Robust statistics.', 'Big outliers inflate the standard deviation and hide other outliers.')
K.quiz('m', 'In an isolation forest, an anomaly has', ['A long average path length', 'A short average path length', 'No path', 'The same path as every point'], 1, 'Few cuts isolate it.', 'Score 2<sup>&minus;E[h]/c(n)</sup> is near 1 when E[h] is small.')
K.quiz('m', 'Which malware features need the file to be run in a sandbox?', ['Imported functions', 'Section entropy', 'API calls made while running', 'File size'], 2, 'Dynamic.', 'The others are static features read from the file.')
K.quiz('h', 'A detector has TPR 99% and FPR 1%, and 1 in 10000 events is an attack. About what share of alerts are real?', ['99%', 'About 50%', 'About 1%', '0%'], 2, 'Bayes with the base rate.', '0.0001 &times; 0.99 / (0.0001 &times; 0.99 + 0.9999 &times; 0.01) &asymp; 0.0098.')
K.quiz('h', 'What does an ROC AUC of 0.5 mean?', ['A perfect model', 'No better than random ranking', 'Half the attacks blocked', 'The threshold is 0.5'], 1, 'The diagonal.', 'AUC is the chance a random attack scores above a random normal event.')
K.quiz('h', 'A feature’s PSI between training and this month is 0.39. What should the team do?', ['Nothing, it is stable', 'Investigate and retrain, the data has shifted a lot', 'Delete the feature', 'Lower the threshold to 0'], 1, 'Above 0.25.', 'Rule of thumb: below 0.1 stable, 0.1 to 0.25 watch, above 0.25 act.')
K.quiz('h', 'Why was the KDD Cup 1999 dataset criticised?', ['It was too small', 'Duplicate records and traffic unlike real networks gave misleading results', 'It had no attacks', 'It was encrypted'], 1, 'McHugh 2000, NSL-KDD 2009.', 'Near perfect scores on it often fail on real networks.')
K.quiz('x', 'In the style of a CMU machine learning for security exam: why should a security model be tested with a time based split rather than a random split?', ['Random splits are illegal', 'Real use predicts future data, and random splits leak future patterns into training', 'Time splits make training faster', 'There is no difference'], 1, 'Think of deployment.', 'A random split lets the model see later variants of the same campaign, which inflates scores.')
K.quiz('x', 'In the style of an IIT information security viva: what is the isolation forest score when E[h] equals c(n)?', ['1', '0.5', '0', '2'], 1, '2 to the power &minus;1.', 'Points with average path length are scored 0.5, neither clearly anomalous nor clearly normal.')

K.calc('e', 'TP = 3, FP = 2. Precision?', '0.6', 'TP / (TP + FP).', ['Alerts = 3 + 2 = 5.', '3 / 5.', eq('0.6')], check=0.6)
K.calc('e', 'TP = 4, FN = 1. Recall?', '0.8', 'TP / (TP + FN).', ['Attacks = 4 + 1 = 5.', '4 / 5.', eq('0.8')], check=0.8)
K.calc('e', 'Laplace smoothing: "urgent" appears 2 times in 23 phish words, vocabulary 31. P(urgent | phish)? Round to 4 decimals.', '0.0556', '(count + 1) / (N + |V|).', ['2 + 1 = 3.', '23 + 31 = 54.', eq('3 / 54 &asymp; 0.0556')], check=round(3 / 54, 4))
K.calc('m', 'Precision 0.5 and recall 0.8. F1? Round to 4 decimals.', '0.6154', 'Harmonic mean.', ['2 &times; 0.5 &times; 0.8 = 0.8.', '0.5 + 0.8 = 1.3.', eq('0.8 / 1.3 &asymp; 0.6154')], check=round(0.8 / 1.3, 4))
K.calc('m', 'A log odds score of 3.18. P(phish)? Round to 3 decimals.', '0.96', 'Sigmoid.', ['e<sup>&minus;3.18</sup> &asymp; 0.0416.', '1 / 1.0416.', eq('&asymp; 0.960')], check=round(1 / (1 + math.exp(-3.18)), 3))
K.calc('m', '"urgent" seen 2 times in phish and 0 in safe mail, both classes with 23 words and vocabulary 31. Its log ratio? Round to 4 decimals.', '1.0986', 'Smoothed counts 3 and 1.', ['P(urgent | phish) = 3 / 54, P(urgent | safe) = 1 / 54.', 'Ratio = 3.', eq('ln 3 &asymp; 1.0986')], check=round(math.log(3), 4))
K.calc('m', 'x = 900, median 127.5, MAD 7.5. Modified z score? Round to 2 decimals.', '69.47', '0.6745 (x &minus; median) / MAD.', ['900 &minus; 127.5 = 772.5.', '772.5 / 7.5 = 103.', eq('0.6745 &times; 103 &asymp; 69.47')], check=round(0.6745 * 772.5 / 7.5, 2))
K.calc('m', 'FP = 4, TN = 7. False positive rate? Round to 3 decimals.', '0.364', 'FP / (FP + TN).', ['Normal events = 11.', '4 / 11.', eq('&asymp; 0.364')], check=round(4 / 11, 3))
K.calc('h', 'Base rate 0.0001, TPR 0.99, FPR 0.01. Precision? Round to 4 decimals.', '0.0098', 'Bayes rule.', ['True alerts: 0.0001 &times; 0.99 = 0.000099.', 'False alarms: 0.9999 &times; 0.01 = 0.009999.', eq('0.000099 / 0.010098 &asymp; 0.0098')], check=round(0.0001 * 0.99 / (0.0001 * 0.99 + 0.9999 * 0.01), 4))
K.calc('h', 'API call sets share 4 calls, and together have 5 different calls. Jaccard similarity?', '0.8', 'Intersection over union.', ['|A &cap; B| = 4.', '|A &cup; B| = 5.', eq('4 / 5 = 0.8')], check=0.8)
K.calc('h', 'PSI term for one bin: expected 0.05, actual 0.20. Round to 4 decimals.', '0.2079', '(a &minus; e) ln(a / e).', ['a &minus; e = 0.15.', 'ln(0.20 / 0.05) = ln 4 &asymp; 1.3863.', eq('0.15 &times; 1.3863 &asymp; 0.2079')], check=round(0.15 * math.log(4), 4))
K.calc('h', 'Entropy of the string "aabb" in bits per character?', '1', 'Two letters, each half the time.', ['p(a) = p(b) = 0.5.', '&minus;2 &times; 0.5 log<sub>2</sub> 0.5.', eq('= 1')], check=1)
K.calc('x', 'Isolation forest with n = 256: c(n) = 2(ln 255 + 0.5772) &minus; 2 &times; 255 / 256. Round to 2 decimals.', '10.24', 'Harmonic number approximation.', ['ln 255 &asymp; 5.5413, plus 0.5772 = 6.1185.', '2 &times; 6.1185 = 12.2370, and 2 &times; 255 / 256 = 1.9922.', eq('12.2370 &minus; 1.9922 &asymp; 10.24')], check=round(2 * (math.log(255) + 0.5772156649) - 2 * 255 / 256, 2))
K.calc('x', 'With c(n) = 10.24, a point has average path length 2. Anomaly score? Round to 3 decimals.', '0.873', '2<sup>&minus;E[h]/c</sup>.', ['2 / 10.24 &asymp; 0.1953.', '2<sup>&minus;0.1953</sup>.', eq('&asymp; 0.873')], check=round(2 ** (-2 / 10.24), 3))

K.assign('f1_score', 'e', 'F1 score from counts',
         '<p>Write <code>f1_score(tp, fp, fn)</code> that returns the F1 score rounded to 4 decimals. Return <code>0.0</code> when there are no true positives.</p>',
         '''
def f1_score(tp, fp, fn):
    # your code here
    pass
''', [('f1_score(3, 2, 2)', 0.6), ('f1_score(4, 4, 1)', 0.6154), ('f1_score(0, 5, 5)', 0.0), ('f1_score(10, 0, 0)', 1.0)],
         '''
def f1_score(tp, fp, fn):
    if tp == 0:
        return 0.0
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    return round(2 * precision * recall / (precision + recall), 4)
''', 'Compute precision and recall first, then the harmonic mean.', '<p>F1 treats a missed attack and a false alarm as equally bad. When they cost different amounts, compare models on cost instead, or use an F beta score.</p>')
K.assign('robust_outliers', 'm', 'Robust outliers with the median and MAD',
         '<p>Write <code>robust_outliers(values)</code> that returns the list of indices (from 0) whose modified z score 0.6745 (x &minus; median) / MAD has an absolute value above 3.5. Use <code>statistics.median</code>.</p>',
         '''
import statistics

def robust_outliers(values):
    # your code here
    pass
''', [('robust_outliers([120, 135, 110, 128, 140, 118, 125, 132, 900, 122, 130, 2400, 127, 119])', [8, 11]),
      ('robust_outliers([10, 11, 9, 10, 12, 10])', []),
      ('robust_outliers([5, 6, 5, 7, 6, 50, 5, 6])', [5])],
         '''
import statistics

def robust_outliers(values):
    med = statistics.median(values)
    mad = statistics.median([abs(x - med) for x in values])
    out = []
    for i, x in enumerate(values):
        if abs(0.6745 * (x - med) / mad) > 3.5:
            out.append(i)
    return out
''', 'Find the median, then the median of the distances from it, then score each value.', '<p>If more than half the values are identical the MAD is 0 and the score is undefined. Real code then falls back to the mean absolute deviation.</p>')
K.assign('psi_value', 'h', 'Population stability index',
         '<p>Write <code>psi_value(expected, actual)</code> for two lists of bin shares that returns &Sigma; (a &minus; e) ln(a / e) rounded to 4 decimals.</p>',
         '''
import math

def psi_value(expected, actual):
    # your code here
    pass
''', [('psi_value([0.10, 0.30, 0.35, 0.20, 0.05], [0.05, 0.15, 0.30, 0.30, 0.20])', 0.3948),
      ('psi_value([0.5, 0.5], [0.5, 0.5])', 0.0),
      ('psi_value([0.25, 0.75], [0.5, 0.5])', 0.2747)],
         '''
import math

def psi_value(expected, actual):
    total = 0.0
    for e, a in zip(expected, actual):
        total += (a - e) * math.log(a / e)
    return round(total, 4)
''', 'Loop over the bins together with zip and add each term.', '<p>PSI is a symmetric form of the Kullback Leibler divergence: KL(a || e) + KL(e || a). Empty bins make it infinite, so real code adds a tiny value to each share.</p>')

K.must('The ML loop', 'Collect, label (or learn normal), features, train, validate on later data, deploy with a threshold, analyst feedback, watch drift, retrain. Denning 1987 anomaly model, Graham 2002 Bayes spam filter. Most work is data, labels and evaluation (Sommer and Paxson 2010).')
K.must('Naive Bayes', 'score = log(P(phish) / P(safe)) + &Sigma; log(P(w | phish) / P(w | safe)). Laplace P(w | c) = (count + 1) / (N<sub>c</sub> + |V|). P = 1 / (1 + e<sup>&minus;score</sup>). Logs avoid underflow.')
K.must('Logistic regression', 'p = &sigma;(w &middot; x + b), log loss, gradient (p &minus; y) x<sub>i</sub>. Features: length, dots, @ or hyphen, HTTPS, digits, entropy. Beware shortcut learning, test on newer data.')
K.must('Anomalies', 'z = (x &minus; &mu;) / &sigma; is fooled by outliers. Robust M = 0.6745 (x &minus; median) / MAD, flag above 3.5. Isolation forest: s = 2<sup>&minus;E[h]/c(n)</sup>, near 1 anomaly, 0.5 average. Unusual is not proof of malicious.')
K.must('Metrics', 'Precision TP/(TP+FP), recall TP/(TP+FN), F1, FPR FP/(FP+TN). ROC AUC = chance an attack outranks a normal event. Base rate: precision = r TPR / (r TPR + (1 &minus; r) FPR). KDD 99 flaws, use time splits.')
K.must('Malware and drift', 'Static (imports, entropy above about 7.2 suggests packing) and dynamic (sandbox API calls) features. Jaccard |A &cap; B| / |A &cup; B|. EMBER 2018. PSI = &Sigma; (a &minus; e) ln(a/e): below 0.1 stable, above 0.25 act. SHAP explains alerts.')

T = K.topic(
    slug='cy-mlsec', topic='cy-mlsec', step=(1, 'Machine learning and security', 'cy-a1', 'Using machine learning to find attacks, and protecting machine learning systems from attackers.', 'Advanced'),
    title='Machine learning for security', short='ML for security', badge='1.1', minutes=80,
    lead='How security teams use machine learning and where it fails: the detection loop, a naive Bayes phishing filter, features and logistic regression for links, anomaly detection with robust statistics and isolation forests, honest metrics with ROC, AUC and the base rate, malware similarity, drift with PSI, and explaining alerts.',
    desc='machine learning for security, detection pipeline, naive Bayes, spam filter, phishing, Laplace smoothing, log odds, logistic regression, gradient descent, feature engineering, URL features, entropy, shortcut learning, anomaly detection, z score, robust z score, MAD, isolation forest, UEBA, precision, recall, F1, ROC curve, AUC, base rate fallacy, KDD Cup 99, NSL-KDD, malware classification, static analysis, dynamic analysis, sandbox, Jaccard similarity, EMBER, concept drift, data drift, population stability index, PSI, SHAP, explainability',
    summary='Detection loop, naive Bayes filter, phishing link features with logistic regression, robust anomaly detection and isolation forest, ROC and the base rate, malware similarity, drift and explanations.',
    keywords=['machine learning', 'naive Bayes', 'logistic regression', 'anomaly detection', 'isolation forest', 'ROC AUC', 'precision', 'recall', 'malware', 'drift', 'PSI'],
    recap='<p>Learn from data, measure with precision and recall at the real base rate, test on newer data, watch for drift, and keep analysts in the loop.</p>',
    added='2026-11-15')
