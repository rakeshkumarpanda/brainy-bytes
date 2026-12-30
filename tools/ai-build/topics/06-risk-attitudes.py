# Chapter 2.3: attitudes to risk and the St Petersburg paradox. Source: lecture 3 (risk neutral, risk averse and risk
# loving through E[u(X)] against u(E[X]), concave and convex utility, the fair gamble, the certainty equivalent, the
# St Petersburg game with payoff 2^(n-1), log utility giving ln 2 and CE 2, u = x^2 diverging, practice problems 4
# and 5) and lecture 2 (practice problem 6).
from cvkit import Kit, fx, fxs, frac, sqrt, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('attitude', r'''
# Compare E[u(X)] with u(E[X]) and find the certainty equivalent for three utility functions
import math
lottery = [(0, 0.5), (100, 0.5)]
utils = {"linear x": (lambda x: x, lambda y: y),
         "sqrt x":   (math.sqrt, lambda y: y * y),
         "x squared": (lambda x: x * x, math.sqrt)}
mean = sum(p * x for x, p in lottery)
for name, (u, inv) in utils.items():
    eu = sum(p * u(x) for x, p in lottery)
    ce = inv(eu)                          # u(CE) = E[u(X)]
    kind = "neutral" if abs(ce - mean) < 1e-9 else ("averse" if ce < mean else "loving")
    print(f"{name:9}  E[u] = {eu:8.2f}  u(E[X]) = {u(mean):8.2f}  CE = {ce:6.2f}  risk {kind}")
''')

K.code('stpete', r'''
# St Petersburg: first tail on toss n pays 2**(n-1) with probability 1/2**n
import math
for N in (10, 20, 40):
    money = sum(2 ** (n - 1) / 2 ** n for n in range(1, N + 1))
    logu = sum(math.log(2 ** (n - 1)) / 2 ** n for n in range(1, N + 1))
    print(f"N = {N:2}: expected money {money:5.1f}   expected log utility {logu:.6f}")
print("ln 2 =", round(math.log(2), 6), " so the certainty equivalent is e**ln2 =", round(math.exp(math.log(2)), 6))
''')

K.lesson('attitudes', 'Three attitudes to risk', f'''
<h3>Fifty for certain, or the coin</h3>
<p>Somebody puts a 50 euro note on the table. &ldquo;You can take it. Or we&rsquo;ll toss a coin. Heads, you get 100. Tails, nothing.&rdquo; Ask this at the next family party. Most people reach for the note, and quickly. A few laugh and say &ldquo;coin&rdquo;. And hardly anybody says what ought to follow from the calculation: &ldquo;I don&rsquo;t mind, on average it&rsquo;s the same.&rdquo;</p>
<p>Nobody has miscalculated. They have different curves in their heads.</p>
{fxs(
    fx('Risk neutral', 'E[ <i>u</i>(<i>X</i>) ] = <i>u</i>( E[<i>X</i>] )', 'u is linear, u(x) = ax + b. Only expected money matters.', key=True),
    fx('Risk averse', 'E[ <i>u</i>(<i>X</i>) ] ≤ <i>u</i>( E[<i>X</i>] )', 'u is concave (u″ &lt; 0), for example ln x or √x. The sure amount is preferred.', key=True),
    fx('Risk loving', 'E[ <i>u</i>(<i>X</i>) ] ≥ <i>u</i>( E[<i>X</i>] )', 'u is convex (u″ &gt; 0), for example x². The gamble is preferred.', key=True))}
<p>Think of eating pancakes. The first one is wonderful. The second is good. The fifth one goes down with some difficulty. If you have five already, a sixth is worth almost nothing to you. If you have none, a single one is worth a lot. For most people it is the same with money. The first 50 euros buy food, the next 50 a better sweater. So the way from 0 to 50 is a big step up, and the way from 50 to 100 a smaller one. Whoever draws this gets a line that climbs more and more slowly. It is called concave.</p>
<p>With such a line the coin is a bad bargain. You are holding the 50. With heads you win the smaller step. With tails you lose the big one. The same number of euros, but not the same amount of happiness. Such a person is called risk averse.</p>
<p>If the line is straight, both steps are equally big, and you really do not mind. That is risk neutral. And if the line climbs more and more steeply, the second 50 are worth more than the first, and the coin is attractive. That is risk loving. This also exists. Whoever is 100 euros short for the last train home tonight, and has 50 in their pocket, cannot do anything with 50.</p>
{viz('risk')}
<p>In the animation you can see it as geometry. The curve says how much money is worth. The straight line joins the two results of the coin. At the average, one looks up twice: to the straight line, that is what the coin is worth, and to the curve, that is what the certain amount is worth. If the straight line is below the curve, the certain one wins. Change between the four tips, and look each time only at which of the two is on top.</p>
<h3>Money that one does not have to win</h3>
{steps('The fair gamble from lecture 3', [
    'Pay 1 to enter. Win 2 with probability 0.5, or nothing.',
    'Net outcomes: +1 with 0.5 and −1 with 0.5, so expected money is 0.',
    'Not playing gives 0 for sure, also expected money 0.',
    eq('Play when 0.5 u(1) + 0.5 u(−1) &gt; u(0)'),
    'A risk averse agent refuses, a risk neutral one is indifferent, and a risk lover plays.'])}
<p>The fair game costs one and pays two or nothing. On average nothing happens. The cautious one says no, because losing one hurts more than winning one pleases. That is not cowardice. Behind it there is the simple observation that one can always do more with the first euro than with the next.</p>
{steps('Practice problem 5: u = x², 0 or 10 with 0.5 each', [
    'E[X] = 5, so u(E[X]) = 25.',
    'E[u(X)] = 0.5 × 0 + 0.5 × 100 = 50.',
    eq('50 &gt; 25, so this agent is risk loving')])}
<p>With u = x² it is the other way round, and one can see it from the numbers: 50 for the coin, 25 for the certain 5. The order of calculation is the same every time. Once value and then average, once average and then value. Then compare the two. Whoever can do this can do every task in this lesson.</p>
''', kw=['risk averse', 'risk neutral', 'risk loving', 'concave', 'convex', 'Jensen', 'fair gamble'])

K.lesson('ce', 'The certainty equivalent', f'''
<h3>At what price would you sell it</h3>
<p>Your aunt gives you a ticket for your birthday. A coin will be tossed for it: 100 euros or nothing. Before it is tossed, a friend asks: &ldquo;Will you sell it to me?&rdquo; For 60, immediately. For 5, certainly not. Somewhere in between there is a price at which you really do not know. This price is the certainty equivalent.</p>
{fxs(
    fx('Certainty equivalent', '<i>u</i>(CE) = E[ <i>u</i>(<i>X</i>) ] &nbsp; ⟹ &nbsp; CE = <i>u</i><sup>−1</sup>( E[<i>u</i>(<i>X</i>)] )', 'The sure amount you value exactly as much as the lottery.', key=True),
    fx('Risk premium', 'RP = E[<i>X</i>] − CE', 'What you would give up in expectation to remove the risk. Positive for a risk averse agent.'),
    fx('Ordering', 'averse: CE ≤ E[X], &nbsp; neutral: CE = E[X], &nbsp; loving: CE ≥ E[X]', ''))}
<p>It is a very practical number, because it turns something uncertain into something that one can compare with everything else. Any gamble, however complicated, becomes an amount of euros. And the difference between the average and this price is called the risk premium. If the ticket is worth 50 on average and you give it away for 35, you are paying 15 for being able to sleep tonight.</p>
{steps('Practice problem 4: √x, 100 with 0.2 against 30 for sure', [
    'EU(A) = 0.2 × √100 + 0.8 × √0 = 0.2 × 10 = 2.',
    'EU(B) = √30 = 5.477. Choose B.',
    'Certainty equivalent of A: √CE = 2, so CE = 4.',
    eq('E[A] = 20 but CE(A) = 4, a risk premium of 16')])}
<p>The way to it always goes through the utility. First work out what the gamble is worth, in utility. Here 2. Then ask: which certain amount has just as much utility? The square root of which number is 2? 4. So this gamble with an average of 20 is only worth 4 euros to this person. That is a hefty discount. The reason is that in four cases out of five they go home with nothing.</p>
{code('attitude')}
<p>The program does this for three people with the same coin. For the first the ticket is worth 50, for the second 25, for the third 70.71. <code>inv</code> is the way back, from the utility to the money. With the square root the way back is squaring.</p>
{table(['Utility', 'u″', 'Attitude', 'CE of 0 or 100 at 50/50'], [
    ['x', '0', 'Neutral', '50'], ['√x', '−¼ x<sup>−3/2</sup> &lt; 0', 'Averse', '25'], ['ln(1 + x)', '−1 ÷ (1 + x)² &lt; 0', 'Averse', '9.05'], ['x²', '2 &gt; 0', 'Loving', '70.71']])}
<p>With the logarithm it is only 9.05. That is a very cautious person. The table also shows how one recognises the attitude without drawing: with the second derivative. If it is negative, the curve bends downwards, and the person is cautious.</p>
<h3>Why insurance companies exist</h3>
{scene('insurance', '<p>A home worth 100 lakh has a 1% chance of being destroyed. Expected loss is 1 lakh. A risk averse owner with u = ln(wealth) would pay a premium above 1 lakh to remove the risk, and the insurer, being close to risk neutral across many homes, is happy to sell at that price. The gap between the two is the risk premium, and it is why insurance exists.</p>')}
<p>At first sight an insurance is a bad deal. On average one pays in more than one gets out, otherwise the company would be bankrupt. And yet both sides are better off, and nobody has been cheated. For the owner of the house, losing it would be the end of everything. For the company it is one of ten thousand houses. About a hundred burn down every year, sometimes ninety, sometimes a hundred and ten. It can plan with that. The risk moves from somebody who can hardly bear it to somebody who hardly feels it. Whatever the two agree on between 1 lakh and the pain threshold of the owner is good for both.</p>
<p>From this also follows what one should not insure. A telephone for 100 euros, if you could simply buy a new one. There you pay the premium, but you do not buy any peace with it, because the damage would not have thrown you.</p>
''', kw=['certainty equivalent', 'risk premium', 'insurance', 'inverse utility', 'practice problem 4'])

K.lesson('stpete', 'The St Petersburg paradox', f'''
<h3>A game that is worth infinitely much</h3>
<p>Here is a game. A coin is tossed until tails comes up for the first time. If this happens at the first toss, you get 1 euro. At the second 2, at the third 4, at the fourth 8. It doubles each time. What would you pay to be allowed to play?</p>
<p>Think of a number before you read on. Most people say something between 3 and 20.</p>
{fxs(
    fx('Expected money', 'E[<i>X</i>] = ∑<sub><i>n</i>=1</sub><sup>∞</sup> ' + frac('1', '2<sup><i>n</i></sup>') + ' · 2<sup><i>n</i>−1</sup> = ∑ ' + frac('1', '2') + ' = ∞', 'Every toss adds exactly one half to the sum, forever.', key=True),
    fx('Expected log utility', 'E[ln <i>X</i>] = ∑ ' + frac('(<i>n</i> − 1) ln 2', '2<sup><i>n</i></sup>') + ' = ln 2', 'Since ∑ (n − 1) ÷ 2ⁿ = 1. Finite.', key=True),
    fx('Its certainty equivalent', 'CE = e<sup>ln 2</sup> = 2', 'A log utility agent would pay only about 2.'))}
<p>Now calculate the average. With a half you get 1, that adds half a euro. With a quarter you get 2, that adds half a euro. With an eighth you get 4, half a euro again. Each line brings another half, and there are infinitely many lines. The average is infinite. If one were only to go by the average amount of money, one would have to sell the house for a single game.</p>
<p>And that is nonsense, everybody feels that. In half of all games you go home with 1 euro. This is called the St Petersburg paradox, for the solution appeared in the journal of the academy there in 1738.</p>
{viz('stpete')}
<p>In the animation you can see the halves. With the money itself every bar is equally high, and the sum climbs like a staircase. Then switch to the logarithm. The bars shrink so quickly that hardly anything is added after the tenth.</p>
<h3>The solution</h3>
<p>Daniel Bernoulli said: it is not the money that has to be averaged but what it means to somebody. A million is wonderful. Two million are not twice as wonderful. If each doubling only adds the same small bit, then the enormous wins at the back count for very little, for they are extremely rare as well.</p>
{steps('Why Σ (n − 1) ÷ 2ⁿ = 1', [
    'Write S = Σ<sub>n≥1</sub> (n − 1) ÷ 2ⁿ = 0/2 + 1/4 + 2/8 + 3/16 + …',
    'Put m = n − 1: S = Σ<sub>m≥0</sub> m ÷ 2<sup>m+1</sup> = ½ Σ m ÷ 2<sup>m</sup>.',
    'The known sum Σ m xᵐ = x ÷ (1 − x)² gives Σ m ÷ 2ᵐ = ½ ÷ ¼ = 2.',
    eq('S = ½ × 2 = 1, so E[ln X] = ln 2')])}
{code('stpete')}
<p>The program shows both side by side. The average money climbs from 5 to 10 to 20 the longer one lets the game go on, and never stops. The average logarithm is 0.693147 already after 40 tosses and does not move any more. Translated back into money that is 2 euros. A person with this curve would pay two euros for the game, and one knows immediately: yes, more or less.</p>
{note('Concavity is what tames the paradox. With the convex u = x² the terms are 2ⁿ⁻² and the sum still diverges. Even √x converges, to about 1.707, which gives a certainty equivalent near 2.91.', 'exam')}
<p>The exam note warns against a hasty conclusion. It is not just any curve that helps. It has to bend downwards. With x² it even becomes worse.</p>
{deep('Bounded utility and the real resolution', '<p>Menger showed in 1934 that for any unbounded utility you can design a super St Petersburg game whose payoffs grow fast enough to make expected utility infinite again. With log utility, pay e<sup>2ⁿ</sup> instead of 2ⁿ. A fully safe theory needs bounded utility. In practice the bank cannot pay more than it owns: with a cap of about 10¹² the expected money is only about 20.</p>')}
<p>The box finds a hole in Bernoulli&rsquo;s solution. If the payments grow even faster, the same problem comes back with the logarithm. And then it mentions the answer that a shopkeeper would have given straight away: nobody can pay out that much. If the bank only owns a thousand billion, the whole wonderful game is worth about 20 euros. In reality there is always an end to the staircase.</p>
<h3>The curve is not the whole person</h3>
<p>It is tempting to give everybody a stamp now: he is cautious, she is a gambler. But look at the same person in a week. On Monday they take out insurance for their household. On Wednesday they buy a lottery ticket. The first is only sensible for somebody whose curve bends downwards, the second only for somebody whose curve bends upwards. Both of these within three days, and nobody finds it strange.</p>
<p>There are several explanations. With the ticket one does not only buy a chance but also three days of imagining things, and that is worth something. Very small probabilities seem bigger to us than they are, both for the burning house and for the big prize. And it matters a great deal whether something is seen as a loss or as a win. So the curve is a tool. It says: &ldquo;If somebody values money in this way and is consistent, they will do this.&rdquo; It does not claim that people are always consistent.</p>
<p>For practical use it is enough to remember one thing. Ask first how big the bet is in proportion to what somebody owns. With small amounts nearly every curve looks straight, just as the earth looks flat in one&rsquo;s own garden. So with small things one may simply go by the average, and one should. Whoever refuses a favourable bet for two euros because they are &ldquo;cautious&rdquo; is giving money away. Whoever goes by the average with their house is reckless.</p>
{ladder(
    '<p>Most people would take a sure 50 over a coin toss for 100 or nothing. Extra money feels less important the more you have, and that makes people careful with risk.</p>',
    '<p>Concave u means risk averse (E[u] ≤ u(E[X]), CE ≤ E[X]), linear means neutral, convex means loving. CE = u⁻¹(E[u]). St Petersburg has infinite expected money, but log utility gives E = ln 2 and CE = 2.</p>',
    '<p>The Arrow Pratt coefficient −u″(x) ÷ u′(x) measures absolute risk aversion. For a small gamble with variance σ², the risk premium is about ½ σ² times this coefficient. CRRA utilities x<sup>1−γ</sup> ÷ (1 − γ) give constant relative risk aversion γ, with ln x at γ = 1.</p>',
    '<p>Rabin\'s calibration theorem (2000) shows that turning down small fair gambles at all wealth levels implies absurd aversion to large ones under expected utility, which supports reference dependent models. In reinforcement learning, exponential utility gives risk sensitive control and entropic risk measures.</p>')}
''', kw=['St Petersburg paradox', 'Bernoulli', 'log utility', 'infinite expectation', 'bounded utility', 'Menger', 'Arrow Pratt'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('a farmer choosing a crop', '<p>A safe crop always earns 25. A risky crop earns 100 in a good year and 0 in a bad one, each with probability 0.5. Expected money favours the risky crop (50), but a farmer whose family must eat every year may prefer the safe one. How much safety is worth is the risk premium.</p>')}
{steps('Work it out: certainty equivalent with u(x) = √x', ['Expected utility of the risky crop: 0.5 × 10 + 0.5 × 0 = 5.', 'Certainty equivalent: the sure amount with √CE = 5, so CE = 25.', 'Risk premium = expected money − CE = 50 − 25 = 25.', eq('This farmer is just indifferent between the safe crop (25) and the risky one')])}
<p>For this farmer the risky field is worth just as much as the safe one, although it brings twice as much on average. If somebody offered an insurance against bad years for a fair price, the farmer would sow the risky one straight away. In many countries that is exactly what happens, and more is harvested because of it. Security does not only make people calm. It makes them able to try something out.</p>
<h3>A second example: the sealed crate in Kirkwall</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>When their great-uncle&rsquo;s house in Kirkwall is cleared, Morag and her brother Ewan find a crate with a ship&rsquo;s instrument in it, brass, heavy, in a box with a velvet lining. A dealer looks at it for a long time. &ldquo;I&rsquo;ll give you 2,000 for it. In cash, today.&rdquo; Then he adds, because he is an honest man: &ldquo;If it&rsquo;s an original, you&rsquo;ll get 9,000 at the auction. If it&rsquo;s a later copy, 500.&rdquo;</p>
<p>A woman from the museum thinks the chance of its being an original is four in ten. She cannot say more without having it taken apart. Ewan calculates on the back of an envelope. 0.4 times 9,000 is 3,600. 0.6 times 500 is 300. 3,900 on average. &ldquo;That&rsquo;s almost double! We&rsquo;ll go to the auction.&rdquo; &ldquo;You would,&rdquo; says Morag.</p>
<p>Morag&rsquo;s roof is leaking. She has an offer for the repair, 1,300. Half of the 2,000 plus a bit from her savings, and it would be done before the autumn storms. If they go to the auction and it is a copy, she gets 250. &ldquo;In six cases out of ten I&rsquo;ve got a bucket in my bedroom,&rdquo; she says. Ewan has a job at the ferry and nothing that leaks. For him it would be annoying, no more than that.</p>
<p>They argue a little. Ewan thinks she is timid. Morag thinks he is reckless. Then their mother, who has been drinking her tea so far, says: &ldquo;Why do you both have to do the same thing?&rdquo;</p>
<p>Ewan understands first. &ldquo;I could buy your half from you.&rdquo; &ldquo;For 1,000,&rdquo; says Morag, &ldquo;that&rsquo;s what I&rsquo;d get from the dealer.&rdquo; Ewan shakes his head. &ldquo;That wouldn&rsquo;t be fair. On average it&rsquo;s worth 1,950.&rdquo; &ldquo;But not to me,&rdquo; says Morag. She thinks about it. For 1,300 she would hesitate. For less she would rather take part. For more she would be glad. They agree on 1,400. That is more than she would have got from the dealer, and it is less than what it is worth to him on average. Nothing has been added to the world by this, the crate is the same crate as before. And yet both are more satisfied.</p>
<p>In September the instrument is taken apart. A copy, well made, about fifty years younger than it pretends to be. Ewan gets 500. He has spent 1,400. &ldquo;I&rsquo;m sorry,&rdquo; says Morag. It is dry in her bedroom. &ldquo;Don&rsquo;t be,&rdquo; says Ewan. &ldquo;If you find another crate like that, I&rsquo;ll buy your half again.&rdquo; After a moment he adds: &ldquo;But not if there are ten thousand in it. Then I&rsquo;d need somebody.&rdquo;</p>
<h3>How cautious, and how one makes machines cautious</h3>
{deep('the analysis', '<p>Jensen’s inequality says that for a concave u, E[u(X)] ≤ u(E[X]), so a risk averse person always values a gamble below its expected money. The Arrow and Pratt measure r(x) = −u″(x) ÷ u′(x) gives the strength of risk aversion at wealth x. For u = √x, r(x) = 1 ÷ (2x): risk aversion falls as wealth grows, matching everyday experience.</p>')}
{deep('the research view', '<p>Risk sensitive reinforcement learning replaces expected return with measures such as conditional value at risk, the average of the worst α percent of outcomes, to build safer agents for finance, robotics and medicine. The Kelly criterion, which bets to maximise expected log wealth, is the log utility case.</p>')}
<p>Ewan&rsquo;s last sentence is what the box means by a risk aversion that depends on wealth. The same person is relaxed about 500 euros and careful about 50,000. And the second box is about machines. A program that only makes the average as big as possible behaves like somebody with a straight line: it will accept a small chance of a catastrophe if the rest pays for it. For a computer game that is fine. For a car it is not. So one lets it look at the worst five per cent of all cases and makes those better.</p>
{note('A risk averse person may still gamble. They need the gamble to pay enough more than the sure amount, the risk premium.', 'warn')}
<h3>Many small risks instead of one big one</h3>
<p>There is a way of becoming calmer without paying anything for it. Imagine two farmers. Each has a field, and in one year out of two the harvest fails, in one village because of hail, in the other because of drought, independently of each other. If each stands alone, they have 100 or nothing. Now they agree to share. Then both fail in one year out of four, both succeed in one out of four, and in half of the years each gets 50. The average has remained the same, 50. But &ldquo;nothing&rdquo; has become only half as frequent.</p>
<p>With ten farmers it becomes rare, with a hundred practically impossible. This is the whole secret of insurance companies, and also the reason why one is advised not to put all one&rsquo;s savings into a single company. But the word &ldquo;independently&rdquo; carries the whole thing. If the same hailstorm hits all ten villages, sharing does not help. In a real crisis one notices that many things that looked independent were attached to the same rope. So with every distribution of risks ask: what would have to happen for everything to go wrong at the same time?</p>
<h3>A wrong belief: cautious people cannot do arithmetic</h3>
<p>Morag has calculated just as correctly as Ewan. She knew the 3,900. She also knew something that was not on his envelope, namely what 250 would have meant to her. The average tells one what remains after very many crates. But she only had one. The next time you think somebody is too timid, first ask what the bad outcome would mean for them, before you explain averages to them.</p>
<p>The reverse is just as wrong, by the way. &ldquo;I never take a risk&rdquo; cannot be done. Whoever leaves all their money under the mattress has taken the risk that it will buy less every year.</p>
<h3>What you should take with you</h3>
<p>Whether somebody likes risk is hidden in the shape of their utility curve. If it bends downwards, they are cautious, if it is straight they do not mind, if it bends upwards they like to gamble. The certainty equivalent is the certain amount that one likes just as much as the gamble. The risk premium is what one gives up for peace. Insurance works because one and the same risk weighs differently on different people. And a game with an infinitely high average may be worth two euros.</p>
<p>Something for today: imagine a ticket with a fair coin for 100 euros and write down the lowest price at which you would sell it. Then do the same for 10,000 euros. Compare the two as a share of the average. For most people the second share is clearly smaller.</p>
''', kw=['certainty equivalent', 'risk premium', 'Jensen inequality', 'Arrow-Pratt', 'CVaR'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A concave utility function means the agent is', ['Risk loving', 'Risk neutral', 'Risk averse', 'Irrational'], 2,
       'u″ < 0.', 'The chord lies below the curve, so E[u] ≤ u(E[X]).')
K.quiz('e', 'Which utility is risk loving?', ['ln x', '√x', 'x', 'x²'], 3,
       'Convex.', 'x² has u″ = 2 > 0.')
K.quiz('e', 'The certainty equivalent satisfies', ['CE = E[X]', 'u(CE) = E[u(X)]', 'CE = E[u(X)]', 'u(CE) = u(E[X])'], 1,
       'Same utility as the lottery.', 'CE is the sure amount whose utility equals the lottery\'s expected utility.')
K.quiz('e', 'Expected money in the St Petersburg game is', ['2', 'ln 2', '1', 'Infinite'], 3,
       'Each term is ½.', 'Σ ½ over all n diverges.')
K.quiz('m', 'For a risk averse agent', ['CE > E[X]', 'CE = E[X]', 'CE ≤ E[X]', 'CE is negative'], 2,
       'The risk premium is positive.', 'Risk aversion means the gamble is worth less than its mean in sure money.')
K.quiz('m', 'Practice problem 4 (√x, 100 with 0.2 against 30 sure): the agent chooses', ['The lottery', 'The sure 30', 'Indifferent', 'Cannot tell'], 1,
       '2 against 5.48.', 'EU(lottery) = 2 < √30 ≈ 5.477.')
K.quiz('m', 'With u = ln x, the St Petersburg certainty equivalent is', ['ln 2', '2', 'e', 'Infinite'], 1,
       'CE = e^E[ln X].', 'E[ln X] = ln 2, so CE = 2.')
K.quiz('m', 'A risk neutral agent has utility', ['ln x', 'ax + b with a > 0', 'x²', '√x'], 1,
       'Linear.', 'Linear utility gives E[u(X)] = u(E[X]).')
K.quiz('h', 'With u = x² the St Petersburg expected utility', ['Converges to 2', 'Converges to ln 2', 'Diverges', 'Is negative'], 2,
       'Terms 2^(n−2).', 'The terms grow, so the sum is infinite. Concavity, not just any utility, solves the paradox.')
K.quiz('h', 'The risk premium of a lottery is', ['E[u(X)] − u(E[X])', 'E[X] − CE', 'CE − E[X]', 'Var(X)'], 1,
       'Mean minus certainty equivalent.', 'It is the expected money you give up to remove the risk.')
K.quiz('x', 'The Arrow Pratt coefficient of absolute risk aversion for u = 1 − e^(−αx) is', ['α', '1/α', 'αx', 'e^(−αx)'], 0,
       '−u″/u′.', 'u′ = α e^(−αx), u″ = −α² e^(−αx), so −u″/u′ = α, constant in wealth.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Practice problem 5: u = x², outcomes 0 and 10 at 0.5 each. What is u(E[X])?', '25', 'E[X] first.',
       ['E[X] = 0.5 × 0 + 0.5 × 10 = 5.', 'u(5) = 5².', eq('u(E[X]) = 25')], check=25)
K.calc('e', 'Same problem: what is E[u(X)]?', '50', 'Square first, then average.',
       ['u(0) = 0, u(10) = 100.', '0.5 × 0 + 0.5 × 100.', eq('E[u(X)] = 50 &gt; 25, risk loving')], check=50)
K.calc('e', 'Practice problem 4: √x, 100 with 0.2 and 0 otherwise. What is EU?', '2', 'Only the 100 counts.',
       ['√100 = 10, √0 = 0.', '0.2 × 10 + 0.8 × 0.', eq('EU = 2')], check=2)
K.calc('m', 'Same lottery: what is its certainty equivalent?', '4', 'Solve √CE = 2.',
       ['u(CE) = EU = 2.', '√CE = 2.', eq('CE = 4')], check=4)
K.calc('m', 'u = √x, outcomes 0 and 100 at 0.5 each. What is the risk premium?', '25', 'E[X] − CE.',
       ['E[X] = 50.', 'EU = 0.5 × 10 = 5, so CE = 5² = 25.', eq('RP = 50 − 25 = 25')], check=25)
K.calc('m', 'u = x², outcomes 0 and 100 at 0.5 each. What is CE? Two decimals.', '70.71', 'CE = √E[u].',
       ['EU = 0.5 × 10,000 = 5,000.', 'CE = √5,000.', eq('CE = 70.71 &gt; 50, risk loving')], check=5000 ** 0.5, tol=0.005)
K.calc('m', 'St Petersburg: what is the expected money from the first 12 tosses only?', '6', 'Each toss adds ½.',
       ['Term n is (1 ÷ 2ⁿ) × 2<sup>n−1</sup> = ½.', 'Twelve terms.', eq('12 × ½ = 6')], check=6)
K.calc('h', 'St Petersburg with u = ln x: what is E[u] to four decimals?', '0.6931', 'ln 2.',
       ['u(2<sup>n−1</sup>) = (n − 1) ln 2.', 'E[u] = ln 2 × Σ (n − 1) ÷ 2ⁿ = ln 2 × 1.', eq('E[u] = ln 2 = 0.6931')], check=0.6931471805599453, tol=0.00005)
K.calc('h', 'St Petersburg with the bank capped: payoffs stop growing after toss 30 (every n ≥ 30 pays 2²⁹). What is the expected money? Two decimals.', '15.5', 'Terms up to 29 give ½ each. The tail pays 2²⁹ with probability 2⁻²⁹.',
       ['Tosses 1 to 29: 29 × ½ = 14.5.', 'P(first tail at 30 or later) = 2<sup>−29</sup>, and the prize is capped at 2²⁹.', 'Tail contribution: 2<sup>−29</sup> × 2<sup>29</sup> = 1.', eq('E[X] = 14.5 + 1 = 15.5')], check=15.5)
K.calc('h', 'Fair gamble from lecture 3 with u(x) = 1 − e^(−x): is it accepted? Give 0.5u(1) + 0.5u(−1) − u(0) to four decimals.', '-0.5431', 'Compute each utility.',
       ['u(1) = 1 − e<sup>−1</sup> = 0.6321.', 'u(−1) = 1 − e = −1.7183.', 'u(0) = 0.', eq('0.5 × 0.6321 + 0.5 × (−1.7183) = −0.5431 &lt; 0, refuse')], check=0.5 * (1 - 2.718281828459045 ** -1) + 0.5 * (1 - 2.718281828459045), tol=0.00005)
K.calc('x', 'Wealth 100, u = ln w, a 50/50 gamble of +h or −h with h = 10. What is the risk premium? Three decimals.', '0.501', 'CE of final wealth = exp(E[ln w]).',
       ['E[ln w] = 0.5 ln 110 + 0.5 ln 90 = ln √(9,900).', 'CE of wealth = √9,900 = 99.499.', 'Risk premium = 100 − 99.499.', eq('RP = 0.501'), 'Arrow Pratt predicts ½ σ² × (1/w) = ½ × 100 × 0.01 = 0.5, very close.'], check=100 - 9900 ** 0.5, tol=0.0005)

# ---------------------------------------------------------------- assignments
K.assign('attitude', 'e', 'Classify a risk attitude',
         '<p>Write <code>attitude(lot, u)</code>. Compute E[u(X)] and u(E[X]) for the lottery (pairs of outcome and probability). Return "averse" if E[u] is smaller by more than 1e-9, "loving" if larger by more than 1e-9, and "neutral" otherwise.</p>',
         '''
def attitude(lot, u):
    # your code here
    pass
''', [("attitude([(0, 0.5), (10, 0.5)], lambda x: x * x)", 'loving'), ("attitude([(0, 0.5), (100, 0.5)], lambda x: x ** 0.5)", 'averse'),
      ("attitude([(0, 0.5), (100, 0.5)], lambda x: 3 * x + 1)", 'neutral')],
         '''
def attitude(lot, u):
    eu = sum(p * u(x) for x, p in lot)
    ue = u(sum(p * x for x, p in lot))
    if eu < ue - 1e-9:
        return "averse"
    if eu > ue + 1e-9:
        return "loving"
    return "neutral"
''', 'Compute both numbers and compare with a small tolerance.', '<p>The first test is practice problem 5 from lecture 3.</p>')
K.assign('ce', 'm', 'Certainty equivalent by bisection',
         '<p>Write <code>certainty_equivalent(lot, u)</code> for an increasing u. Find CE with u(CE) = E[u(X)] by bisection between the smallest and largest outcome, and return it rounded to 2 decimals.</p>',
         '''
def certainty_equivalent(lot, u):
    # your code here
    pass
''', [("certainty_equivalent([(100, 0.2), (0, 0.8)], lambda x: x ** 0.5)", 4.0), ("certainty_equivalent([(0, 0.5), (100, 0.5)], lambda x: x * x)", 70.71),
      ("certainty_equivalent([(20, 0.5), (60, 0.5)], lambda x: x)", 40.0)],
         '''
def certainty_equivalent(lot, u):
    target = sum(p * u(x) for x, p in lot)
    lo = min(x for x, _ in lot)
    hi = max(x for x, _ in lot)
    for _ in range(100):
        mid = (lo + hi) / 2
        if u(mid) < target:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 2)
''', 'Keep halving the interval: if u(mid) is below the target, the answer is to the right.', '<p>The first test is practice problem 4: the lottery is worth only 4 in sure money.</p>')

K.must('Three attitudes', 'Concave u (ln, √): averse, E[u] ≤ u(E[X]). Linear: neutral. Convex (x²): loving. Jensen with the chord picture.')
K.must('Certainty equivalent', 'u(CE) = E[u(X)]. Risk premium = E[X] − CE. √x with 100 at 0.2: EU = 2, CE = 4, sure 30 wins.')
K.must('Fair gamble', '+1 or −1 at 50/50 has mean 0. Play when 0.5u(1) + 0.5u(−1) > u(0). Averse agents refuse.')
K.must('St Petersburg', 'Pays 2ⁿ⁻¹ w.p. 1/2ⁿ. E[X] = Σ ½ = ∞. Log utility: E = ln 2, CE = 2. x² still diverges.')
K.must('Practice 5', 'u = x², 0 or 10: E[X] = 5, u(E[X]) = 25, E[u] = 50, so risk loving.')

T = K.topic(
    slug='risk-attitudes', topic='risk-attitudes', step=(2, 'Choice under risk', 'aai-risk', 'Choose when outcomes are uncertain: lotteries, CDFs, expected utility, compound lotteries and attitudes to risk.', 'College'),
    title='Risk attitudes and the St Petersburg paradox', short='Risk attitudes', badge='2.3', minutes=45,
    lead='See how the curve of a utility function makes someone careful, neutral or bold with risk, price any gamble in sure money, and resolve the St Petersburg paradox.',
    desc='Risk neutral, averse and loving utility through Jensen\'s inequality, the fair gamble, certainty equivalents and risk premiums, practice problems 4 and 5, the St Petersburg game with infinite expected money, log utility giving ln 2 and a certainty equivalent of 2, and why convex utility does not help.',
    summary='Risk attitudes from concavity, certainty equivalent and risk premium, and the St Petersburg paradox with its log utility resolution.',
    keywords=['risk aversion', 'certainty equivalent', 'risk premium', 'St Petersburg paradox', 'log utility', 'concave utility', 'Jensen inequality'],
    recap='<p>Concave utility makes a gamble worth less than its average. The certainty equivalent prices any lottery in sure money, and log utility turns the infinite St Petersburg game into one worth about 2.</p>')
