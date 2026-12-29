# Advanced 2.3: differential privacy. Checked against Warner, "Randomized Response" (JASA 1965), Sweeney's linkage of
# the Massachusetts hospital data (1997) and "Simple Demographics Often Identify People Uniquely" (2000), the AOL
# search log release (2006), Narayanan and Shmatikov on the Netflix Prize data (IEEE S&P 2008), Dinur and Nissim
# (PODS 2003), Dwork, McSherry, Nissim and Smith (TCC 2006, Godel Prize 2017), Dwork and Roth, "The Algorithmic
# Foundations of Differential Privacy" (2014), McSherry and Talwar (FOCS 2007), Erlingsson, Pihur and Korolova, RAPPOR
# (ACM CCS 2014), Apple's differential privacy overview (2017), Abadi et al., "Deep Learning with Differential Privacy"
# (ACM CCS 2016), Mironov, Renyi differential privacy (CSF 2017), McMahan et al., DP-FedAvg (ICLR 2018), Yeom et al.
# (CSF 2018), and the US Census Bureau's disclosure avoidance documentation for the 2020 Census.
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk

chapter('cy-dp')
K = Kit()

K.code('randomized_response', r'''
# Randomised response (Warner 1965): ask a sensitive yes or no question so that no single answer can be trusted
import math
import random

random.seed(1)
TRUE_RATE = 0.30                          # 30% really did cheat on the exam (unknown to the surveyor)
people = [random.random() < TRUE_RATE for _ in range(2000)]

def answer(truth):
    if random.random() < 0.5:             # first coin heads: tell the truth
        return truth
    return random.random() < 0.5          # tails: flip again and say yes on heads, no on tails

answers = [answer(t) for t in people]
yes = sum(answers) / len(answers)
estimate = 2 * yes - 0.5                  # P(yes) = 0.5 * p + 0.25, so p = 2 * P(yes) - 0.5
print(f"share answering yes: {yes:.3f}")
print(f"estimated true rate: {estimate:.3f}   (actual {sum(people) / len(people):.3f})")

# privacy: P(yes | truth yes) = 0.75 and P(yes | truth no) = 0.25, so the ratio is 3
eps = math.log(0.75 / 0.25)
print(f"epsilon = ln 3 = {eps:.4f}: any single 'yes' is at most 3 times more likely from a cheater")
''', long=True)

K.code('laplace_count', r'''
# The Laplace mechanism: answer a counting query with noise of scale sensitivity / epsilon
import random

random.seed(3)
def laplace(scale):
    # the difference of two exponential draws has a Laplace distribution
    return random.expovariate(1 / scale) - random.expovariate(1 / scale)

true_count = 412                           # patients in a database with a certain disease
sensitivity = 1                            # adding or removing one person changes a count by at most 1
for eps in (0.1, 0.5, 1.0, 5.0):
    b = sensitivity / eps
    answers = [true_count + laplace(b) for _ in range(1000)]
    mean_err = sum(abs(a - true_count) for a in answers) / len(answers)
    print(f"eps {eps:3}: scale b = {b:5.1f}, one answer {answers[0]:7.1f}, average error {mean_err:5.1f} (theory b = {b:.1f})")
print("\nSmaller epsilon means more privacy and more noise. The noise does not depend on the database size,")
print("so for large counts the relative error is tiny.")
''', long=True)

K.code('budget_tracker', r'''
# A privacy budget: sequential composition adds epsilons, parallel composition on disjoint groups does not
class Budget:
    def __init__(self, total):
        self.total, self.spent = total, 0.0

    def spend(self, eps, what):
        if self.spent + eps > self.total + 1e-12:
            print(f"  REFUSED  {what:38} needs {eps}, only {self.total - self.spent:.2f} left")
            return False
        self.spent += eps
        print(f"  ok       {what:38} eps {eps:<4}  spent {self.spent:.2f} of {self.total}")
        return True

b = Budget(1.0)
print("sequential queries on the same people:")
b.spend(0.3, "count of diabetics")
b.spend(0.3, "average age of diabetics")
b.spend(0.3, "count of smokers")
b.spend(0.3, "count of diabetic smokers")          # 1.2 would exceed the budget

print("\nparallel queries: one count per city, and each person lives in exactly one city")
cities = ["Delhi", "Mumbai", "Chennai", "Kolkata"]
per_city = 0.5
print(f"  four counts at eps {per_city} each cost only max = {per_city}, not {per_city * len(cities)}")

print("\npost processing is free: rounding or clipping a noisy answer to 0 or more uses no extra budget.")
print("group privacy: protecting a family of 4 with eps 0.5 each person means eps 2.0 for the family.")
''')

K.code('gaussian_mean', r'''
# The Gaussian mechanism and a private average with clipping
import math
import random

random.seed(8)
def gaussian_sigma(sensitivity, eps, delta):
    # classic bound (Dwork and Roth 2014), valid for eps below 1
    return sensitivity * math.sqrt(2 * math.log(1.25 / delta)) / eps

salaries = [random.gauss(60, 15) for _ in range(4999)] + [2500]   # thousands of rupees a month, one huge outlier
L, U = 0, 200                                                      # clip every value into a known range
clipped = [min(U, max(L, s)) for s in salaries]
n = len(clipped)
sens = (U - L) / n                                                  # one person can move the mean by at most this

eps, delta = 0.5, 1e-5
sigma = gaussian_sigma(sens, eps, delta)
noisy_mean = sum(clipped) / n + random.gauss(0, sigma)
print(f"true mean (with outlier) {sum(salaries) / n:.3f}, clipped mean {sum(clipped) / n:.3f}")
print(f"sensitivity {sens:.4f}, sigma {sigma:.4f}, private mean {noisy_mean:.3f}")
print(f"Laplace scale for the same eps would be {sens / eps:.4f} (std {math.sqrt(2) * sens / eps:.4f})")
print("Clipping bounds the sensitivity: without it, one billionaire could move the mean without limit.")
''', long=True)

K.code('dp_sgd', r'''
# DP-SGD (Abadi et al. 2016) on a tiny logistic regression: clip each example's gradient, add Gaussian noise
import math
import random

random.seed(2)
def make(n):
    out = []
    for _ in range(n):
        y = random.randint(0, 1)
        c = 0.65 if y else 0.35
        out.append(([random.gauss(c, 0.12), random.gauss(c, 0.12)], y))
    return out

train, test = make(600), make(400)

def grad(w, x, y):
    p = 1 / (1 + math.exp(-(w[0] * x[0] + w[1] * x[1] + w[2])))
    return [(p - y) * x[0], (p - y) * x[1], p - y]

def accuracy(w):
    return sum(((w[0] * x[0] + w[1] * x[1] + w[2]) > 0) == y for x, y in test) / len(test)

def train_model(private, C=1.0, sigma=1.0, batch=60, steps=300, lr=0.5):
    w = [0.0, 0.0, 0.0]
    for _ in range(steps):
        sample = random.sample(train, batch)
        total = [0.0, 0.0, 0.0]
        for x, y in sample:
            g = grad(w, x, y)
            if private:
                norm = math.sqrt(sum(v * v for v in g))
                g = [v * min(1, C / norm) for v in g] if norm > 0 else g   # 1. clip to length C
            total = [t + v for t, v in zip(total, g)]
        if private:
            total = [t + random.gauss(0, sigma * C) for t in total]         # 2. add noise to the sum
        w = [wi - lr * t / batch for wi, t in zip(w, total)]
    return w

print(f"ordinary SGD:             test accuracy {accuracy(train_model(False)):.3f}")
for sigma in (0.5, 4.0, 30.0):
    print(f"DP-SGD, noise sigma {sigma:4}: test accuracy {accuracy(train_model(True, sigma=sigma)):.3f}")
print(f"\nsampling rate q = 60 / 600 = {60 / 600}. A privacy accountant turns q, sigma and the number of steps into (eps, delta).")
''', long=True)

K.code('exp_mechanism', r'''
# The exponential mechanism (McSherry and Talwar 2007): pick the best option privately, for example the most
# common weak password pattern in a breach dataset, without revealing exact counts.
import math
import random

random.seed(4)
counts = {"name + year": 410, "123456 style": 395, "keyboard walk": 220, "word + !": 180, "random": 15}
SENS = 1                               # one person changes any count by at most 1

def probabilities(eps):
    weights = {k: math.exp(eps * c / (2 * SENS)) for k, c in counts.items()}
    total = sum(weights.values())
    return {k: w / total for k, w in weights.items()}

for eps in (0.01, 0.05, 0.2):
    p = probabilities(eps)
    print(f"eps {eps}: " + ", ".join(f"{k} {v:.3f}" for k, v in p.items()))

p = probabilities(0.05)
pick = random.choices(list(p), weights=list(p.values()))[0]
print("\nreleased answer with eps 0.05:", pick)
''')

K.lesson('idea', 'Why anonymising data is not enough', f'''
<h3>The village newspaper without names</h3>
<p>In the village newspaper it says: &ldquo;A woman, 54, who lives next to the church and keeps goats, has won 20,000 in the lottery.&rdquo; No name. The editor is proud of how careful he has been. By eleven in the morning three people have been to see Agnes and congratulated her.</p>
<p>Leaving out the name helps only if there are many people to whom the rest applies as well. In a village there is one woman next to the church with goats. And it turns out that a big country is a village too, if you only know enough about somebody.</p>
{wwh('<b>Differential privacy (DP)</b> is a mathematical promise about a data release: adding or removing any one person changes the probability of every possible output by at most a factor e<sup>&epsilon;</sup>.',
     'Removing names fails because other facts link records back to people, and accurate answers to many queries can rebuild a database. DP holds whatever an attacker already knows.',
     'Add carefully sized random noise to answers (Laplace or Gaussian), or to the data itself (randomised response), track the total privacy loss as a budget, and clip each person’s contribution so the noise can hide it.')}
<p>In 1997 Latanya Sweeney was a student. In the state of Massachusetts, hospital data had been released, without names, but with postcode, date of birth and sex. She bought the voters&rsquo; list of a town for twenty dollars. The same three things were in it, and the name. She put the two lists on top of each other and found the medical file of the governor. Later she estimated that these three details alone single out about 87 percent of Americans.</p>
{table(['Failure of anonymisation', 'Year', 'How people were found'], [
    ['Massachusetts hospital records', '1997', 'ZIP code, birth date and sex joined with a voter list'],
    ['AOL search logs', '2006', 'The searches themselves described the person'],
    ['Netflix Prize ratings', '2008', 'Matched with public IMDb reviews'],
    ['Database reconstruction', '2003 theory, 2010 Census tests', 'Too many accurate statistics rebuild the records']])}
<p>Four cases, and each time clever people had been careful beforehand. With AOL the names had been replaced by numbers, but people search for their own street and their own illness. With Netflix it was only film ratings, and somebody had rated the same films elsewhere under his real name. The fourth row is the most unpleasant. There nobody had handed out any single records, only statistics. But if you publish enough precise totals, you can calculate back who must be behind them, like in a number puzzle.</p>
<p>So the question is not &ldquo;which columns do I leave out?&rdquo;. You can never know what else somebody has in his drawer. The question has to be a different one: how can I answer in such a way that it makes practically no difference whether you are in it at all?</p>
<p>In 2006 four researchers around Cynthia Dwork turned this question into a definition. It is called differential privacy, and this chapter builds it up step by step from a coin.</p>
{src('Warner (1965), Sweeney (1997, 2000), AOL search logs (2006), Narayanan and Shmatikov (2008), Dinur and Nissim (2003), Dwork, McSherry, Nissim and Smith (2006), Dwork and Roth (2014), McSherry and Talwar (2007), RAPPOR (2014), Apple (2017), Abadi et al. (2016), Mironov (2017), McMahan et al. (2018), Yeom et al. (2018), US Census Bureau 2020 disclosure avoidance.')}
''', kw=['anonymisation', 'de identification', 'Sweeney', 'quasi identifiers', 'AOL search logs', 'Netflix Prize', 'Narayanan Shmatikov', 'Dinur Nissim', 'reconstruction attack', 'differential privacy', 'Dwork', 'US Census 2020', 'Godel Prize'])

K.lesson('rr', 'Randomised response: the first private survey', f'''
<h3>Did you copy?</h3>
<p>A teacher would like to know how many pupils cheated in the exam. Not who. Only how many. If she asks, everybody says no. Of course.</p>
<p>So she says: &ldquo;Everybody goes behind the board and tosses a coin. Heads: tell the truth. Tails: toss again, and say yes for heads and no for tails, whatever the truth is. Nobody sees your coin.&rdquo;</p>
<p>Leon comes out and says &ldquo;yes&rdquo;. Did Leon cheat? Perhaps. Perhaps his coin was tails and then heads. He can look everybody in the eye and say &ldquo;it was the coin&rdquo;, and nobody can contradict him. This trick is called randomised response, and Stanley Warner thought of it in 1965.</p>
<p>And now for the astonishing part. Although the teacher cannot trust a single answer, she finds out the number.</p>
{viz('cyrr')}
<p>Somebody who cheated says yes with three quarters: half because of the truth, and a quarter because of the second coin. Somebody who did not says yes with one quarter. With 30 percent cheaters 40 percent say yes. The teacher turns it round: double the share, minus one half. 0.80 minus 0.50 is 0.30.</p>
<p>Set it to 10 percent. Even now 30 percent say yes, and most of these have done nothing at all. Precisely this protects those who did.</p>
{run('randomized_response')}
<p>40.5 percent said yes. That makes an estimate of 31.0 percent. In truth it was 29.2. Not exact, but you know what you wanted to know. With more people it becomes more accurate, because the coins even out.</p>
<h3>How well is Leon protected?</h3>
{fxs(fx('Probability of a yes', 'P(yes) = &frac12; p + &frac14;', 'p = 0.3: 0.15 + 0.25 = 0.40.', key=True),
     fx('Unbiased estimate of the true rate', 'p&#770; = 2 &times; (share of yes) &minus; &frac12;', 'Share 0.405: 0.81 &minus; 0.5 = 0.31.', key=True),
     fx('Privacy of randomised response', '&epsilon; = ln(P(yes | yes) / P(yes | no)) = ln((3/4) / (1/4)) = ln 3', 'ln 3 &asymp; 1.0986.', key=True),
     fx('General coin with truth probability t', '&epsilon; = ln((t + (1 &minus; t)/2) / ((1 &minus; t)/2))', 't = 0.5 gives ln 3. t = 0.75 gives ln 7 &asymp; 1.95, less privacy, less noise.'))}
<p>If you hear a &ldquo;yes&rdquo;, it is three times as likely from a cheater as from an honest one. Three quarters divided by one quarter. This number three is the whole protection. The closer to 1, the better, because at 1 the answer would say nothing at all.</p>
<p>For calculating you take the logarithm of it and call it epsilon, ε. For three it is about 1.1. Remember it as the size of the hole in the curtain. Small ε, small hole. The last card shows the exchange: if people are to tell the truth more often, the teacher gets a better number, and the hole gets bigger.</p>
''', kw=['randomised response', 'Warner 1965', 'plausible deniability', 'local differential privacy', 'LDP', 'RAPPOR', 'Apple differential privacy', 'unbiased estimate', 'ln 3'])

K.lesson('defn', 'The definition, sensitivity and the Laplace mechanism', f'''
<h3>Two worlds</h3>
<p>There are two worlds. In the one you filled in the form. In the other you put it in the bin. Everything else is the same. Then a statistic is published. An observer sees it and would like to guess in which of the two worlds he is living.</p>
<p>If he cannot do it, you are protected. Not because he knows little. He may know everything, every other person, your whole street, your diary. He just cannot tell from this statistic whether you were in it.</p>
<p>This is the definition of differential privacy. Whatever comes out, it must be almost equally likely in both worlds. &ldquo;Almost&rdquo; means at most e to the power of ε times as likely.</p>
{viz('cylaplace')}
<p>The green curve is the world without you, 100 people. The red one is the world with you, 101. To both a random number is added before publishing. The observer sees 102. In the one world that would be a density of 0.0920, in the other 0.1516. He leans a little towards the red one. A little. The ratio is 0.607, and it cannot get below this value anywhere.</p>
<p>Now push the published value from left to right. The ratio always stays between 0.607 and 1.649. Then set ε to 0.1. The two curves lie almost on top of each other, and the numbers become blurred. Then to 2. Two narrow peaks, and whoever sees a 101 knows quite a lot.</p>
<h3>How much do you have to blur?</h3>
<p>As much as one single person can change the result. This is called sensitivity.</p>
{fxs(fx('&epsilon;-differential privacy', 'P[M(D) &isin; S] &le; e<sup>&epsilon;</sup> &middot; P[M(D&prime;) &isin; S] for all neighbours D, D&prime; and all S', 'Approximate (&epsilon;, &delta;)-DP adds + &delta; on the right.', key=True),
     fx('Sensitivity', '&Delta;f = max over neighbours of |f(D) &minus; f(D&prime;)|', 'A count: 1. A mean of n values in [L, U]: (U &minus; L) / n.', key=True),
     fx('Laplace mechanism', 'M(D) = f(D) + Lap(b), b = &Delta;f / &epsilon;, density (1 / 2b) e<sup>&minus;|x| / b</sup>', '&Delta;f = 1, &epsilon; = 0.5: b = 2, mean absolute error 2, standard deviation 2&radic;2 &asymp; 2.83.', key=True),
     fx('Why it works', 'p(x &minus; f(D)) / p(x &minus; f(D&prime;)) = e<sup>(|x &minus; f(D&prime;)| &minus; |x &minus; f(D)|) / b</sup> &le; e<sup>&Delta;f / b</sup> = e<sup>&epsilon;</sup>', 'By the triangle inequality the exponent is at most &Delta;f / b.'))}
<p>If you count people, one person changes the number by 1. More is not possible. If you calculate the average of 5,000 salaries, one person changes it by a five thousandth of what the biggest salary can be. The more people, the less each one stands out, and the less you have to blur. That is the good news about large numbers.</p>
<p>The noise itself comes from the Laplace distribution, which looks like a tent with a pointed top: small deviations are common, big ones rare. The width is sensitivity divided by ε.</p>
{run('laplace_count')}
<p>412 patients. With ε = 0.1 the answer might be 406.9, on average it is off by 10. With 0.5 it might be 411.4, off by 2. With 1 it is off by 1. And now the sentence at the bottom: the noise does not depend on how many there are. With 412 people an error of 2 is half a percent. With 4 million it is nothing. With 6 people it is a third. For a village of 50 inhabitants, differential privacy gives you hardly any usable number. That is no defect. In a village of 50 inhabitants there is no statistic that does not give anybody away.</p>
{deep('What does &epsilon; mean in practice', '<p>Think of an attacker who believes with probability 50% that you are in a database. After seeing an &epsilon;-DP answer, their belief can rise to at most e<sup>&epsilon;</sup> / (1 + e<sup>&epsilon;</sup>): 52.5% for &epsilon; = 0.1, 73% for &epsilon; = 1, 88% for &epsilon; = 2. Researchers often call &epsilon; &le; 1 strong. Real deployments have used values from below 1 to above 10, so always ask what &epsilon; a system uses and over what time period.</p>')}
<p>In the box, ε is translated into something you can imagine. Somebody thinks it is fifty fifty that you are in it. After an answer with ε = 0.1 he is at most 52.5 percent sure. With 1 it is 73, with 2 it is 88. So if somebody says &ldquo;we use differential privacy&rdquo;, there is exactly one question to ask back: with which ε?</p>
''', kw=['definition', 'neighbouring databases', 'epsilon', 'delta', 'approximate DP', 'sensitivity', 'Laplace mechanism', 'scale', 'triangle inequality', 'posterior belief'])

K.lesson('compose', 'Composition and the privacy budget', f'''
<h3>Twenty harmless questions</h3>
<p>You know the game. &ldquo;Is it an animal?&rdquo; &ldquo;Does it live in the water?&rdquo; &ldquo;Is it bigger than a dog?&rdquo; Each answer gives away almost nothing. After twenty you know that it is a sea otter.</p>
<p>It is the same with statistics. Every blurred answer has a small hole, and the holes add up. Even simpler: if somebody asks the same question a thousand times and takes the average, the noise disappears by itself.</p>
<p>Differential privacy is the first method that can count this. If you answer with ε = 0.3 and then again with 0.3, then together it was 0.6. So you can fix how much is allowed in total beforehand. This is called the privacy budget. Like pocket money. When it is gone, it is gone.</p>
{viz('cybudget')}
<p>The budget is 1. The number of diabetics costs 0.3, the average age another 0.3. Then comes a count per city, four cities at 0.2 each, and it still costs only 0.2 altogether. Then there is 0.2 left, and the next two questions want 0.3. Refused, both.</p>
<p>Then raise the budget to 2. All the questions go through. Nobody has cheated. You have only decided that you protect the patients less.</p>
{run('budget_tracker')}
<p>The program shows the same, and after that three rules that are worth remembering.</p>
{fxs(fx('Sequential composition', '&epsilon;<sub>total</sub> &le; &Sigma; &epsilon;<sub>i</sub>', '0.3 + 0.3 + 0.3 = 0.9. A fourth query of 0.3 would exceed a budget of 1.', key=True),
     fx('Parallel composition (disjoint groups)', '&epsilon;<sub>total</sub> = max &epsilon;<sub>i</sub>', 'Four city counts at 0.5 each cost 0.5, not 2.', key=True),
     fx('Group privacy', '&epsilon;<sub>group</sub> = k &epsilon;', 'A family of 4 at &epsilon; = 0.5: 2.', key=True),
     fx('Advanced composition (k queries)', '&epsilon;<sub>total</sub> &asymp; &epsilon; &radic;(2k ln(1/&delta;&prime;)) + k &epsilon; (e<sup>&epsilon;</sup> &minus; 1)', 'Grows like &radic;k rather than k for small &epsilon;.'))}
<p>One after another on the same people: add up. Side by side on different people: only the biggest counts, because everybody lives in just one city and is therefore affected only once. For groups: multiply. If one person is protected with 0.5, then a family of four, taken together, is protected only with 2. If all four have the same rare illness, you notice the family sooner than the individual.</p>
<p>And a fourth, which costs nothing: whatever you do afterwards with a published number, rounding it, drawing it, passing it on, does not make the hole any bigger. The secret does not get out through calculating. This is called post processing, and it is the reason why you can calm down after publishing.</p>
<p>The fifth card says that with very many small questions the simple sum is too strict. Exactly how much it is with a hundred thousand steps is worked out by special programs, so called accountants. You will need them in the lesson after next.</p>
''', kw=['composition', 'sequential composition', 'parallel composition', 'privacy budget', 'post processing', 'group privacy', 'advanced composition', 'Renyi differential privacy', 'privacy accountant'])

K.lesson('mech', 'The Gaussian and exponential mechanisms', f'''
<h3>The man with the yacht</h3>
<p>In a company 4,999 people earn around 60 a month, in thousands of rupees. One earns 2,500. The average is supposed to be published. How much can one single person change it? If it is the man with the yacht, a great deal. So you would have to blur a great deal, and the number would be worthless for everybody, because of one man.</p>
<p>So you say beforehand: whoever earns more than 200 counts as 200. This is called clipping. The man with the yacht is still in it. He just does not tower over everybody any more.</p>
{run('gaussian_mean')}
<p>The average with the outlier would be 60.500. With clipping it is 60.040. And the published one, with noise, is 59.987. Clipping has cost more accuracy than the noise. This is typical, and it is the decision that needs the most thought: cut too low, and you falsify the average. Cut too high, and you need more noise.</p>
<p>The noise here comes from the bell curve, the Gaussian mechanism. For a single number that is not even the best choice, the program says so in line 3: with Laplace it would be 0.1131 instead of 0.3876. The bell curve plays to its strength when a single person changes a thousand numbers at once a little, and that is exactly how it is when a model is learning.</p>
{fxs(fx('Gaussian mechanism', 'M(D) = f(D) + N(0, &sigma;<sup>2</sup>), &sigma; = &Delta;<sub>2</sub>f &radic;(2 ln(1.25/&delta;)) / &epsilon;', 'For &epsilon; &lt; 1. &Delta;<sub>2</sub> = 0.04, &epsilon; = 0.5, &delta; = 10<sup>&minus;5</sup>: &sigma; &asymp; 0.3876.', key=True),
     fx('Sensitivity of a clipped mean', '&Delta; = (U &minus; L) / n', 'Range 0 to 200, n = 5000: exactly 0.04.', key=True),
     fx('Exponential mechanism', 'P(r) &prop; exp(&epsilon; u(D, r) / (2 &Delta;u))', 'Counts 410 and 395 with &epsilon; = 0.05: odds e<sup>0.025 &times; 15</sup> = e<sup>0.375</sup> &asymp; 1.45 to 1.', key=True))}
<h3>When the answer is not a number</h3>
<p>&ldquo;Which is the most popular ice cream?&rdquo; You cannot add 2.3 to &ldquo;pistachio&rdquo;. So you do it differently. You hold a draw in which the front runners get more tickets. If pistachio is just ahead of lemon, both have almost the same number of tickets. This is the exponential mechanism.</p>
{run('exp_mechanism')}
<p>What is being looked for is the most common pattern of weak passwords. With ε = 0.01 it is almost a lottery, &ldquo;name and year&rdquo; has 36 percent, &ldquo;123456&rdquo; has 34, and even the rarest has 5. With 0.05 the first has 59 percent. With 0.2 it has 82. The more the counts are apart, and the more ε you spend, the more surely the right one wins. And if the second one wins, that is no catastrophe, because it was almost the first.</p>
''', kw=['Gaussian mechanism', 'L2 sensitivity', 'clipping', 'bounded sensitivity', 'exponential mechanism', 'McSherry Talwar', 'utility function', 'private selection'])

K.lesson('dpml', 'Differential privacy for machine learning: DP-SGD and DP-FedAvg', f'''
<h3>The choir without soloists</h3>
<p>A choirmaster would like a sound in which you cannot pick out anyone. If you listen to the recording, nobody should be able to say: &ldquo;That is Bruno.&rdquo; So he does two things. Nobody may sing louder than a certain mark, not even Bruno. And there is the sea in the background, just loud enough to cover a single voice. You still hear the song perfectly, because forty people are singing it.</p>
<p>This is DP-SGD, published in 2016 by Martín Abadi and his colleagues. When a model is learning, every example pushes it a bit in some direction. Usually you just add up the pushes. Here you do two things beforehand.</p>
{steps('One DP-SGD step', ['Sample a batch: each example is included with probability q = batch size / dataset size.',
        'For each example compute its own gradient g<sub>i</sub>.',
        'Clip: g<sub>i</sub> &larr; g<sub>i</sub> &middot; min(1, C / &Vert;g<sub>i</sub>&Vert;).',
        'Add up the clipped gradients and add noise N(0, &sigma;<sup>2</sup>C<sup>2</sup>) to each coordinate.',
        'Divide by the batch size and take the step w &larr; w &minus; &eta; &middot; noisy average.',
        'The accountant records q, &sigma; and the step, and updates the total (&epsilon;, &delta;).'])}
{viz('cydpsgd')}
<p>There are six arrows, one for each example. The fourth is huge, that is Bruno. In step 2 every arrow is cut to length 1, the circle. In step 3 they are added up: (3.02, 1.27) instead of (4.80, 2.50). In step 4 comes the sea, a random push that is about as big as one single arrow can be at most. In step 5 the model takes a step with that.</p>
<p>Set the length to 3. Hardly anything is cut, Bruno is dominant again, and the sea would have to be three times as loud. This is the same decision as with the yacht.</p>
{run('dp_sgd')}
<p>What does it cost? Ordinary learning reaches 96.3 percent here. With a little noise 96.0. With eight times as much 96.5, and that it is slightly better is pure chance and shows that it does not matter at this level. Only with 30 does it break, 79 percent. In between there is a wide range in which protection costs almost nothing. With such a small task, that is. With big models the price is noticeably higher, and it is the main reason why not everyone does it.</p>
{fxs(fx('DP-SGD noisy gradient', 'g&#771; = (1/B) (&Sigma;<sub>i</sub> clip<sub>C</sub>(g<sub>i</sub>) + N(0, &sigma;<sup>2</sup>C<sup>2</sup> I))', 'B = 60, C = 1, &sigma; = 1: noise of size about 1 on a sum of up to 60.', key=True),
     fx('Sampling rate', 'q = B / N', '60 / 600 = 0.1. Smaller q gives stronger privacy amplification.', key=True),
     fx('Membership advantage under &epsilon;-DP', 'Adv &le; e<sup>&epsilon;</sup> &minus; 1', '&epsilon; = 0.5: at most 0.6487.'))}
<p>The second card explains something pleasant. In every step only a tenth of the examples is drawn. Bruno was most likely not there at all. The observer does not even know whether he sang along this evening. This chance alone makes the hole smaller, and the smaller the sample, the more.</p>
<p>And the third connects to the chapter on attacks. There an attacker could guess who had been in the training data, with an advantage of up to 0.29. With ε = 0.1 the ceiling is about 0.105. This does not apply to the tricks known so far. It applies to all of them, including those that nobody has thought of yet.</p>
<h3>Who mixes in the sea?</h3>
{versus('Local and central differential privacy', ['', 'Local DP', 'Central DP'], [
    ['Who adds the noise', 'Each person, before data leaves their device', 'A trusted curator, after collecting the data'],
    ['Trust needed', 'None in the collector', 'The curator must keep raw data safe'],
    ['Accuracy', 'Much noisier, needs very many people', 'Far more accurate for the same &epsilon;'],
    ['Examples', 'Randomised response, RAPPOR, Apple emoji statistics', 'US Census 2020, DP-SGD, DP-FedAvg with secure aggregation']],
    'Secure aggregation in federated learning gives a middle path: noise added to a sum that nobody sees unmasked, with accuracy close to central DP.')}
<p>With Leon and the coin everybody blurred their own answer. Then you need not trust anybody, but the noise adds up, and you need very many people. If somebody trustworthy collects and blurs once at the end, the result is far more accurate. The American census of 2020 did it like this, Apple does it on the device for its emoji statistics. And in between lies the way from the chapter before last. The phones cover their numbers in pairs, the sum is blurred, and nobody ever saw a single one.</p>
''', kw=['DP-SGD', 'Abadi', 'per example gradients', 'gradient clipping', 'noise multiplier', 'sampling rate', 'privacy amplification', 'moments accountant', 'DP-FedAvg', 'user level privacy', 'local DP', 'central DP', 'membership advantage'])

K.lesson('versus', 'Differential privacy compared with other privacy methods', f'''
<h3>A black bar, a crowd and a curtain</h3>
<p>In a photo you do not want somebody to be recognised. You can put a black bar over his eyes. His mother still recognises him. You can only publish photos in which at least five similar people are standing around. That is better, unless all five are wearing the jersey of the same club, and that is exactly what was to be kept secret. Or you can draw a curtain which has been worked out so that it makes no difference to the picture whether he is standing behind it.</p>
{versus('Privacy methods compared', ['', 'Removing names', 'k anonymity', 'Differential privacy', 'Encryption, MPC, HE'], [
    ['Promise', 'None formal', 'Each record looks like at least k &minus; 1 others', 'Any one person changes outputs by at most e<sup>&epsilon;</sup>', 'Data unreadable without keys, or computed on blindly'],
    ['Holds against extra knowledge?', 'No', 'No, linkage and homogeneity attacks', 'Yes, whatever the attacker knows', 'Yes, for the data in transit or in use'],
    ['Protects the output?', 'No', 'Partly', 'Yes, that is its purpose', 'No, the result itself can still leak'],
    ['Cost', 'None', 'Generalised, less useful data', 'Noise, a privacy budget', 'Computation and engineering']],
    'Use cryptography to protect data while it is stored, sent or computed on, and differential privacy to protect what the published result reveals.')}
<p>The row &ldquo;Holds against extra knowledge?&rdquo; decides everything. The first two methods work as long as nobody has a second list. You cannot promise that.</p>
<p>And the last column does not belong in this competition at all, although it is often mentioned in the same breath. Encryption protects the data on the way to the result. What the result gives away is a different question. If in a company of five the average salary is worked out in perfect encryption, before and after Eva started, then everybody knows what Eva earns. No key was broken for this.</p>
''', kw=['k anonymity', 'linkage attack', 'comparison', 'encryption', 'MPC', 'homomorphic encryption'])

K.lesson('levels', 'From beginner to expert', f'''
<p>A child understands the coin behind the board. For most conversations that is enough. If somebody says &ldquo;it is anonymous, after all, we have deleted the names&rdquo;, then you tell them about the woman with the goats.</p>
{ladder(
    '<p>Data with names removed can often be matched back to people. Adding the right amount of random noise lets researchers learn about groups while protecting each person.</p>',
    '<p>&epsilon;-DP definition, sensitivity, Laplace b = &Delta;/&epsilon;, randomised response &epsilon; = ln 3, Gaussian &sigma;, composition (sum, max, k&epsilon;), exponential mechanism, DP-SGD clip and noise, Adv &le; e<sup>&epsilon;</sup> &minus; 1.</p>',
    '<p>Use libraries such as OpenDP, Google’s DP library, Opacus or TensorFlow Privacy, choose &epsilon; and &delta; with stakeholders, track budgets, and combine DP with secure aggregation in FL.</p>',
    '<p>Research tighter accounting, private synthetic data, DP for large language models, fairness under DP, and the policy question of what &epsilon; society should accept.</p>')}
{grow('Explain why anonymisation fails and how noise can protect people.',
      'Apply the core mechanisms and budget their total cost.',
      'Deploy differential privacy in analytics and machine learning systems.')}
''', kw=['beginner', 'expert', 'OpenDP', 'Opacus', 'TensorFlow Privacy', 'synthetic data'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the clinic boat of Leticia</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At Leticia, where Colombia, Brazil and Peru meet on the Amazon, a clinic boat goes from village to village. Dr. Marisol treats everything on it, including things that people do not talk about. Every quarter the health authority wants to have numbers. She sends a table: village, illness, number of cases.</p>
<p>One day an old fisherman, Don Evaristo, is sitting in front of her and asks why his neighbour no longer comes to eat with him. She does not understand. He takes a newspaper out of his bag. &ldquo;New cases of tuberculosis: Puerto Nariño 14, Macedonia 9&rdquo;, and then the name of his village: 1. The village has 80 inhabitants. Everybody had seen who had been on the boat twice in one week.</p>
<p>There was no name in the table. Marisol cannot sleep that night.</p>
<p>Her brother in law Joaquín, who works with statistics in Bogotá, comes on the boat for a week. &ldquo;We do not need to stop,&rdquo; he says. &ldquo;We need to answer in such a way that it does not matter whether Evaristo was there.&rdquo; He explains it to her with a coin. She understands the coin at once. It takes her longer to come to terms with the idea of sending in a wrong number on purpose. &ldquo;Not wrong,&rdquo; says Joaquín. &ldquo;Blurred. And we say how much.&rdquo;</p>
<p>They decide on a budget for the year and write it on the wall: 1. Then they go through what the authority really needs. A number for each village? No. It needs to know where to send medicine, and it sends it to four regions. For four regions the counts are 60 to 200. With noise of 4 to 5 they are perfectly usable. Every person lives in just one region, so the four together cost only as much as one.</p>
<p>Then the authority would like the same broken down by age as well. And by sex. And by month. Marisol points at the wall. A quarter for the counts, that makes four times a quarter, and then it is used up. &ldquo;You have to choose,&rdquo; she writes. &ldquo;We can answer one of the three well, or all three badly.&rdquo; It takes two weeks until the reply comes. Nobody had ever asked them that. They take the age.</p>
<p>The next report says: region 3, 118, and next to it &ldquo;accurate to about 4&rdquo;. In the newspaper there is no longer the name of any village.</p>
<p>Evaristo&rsquo;s treatment is finished in March. The neighbour comes to eat again, a bit ashamed, with a big fish. Marisol does not tell anybody about it. She only writes it here, blurred.</p>
<h3>A wrong belief: &ldquo;We have removed the names, so it is anonymous&rdquo;</h3>
<p>A name is just one more column, and not even the best one. Date of birth, postcode and sex together are more unique than most names. Three films with the date are as good as a fingerprint. Four places at which a phone was during a day are enough for almost anybody.</p>
<p>Whoever deletes columns is betting on what others do not know. He makes the bet today, and it has to hold in ten years, with all the lists that will come out by then. Differential privacy is not a bet. It says: even if they know everything else.</p>
<p>It is not free. You pay with accuracy, and you have to choose which questions you want to have answered. But this was always so. Before, others paid.</p>
<h3>What you should take with you</h3>
<ul><li>The woman with the goats needs no name.</li><li>A coin protects the individual and still gives away the number.</li><li>Protected means: from the result nobody can tell whether you were in it.</li><li>Blur as much as one single person can change. With many people that is little.</li><li>Holes add up. Set the budget first, and then choose the questions.</li><li>Clip the yacht before you calculate the average.</li><li>Always ask: which ε, and for how long?</li></ul>
<p>Something for today: do the experiment with the coin with ten people at a harmless question, for example whether they have ever regifted a present. Count the yes answers, double the share and subtract one half. The number will be a bit off. And nobody will have had to blush.</p>
{recap([
    '<b>Why</b>: removing names fails (Sweeney 1997, AOL 2006, Netflix 2008), too many accurate answers rebuild data (Dinur and Nissim 2003). DP (Dwork et al. 2006) protects the process, not the dataset.',
    '<b>Randomised response</b>: P(yes) = p/2 + 1/4, p&#770; = 2 &times; share &minus; 1/2, &epsilon; = ln 3. Local DP: RAPPOR, Apple.',
    '<b>Definition</b>: P[M(D) &isin; S] &le; e<sup>&epsilon;</sup> P[M(D&prime;) &isin; S] (+ &delta;). Sensitivity &Delta;f. Laplace noise b = &Delta;f / &epsilon;.',
    '<b>Composition</b>: sequential sum, parallel max, post processing free, group k&epsilon;, advanced and Rényi accountants. Budgets.',
    '<b>Mechanisms</b>: Gaussian &sigma; = &Delta;<sub>2</sub>&radic;(2 ln(1.25/&delta;))/&epsilon;, clipping bounds sensitivity, exponential mechanism P &prop; e<sup>&epsilon;u/(2&Delta;u)</sup>.',
    '<b>ML</b>: DP-SGD clips per example gradients to C and adds N(0, &sigma;<sup>2</sup>C<sup>2</sup>), accountant gives (&epsilon;, &delta;). DP-FedAvg for users. Adv &le; e<sup>&epsilon;</sup> &minus; 1.'],
    'Advanced 3.1: blockchain security, where hashes, signatures and consensus protect money that has no bank behind it.')}
{files('Three tasks: a Laplace scale, the randomised response estimate, and a privacy budget checker.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why did removing names fail to protect the Massachusetts hospital records in 1997?', ['The names were encrypted badly', 'ZIP code, birth date and sex could be linked to a voter list', 'The hospital published passwords', 'It did not fail'], 1, 'Quasi identifiers.', 'Sweeney found the governor’s records this way.')
K.quiz('e', 'A smaller &epsilon; means', ['Less privacy and less noise', 'More privacy and more noise', 'No change', 'Faster queries'], 1, 'e<sup>&epsilon;</sup> close to 1.', 'Outputs with and without you become almost the same.')
K.quiz('e', 'What is the sensitivity of a counting query?', ['0', '1', 'n', 'Infinite'], 1, 'One person.', 'Adding or removing one person changes a count by at most 1.')
K.quiz('e', 'In randomised response, who adds the noise?', ['The server', 'Each person, with a coin', 'The government', 'Nobody'], 1, 'Local.', 'This is local differential privacy.')
K.quiz('m', 'What noise scale does the Laplace mechanism use?', ['&epsilon; / &Delta;f', '&Delta;f / &epsilon;', '&Delta;f &times; &epsilon;', '1'], 1, 'Sensitivity over epsilon.', 'Bigger sensitivity or smaller &epsilon; means more noise.')
K.quiz('m', 'Three queries at &epsilon; = 0.2 each on the same people cost at most', ['0.2', '0.6', '0.008', '1'], 1, 'Sequential composition.', 'Epsilons add.')
K.quiz('m', 'Counts for 5 separate cities at &epsilon; = 0.4 each, everyone in exactly one city, cost', ['2.0', '0.4', '0.08', '5'], 1, 'Parallel composition.', 'Each person is in only one query.')
K.quiz('m', 'Why is post processing free in DP?', ['It is not', 'Anything computed from a DP output without the data cannot reveal more about a person', 'It uses a new budget', 'Rounding adds noise'], 1, 'No new access to data.', 'Rounding or clipping a noisy count keeps the same &epsilon;.')
K.quiz('m', 'Why does DP-SGD clip each example’s gradient?', ['To speed up training', 'To bound each example’s influence so noise of known size can hide it', 'To save memory', 'To remove outliers from the test set'], 1, 'Sensitivity.', 'Without clipping the sensitivity is unbounded.')
K.quiz('h', 'Randomised response with a fair coin has &epsilon; equal to', ['ln 2', 'ln 3', '1', '3'], 1, '(3/4) / (1/4).', 'ln 3 &asymp; 1.0986.')
K.quiz('h', 'Under &epsilon;-DP, a membership inference attacker’s advantage is at most', ['&epsilon;', 'e<sup>&epsilon;</sup> &minus; 1', '1 &minus; e<sup>&minus;&epsilon;</sup>', '0'], 1, 'Yeom et al. 2018.', 'For &epsilon; = 0.1 that is about 0.105.')
K.quiz('h', 'Which mechanism privately chooses a non numeric answer such as the most common category?', ['Laplace', 'Gaussian', 'Exponential mechanism', 'Randomised response'], 2, 'Scores and exponential weights.', 'P(r) &prop; exp(&epsilon; u / 2&Delta;u).')
K.quiz('h', 'Why is local DP much noisier than central DP for the same &epsilon;?', ['It uses Gaussian noise', 'Every person adds noise, so the total noise grows with the number of people', 'It has no budget', 'It is not noisier'], 1, 'Noise per record.', 'Central DP adds noise once to the final answer.')
K.quiz('x', 'In the style of a Harvard CS 208 question: an attacker’s prior that you are in a dataset is 50%. After one &epsilon; = 1 DP release, what is the highest their belief can be?', ['50%', 'About 73%', '100%', 'About 99%'], 1, 'e / (1 + e).', 'e<sup>1</sup> / (1 + e<sup>1</sup>) &asymp; 0.731.')
K.quiz('x', 'In the style of an IIT Bombay privacy course: the mean of n = 1000 salaries clipped to [0, 200]. What is its sensitivity?', ['200', '0.2', '1', '1000'], 1, '(U &minus; L) / n.', '200 / 1000 = 0.2.')

K.calc('e', 'A count with sensitivity 1 and &epsilon; = 0.5. Laplace scale b?', '2', '&Delta; / &epsilon;.', ['&Delta; = 1.', '1 / 0.5.', eq('b = 2')], check=2)
K.calc('e', 'Randomised response with a true rate p = 0.3. Expected share of yes answers?', '0.4', 'p/2 + 1/4.', ['0.3 / 2 = 0.15.', 'Plus 0.25.', eq('0.40')], check=0.4)
K.calc('e', 'A yes share of 0.405. Estimated true rate?', '0.31', '2 &times; share &minus; 0.5.', ['2 &times; 0.405 = 0.81.', 'Minus 0.5.', eq('0.31')], check=0.31)
K.calc('m', 'Randomised response &epsilon; = ln 3. Round to 4 decimals.', '1.0986', 'Natural log.', ['P(yes | yes) / P(yes | no) = 3.', 'ln 3.', eq('&asymp; 1.0986')], check=round(math.log(3), 4))
K.calc('m', 'Laplace scale b = 2. Standard deviation of the noise? Round to 4 decimals.', '2.8284', '&radic;2 b.', ['Variance of Laplace(b) is 2b<sup>2</sup> = 8.', '&radic;8.', eq('&asymp; 2.8284')], check=round(math.sqrt(8), 4))
K.calc('m', 'Queries of &epsilon; 0.3, 0.3 and 0.3 on the same people. Total?', '0.9', 'Sequential composition.', ['Add the epsilons.', '0.3 &times; 3.', eq('0.9')], check=0.9)
K.calc('m', 'A family of 4 with &epsilon; = 0.5 per person. Group &epsilon;?', '2', 'k &epsilon;.', ['k = 4.', '4 &times; 0.5.', eq('2')], check=2)
K.calc('m', 'Mean of 5000 values clipped to [0, 200]. Sensitivity? Round to 4 decimals.', '0.04', '(U &minus; L) / n.', ['U &minus; L = 200 &minus; 0 = 200.', 'n = 5000, so one person changes the sum by at most 200 and the mean by 200 / n.', eq('200 / 5000 = 0.04')], check=round(200 / 5000, 4))
K.calc('h', 'Gaussian mechanism with &Delta;<sub>2</sub> = 0.04, &epsilon; = 0.5, &delta; = 10<sup>&minus;5</sup>. &sigma;? Round to 4 decimals.', '0.3876', '&Delta; &radic;(2 ln(1.25/&delta;)) / &epsilon;.', ['ln(125000) &asymp; 11.7361, times 2 = 23.4721, &radic; &asymp; 4.8448.', '0.04 &times; 4.8448 = 0.1938.', eq('0.1938 / 0.5 &asymp; 0.3876')], check=round(0.04 * math.sqrt(2 * math.log(1.25 / 1e-5)) / 0.5, 4))
K.calc('h', 'Exponential mechanism, &epsilon; = 0.05, &Delta;u = 1, scores 410 and 395. Odds of the first over the second? Round to 4 decimals.', '1.455', 'exp(&epsilon; &times; difference / 2).', ['Difference 15.', '0.05 &times; 15 / 2 = 0.375.', eq('e<sup>0.375</sup> &asymp; 1.4550')], check=round(math.exp(0.375), 4))
K.calc('h', 'Membership advantage cap for &epsilon; = 0.5? Round to 4 decimals.', '0.6487', 'e<sup>&epsilon;</sup> &minus; 1.', ['e<sup>0.5</sup> &asymp; 1.6487.', 'Minus 1.', eq('&asymp; 0.6487')], check=round(math.exp(0.5) - 1, 4))
K.calc('h', 'DP-SGD with batch 60 from 600 examples. Sampling rate q?', '0.1', 'B / N.', ['60 / 600.', 'Each example joins a batch with this probability.', eq('0.1')], check=0.1)
K.calc('x', 'Prior belief 50%. Highest posterior after an &epsilon; = 1 release? Round to 4 decimals.', '0.7311', 'e<sup>&epsilon;</sup> / (1 + e<sup>&epsilon;</sup>).', ['Odds can grow by at most e<sup>1</sup> &asymp; 2.7183.', 'Odds 1 become 2.7183.', eq('2.7183 / 3.7183 &asymp; 0.7311')], check=round(math.e / (1 + math.e), 4))
K.calc('x', 'Randomised response where the first coin says truth with t = 0.75. &epsilon;? Round to 4 decimals.', '1.9459', 'ln((t + (1 &minus; t)/2) / ((1 &minus; t)/2)).', ['P(yes | yes) = 0.75 + 0.125 = 0.875.', 'P(yes | no) = 0.125. Ratio 7.', eq('ln 7 &asymp; 1.9459')], check=round(math.log(7), 4))

K.assign('laplace_scale', 'e', 'Laplace noise scale',
         '<p>Write <code>laplace_scale(sensitivity, eps)</code> that returns b = sensitivity / eps rounded to 4 decimals, and raises <code>ValueError</code> when eps is not positive.</p>',
         '''
def laplace_scale(sensitivity, eps):
    # your code here
    pass
''', [('laplace_scale(1, 0.5)', 2.0), ('laplace_scale(1, 0.1)', 10.0), ('laplace_scale(0.04, 0.5)', 0.08), ('laplace_scale(3, 2)', 1.5)],
         '''
def laplace_scale(sensitivity, eps):
    if eps <= 0:
        raise ValueError("epsilon must be positive")
    return round(sensitivity / eps, 4)
''', 'Check eps first, then divide.', '<p>&epsilon; = 0 would mean infinite noise: perfect privacy and no information at all. Real systems refuse it rather than divide by zero.</p>')
K.assign('rr_estimate', 'm', 'Randomised response estimate',
         '<p>answers is a list of True and False from the fair coin randomised response survey. Write <code>rr_estimate(answers)</code> that returns the estimated true rate 2 &times; (share of True) &minus; 0.5, clipped to the range 0 to 1 (post processing is free), rounded to 4 decimals.</p>',
         '''
def rr_estimate(answers):
    # your code here
    pass
''', [('rr_estimate([True, True, False, False, False])', 0.3),
      ('rr_estimate([False, False, False, False])', 0.0),
      ('rr_estimate([True] * 9 + [False])', 1.0),
      ('rr_estimate([True, False])', 0.5)],
         '''
def rr_estimate(answers):
    share = sum(answers) / len(answers)
    p = 2 * share - 0.5
    p = min(1.0, max(0.0, p))
    return round(p, 4)
''', 'sum() counts the True values. Compute the share, apply the formula, then clip with min and max.', '<p>With few answers the raw estimate can fall below 0 or above 1. Clipping after the fact costs no privacy, because it never looks at the data again.</p>')
K.assign('budget_ok', 'h', 'Privacy budget checker',
         '<p>queries is a list of (epsilon, group) pairs. Queries with group None touch everyone and add up. Queries with a group name touch disjoint groups, and all named group queries together cost only their largest epsilon. Write <code>budget_ok(queries, total)</code> that returns the total cost rounded to 4 decimals if it is at most total, or <code>-1.0</code> if it is over the budget.</p>',
         '''
def budget_ok(queries, total):
    # your code here
    pass
''', [('budget_ok([(0.3, None), (0.3, None), (0.3, None)], 1.0)', 0.9),
      ('budget_ok([(0.3, None), (0.3, None), (0.3, None), (0.3, None)], 1.0)', -1.0),
      ('budget_ok([(0.5, "Delhi"), (0.5, "Mumbai"), (0.4, "Pune"), (0.2, None)], 1.0)', 0.7),
      ('budget_ok([], 1.0)', 0.0)],
         '''
def budget_ok(queries, total):
    seq = 0.0
    par = 0.0
    for eps, group in queries:
        if group is None:
            seq += eps
        else:
            par = max(par, eps)
    cost = round(seq + par, 4)
    if cost > total + 1e-9:
        return -1.0
    return cost
''', 'Add the None queries, keep the maximum of the named ones, then compare the sum with the total.', '<p>Real budget managers also record when each query ran and for whom, because a budget is a promise to the people in the data, not just a number in code.</p>')

K.must('Why DP', 'Anonymisation fails: Sweeney 1997 (ZIP, birth date, sex, 87%), AOL 2006, Netflix 2008. Reconstruction (Dinur and Nissim 2003, Census 2010 tests). DP: Dwork, McSherry, Nissim, Smith 2006, Gödel Prize 2017, US Census 2020.')
K.must('Definition', 'P[M(D) &isin; S] &le; e<sup>&epsilon;</sup> P[M(D&prime;) &isin; S] + &delta; for neighbours D, D&prime;. Small &epsilon; strong. &delta; much smaller than 1/n. Posterior from 50% at most e<sup>&epsilon;</sup>/(1 + e<sup>&epsilon;</sup>).')
K.must('Mechanisms', 'Randomised response (Warner 1965): P(yes) = p/2 + 1/4, &epsilon; = ln 3. Laplace b = &Delta;f/&epsilon; (count &Delta; = 1, std &radic;2 b). Gaussian &sigma; = &Delta;<sub>2</sub>&radic;(2 ln(1.25/&delta;))/&epsilon;. Exponential P &prop; e<sup>&epsilon;u/(2&Delta;u)</sup>.')
K.must('Composition', 'Sequential &Sigma;&epsilon;<sub>i</sub>, parallel max, post processing free, group k&epsilon;. Advanced composition grows like &radic;k. Rényi DP (Mironov 2017) and moments accountant for tight budgets.')
K.must('Sensitivity and clipping', 'Count 1, clipped mean (U &minus; L)/n, clipped gradient C. Clipping bounds each person’s influence so finite noise can hide it.')
K.must('DP in ML', 'DP-SGD (Abadi 2016): per example gradients, clip to C, add N(0, &sigma;<sup>2</sup>C<sup>2</sup>), sampling q = B/N, accountant gives (&epsilon;, &delta;). DP-FedAvg (2018) user level. Local DP (RAPPOR, Apple) versus central DP (Census). Adv &le; e<sup>&epsilon;</sup> &minus; 1.')

T = K.topic(
    slug='cy-dp', topic='cy-dp', step=(2, 'Federated learning and privacy', 'cy-a2', 'Training models across many devices and organisations without collecting their data, the attacks on such systems, and differential privacy.', 'Advanced'),
    title='Differential privacy', short='Differential privacy', badge='2.3', minutes=85,
    lead='The maths of privacy for statistics and machine learning: why anonymisation fails, randomised response, the definition with sensitivity and the Laplace mechanism, composition and privacy budgets, the Gaussian and exponential mechanisms, local and central DP, and DP-SGD and DP-FedAvg for training models that do not leak their data.',
    desc='differential privacy, DP, anonymisation, de identification, Sweeney, AOL, Netflix Prize, reconstruction attack, randomised response, Warner, local differential privacy, RAPPOR, Apple, epsilon, delta, neighbouring databases, sensitivity, Laplace mechanism, Gaussian mechanism, exponential mechanism, composition, privacy budget, post processing, group privacy, Renyi differential privacy, moments accountant, clipping, DP-SGD, Abadi, DP-FedAvg, central DP, US Census 2020, membership advantage',
    summary='Why anonymisation fails, randomised response, the DP definition, sensitivity and Laplace noise, composition and budgets, Gaussian and exponential mechanisms, local and central DP, DP-SGD and DP-FedAvg.',
    keywords=['differential privacy', 'epsilon', 'Laplace mechanism', 'Gaussian mechanism', 'randomised response', 'composition', 'privacy budget', 'DP-SGD', 'DP-FedAvg', 'local DP'],
    recap='<p>Bound each person’s influence, add noise sized to that bound, count every query against a budget, and remember that anything computed afterwards stays private.</p>',
    added='2026-11-15')
