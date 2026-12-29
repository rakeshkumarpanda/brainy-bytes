# Chapter 2.2: expected utility and compound lotteries. Source: lecture 2 (expected payoff discrete and continuous,
# expected payoff against expected outcome, the R&D compound lottery with success 0.625 and market 0.9 or 0.5,
# reduction to 10 with 0.75 against 0.5, optimistic and pessimistic comparison, the reversal u(B) = -1 to -8 with
# EU 6.5 against 5 then 4.75 against 5, positive affine transformations, practice problems 5, 6 and 9, present value)
# and lecture 3 (sections 21 and 22, the rational choice rule under uncertainty).
from cvkit import Kit, fx, fxs, frac, sqrt, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('reduce', r'''
# Reduce the R&D compound lottery: multiply along each path, add the paths with the same payoff
tree = {"G": [(0.625, [(0.9, 10), (0.1, 0)]),      # success, then market good or bad
              (0.375, [(0.5, 10), (0.5, 0)])],     # failure, then market good or bad
        "S": [(1.0,   [(0.5, 10), (0.5, 0)])]}     # no research: only the market

for action, branches in tree.items():
    simple = {}
    for p1, leaves in branches:
        for p2, pay in leaves:
            simple[pay] = simple.get(pay, 0) + p1 * p2
    eu = sum(p * pay for pay, p in simple.items())
    print(action, {k: round(v, 4) for k, v in simple.items()}, " EU =", round(eu, 3))
''')

K.code('affine', r'''
# Same ranking C > A > D > B, two utility scales, opposite choices
def eu(u, lottery):
    return sum(p * u[x] for x, p in lottery)

G = [("A", 0.75), ("B", 0.25)]
S = [("C", 0.5), ("D", 0.5)]
u1 = {"A": 9, "B": -1, "C": 10, "D": 0}
u2 = {"A": 9, "B": -8, "C": 10, "D": 0}
v = {x: 2 * t + 3 for x, t in u1.items()}            # a positive affine copy of u1

for name, u in [("u", u1), ("u'", u2), ("2u + 3", v)]:
    g, s = eu(u, G), eu(u, S)
    print(f"{name:7} EU(G) = {g:6.2f}  EU(S) = {s:6.2f}  choose {'G' if g > s else 'S'}")
''')

K.lesson('eu', 'Expected utility', f'''
<h3>Adding up what might happen</h3>
<p>You are standing in front of the door and looking at the sky. Take the umbrella or leave it? If you take it, you carry something around all day, that is a small annoyance for certain. If you leave it, either everything is fine or you are soaked. You cannot compare the two choices line by line, for one of them has two lines and the other one.</p>
<p>What people do then in their heads, without noticing it, is roughly this: &ldquo;Getting soaked would be really unpleasant. But it&rsquo;s rather improbable today. So it doesn&rsquo;t weigh much.&rdquo; They multiply. They multiply how bad something is by how probable it is, and then they add it up. That is precisely the expected utility.</p>
{fxs(
    fx('Expected utility, discrete', '<i>EU</i>(<i>a</i>) = ∑<sub><i>i</i></sub> <i>P</i>( <i>x</i><sub><i>i</i></sub> | <i>a</i> ) <i>u</i>( <i>x</i><sub><i>i</i></sub> )', 'Probability times utility, summed over outcomes.', key=True),
    fx('Expected utility, continuous', '<i>EU</i>(<i>a</i>) = ∫ <i>u</i>(<i>x</i>) d<i>F</i><sub><i>a</i></sub>(<i>x</i>) = ∫ <i>u</i>(<i>x</i>) <i>f</i><sub><i>a</i></sub>(<i>x</i>) d<i>x</i>', 'The second form needs a density.'),
    fx('Rational choice under risk', '<i>a</i>* ∈ arg max<sub><i>a</i></sub> E[ <i>u</i>(<i>X</i>) | <i>a</i> ]', 'Maximize expected utility, not expected money.', key=True))}
<p>In words: for each thing that can happen, take the number on its tin, multiply it by its probability, and add all this together. This gives one number for the whole action. Then it goes on as before. The biggest number wins.</p>
<p>Let us do it for the umbrella. Say that walking dry without an umbrella is worth 10 to you, dry with an umbrella 8, and soaked 0. If it rains with 10 per cent, leaving it is worth 0.9 × 10 + 0.1 × 0 = 9. That is more than 8, so leave it. If it rains with 40 per cent, it is 6. Then take it. The sky has decided, but your numbers have told it how.</p>
<p>The second formula is the same with an integral. One needs it if there are not two or three outcomes but a whole range, like all the possible amounts of a harvest. An integral is only a sum with very many very small parts.</p>
<h3>Money is not the number on the tin</h3>
<p>One thing goes wrong again and again, and that is why the lecturer pointed it out twice. One must multiply the probability by the utility, not by the money. If somebody gives 100 euros to a student, that is a good week. If somebody gives 100 euros to a millionaire, they will not notice it. The same money, another number on the tin.</p>
{steps('Practice problems 5 and 6: 100 with 0.3, 40 with 0.7', [
    'With u(x) = x: EU = 0.3 × 100 + 0.7 × 40 = 30 + 28 = 58.',
    'With u(x) = √x: u(100) = 10 and u(40) = 6.325.',
    'EU = 0.3 × 10 + 0.7 × 6.325 = 3 + 4.427 = 7.43.',
    eq('u(E[X]) = √58 = 7.616, which is not E[u(X)] = 7.43')])}
<p>In the first line money and utility are the same, u(x) = x, and out comes 58. In the second the square root is used. The root is a simple way of saying &ldquo;the more there is already, the less the next one counts&rdquo;. From 0 to 100 the root climbs by 10. From 100 to 200 only by a little more than 4.</p>
<p>Now look at the green line. The square root of the average, 7.616, and the average of the square roots, 7.43, are not the same. It matters whether one first averages and then values, or the other way round. The right way is: value first, then average. The small difference between the two is the price of uncertainty, and the whole next chapter is about it.</p>
{steps('Practice problem 9: compare two risky actions', [
    'Action A: 20 with 0.4, 0 with 0.6, so EU(A) = 8.',
    'Action B: 12 with 0.8, 0 with 0.2, so EU(B) = 9.6.',
    eq('9.6 &gt; 8, choose B'),
    'B has the smaller prize but a much better chance of getting it.'])}
<p>A prize of 20 with a chance of 40 per cent, or a prize of 12 with a chance of 80. Many people see the 20 first. That is how lotteries advertise: the prize in big letters, the chance in very small ones. If one multiplies, the 12 wins, 9.6 against 8.</p>
''', kw=['expected utility', 'expected payoff', 'expected outcome', 'rational choice under risk', 'arg max', 'practice problems'])

K.lesson('compound', 'Compound lotteries: the R&D example', f'''
<h3>A chance inside a chance</h3>
<p>On Sunday you want to go to the castle on the hill. First you have to catch the connecting bus. If you catch it, you arrive in time, and then the tower is open with a high probability. If you miss it, you arrive late, and then it is a matter of luck. How probable is it that you will stand at the top of the tower?</p>
<p>Here one chance is inside the other. Such a thing is called a compound lottery: its prizes are tickets for another lottery. To calculate with it, one flattens it. For each way that things can go, one multiplies the probabilities one meets along the way. And at the end one adds up all the ways that lead to the same place.</p>
{fxs(fx('Reduction of compound lotteries', '<i>P</i>(final outcome) = ∑<sub>paths</sub> ∏<sub>branches on the path</sub> <i>P</i>(branch)', 'Multiply along each path, then add the paths that end at the same outcome.', key=True))}
<p>Why multiply? Imagine a hundred Sundays. On 80 of them you catch the bus. On nine out of ten of those the tower is open, that is 72. Of the 20 on which you miss it, it is open on half, that is 10. So you are standing at the top on 82 of a hundred Sundays. Without noticing it you have calculated 0.8 × 0.9 + 0.2 × 0.5.</p>
<h3>The company and its research</h3>
<p>The example from the lecture has exactly the same shape. A company can do research (G) or leave it (S). The research works with probability 0.625. After a success the market is good with 0.9, after a failure with 0.5. A good market brings 10, a bad one nothing. Whoever does no research has a good market with 0.5.</p>
{viz('compound')}
<p>In the animation you go through the four ways one after another. Each one gets its product, and at the end the ways with the same payment are pushed together. Try the second tip: lower the chance after a failure to 0.2. Then a failure becomes worse than having done nothing at all, and the lead of research melts. With the third one you make the bad market a real loss.</p>
{steps('Reduce action G', [
    'Success and good: 0.625 × 0.9 = 0.5625.',
    'Success and bad: 0.625 × 0.1 = 0.0625.',
    'Failure and good: 0.375 × 0.5 = 0.1875. Failure and bad: 0.1875.',
    'Check: 0.5625 + 0.0625 + 0.1875 + 0.1875 = 1.',
    eq('P(10 | G) = 0.5625 + 0.1875 = 0.75, so EU(G) = 7.5 against EU(S) = 5')])}
<p>Always do the check in the fourth line. If the four products do not add up to 1, one has forgotten a way or mistyped. It costs ten seconds and saves many an exam.</p>
{code('reduce')}
<p><code>simple[pay] = simple.get(pay, 0) + p1 * p2</code> is the flattening. The two outer loops go along the way, and the dictionary collects what ends in the same place. The output says: research is the same as a ticket that pays 10 with 75 per cent. All the complicated business with success and failure has disappeared from it. For the decision today it is not needed either.</p>
<h3>Other ways of comparing</h3>
{table(['Rule', 'Looks at', 'R&D answer'], [
    ['Expected utility', 'Σ p u', 'G: 7.5 against 5'],
    ['Optimistic', 'Chance of the best outcome', 'G: 0.75 against 0.5'],
    ['Pessimistic', 'Chance of the worst outcome, lower is better', 'G: 0.25 against 0.5'],
    ['Others', 'Median, quantiles, worst case, variance, chance of beating a target', 'Depends on the rule']])}
<p>Somebody who is after the big win only looks at the chance of the best. Somebody who is afraid only looks at the chance of the worst. A hospital perhaps asks: &ldquo;In how many cases will it take longer than an hour?&rdquo; None of these is silly. Here they all come to the same result by accident. But each of them throws something away. Whoever only looks at the best outcome does not notice when the worst becomes ten times as bad. Expected utility looks at everything, and it has a justification that we come to in the next lesson.</p>
''', kw=['compound lottery', 'reduction', 'R&D', 'optimistic', 'pessimistic', 'decision tree with chance nodes'])

K.lesson('affine', 'Why ranking is not enough under risk', f'''
<h3>Suddenly the distances count</h3>
<p>Two chapters ago it was said that only the order matters. You may stretch the numbers as you like. For certain things that remains true. As soon as chance comes into it, it is over.</p>
<p>You can see why at a dinner. You like the restaurant&rsquo;s fish best, then the pasta, and last the liver. Would you take the pasta, which you are certain to get, or let a coin decide between fish and liver? It depends on how bad the liver is. If it is only boring, you will risk the coin. If it makes you feel sick, you will not. The order fish, pasta, liver has stayed the same in both cases. The distance has made the decision.</p>
{steps('Same ranking, opposite choice', [
    'Outcomes A, B, C, D with u = 9, −1, 10, 0. The ranking is C ≻ A ≻ D ≻ B.',
    'G gives A with 0.75 and B with 0.25. S gives C with 0.5 and D with 0.5.',
    'EU(G) = 0.75 × 9 + 0.25 × (−1) = 6.5 and EU(S) = 5. Choose G.',
    'Now change only u(B) to −8. The ranking C ≻ A ≻ D ≻ B is unchanged.',
    eq('EU(G) = 6.75 − 2 = 4.75 &lt; EU(S) = 5. Now choose S.')])}
<p>In the lecture&rsquo;s example exactly this happens with numbers. Only one single number changes, the worst one, from −1 to −8. It remains in the last place, nobody has moved in the ranking. And yet the decision turns round. For G contains this worst thing with 25 per cent, and S does not contain it at all.</p>
<h3>What one may still do</h3>
{fxs(
    fx('Positive affine transformation', '<i>v</i>(<i>x</i>) = <i>a</i> <i>u</i>(<i>x</i>) + <i>b</i>, &nbsp; <i>a</i> &gt; 0', 'The only transformations that keep every expected utility comparison.', key=True),
    fx('Why it works', 'E[ <i>a u</i>(<i>X</i>) + <i>b</i> ] = <i>a</i> E[ <i>u</i>(<i>X</i>) ] + <i>b</i>', 'Expectation is linear. Scaling by a positive a and shifting by b keeps the order of the expected values.'))}
<p>May one do nothing at all to the numbers then? One may, but only two things. Multiply all of them by the same positive number. And add the same thing to all of them. This is the same as with temperature. Celsius and Fahrenheit are different numbers for the same warmth, and one converts them with &ldquo;times 1.8 plus 32&rdquo;. If Monday was twice as far from Tuesday as Tuesday from Wednesday in Celsius, it is so in Fahrenheit as well. The distances keep their relation to each other. That is why nobody argues about whether a day was warmer in Fahrenheit.</p>
{viz('affine')}
<p>The animation shows four rows of numbers for the same ranking. The row with a·u + b always chooses the same as the row above it, whatever you do with a and b. The row with the cubes keeps the ranking as well, but it stretches the distances unevenly, and there it can turn over. Play with u(B) slowly and look for the place where the choice jumps. It lies at −7, there both are worth exactly 5.</p>
{code('affine')}
<p>In the output <code>u</code> chooses G with 6.5 to 5. <code>u'</code> with the −8 chooses S. And <code>2u + 3</code> shows completely different numbers, 16 and 13, and yet the same choice as the first line. The difference between 16 and 13 is exactly twice the difference between 6.5 and 5.</p>
{note('Moving u(B) from −1 to −8 is not affine: it stretches one gap and leaves the others alone. Under risk the sizes of the gaps matter, so expected utility needs cardinal utility, unique up to a u + b with a &gt; 0.', 'exam')}
<h3>Where the numbers come from</h3>
<p>If the distances count, one has to be able to measure them. How does one find out how much better the fish is for you than the pasta? There is a beautiful trick. One sets the worst to 0 and the best to 100. Then one asks: &ldquo;Pasta for certain, or a wheel of fortune which gives you the fish with 50 per cent and otherwise the liver?&rdquo; If you take the pasta, one makes the wheel better, 60 per cent, 70, 80, until you say: &ldquo;Now I don&rsquo;t mind.&rdquo; If that is at 80, the pasta gets the number 80. So the number on the tin is nothing mysterious. It is a probability at which you hesitate.</p>
{deep('The von Neumann and Morgenstern theorem', '<p>Suppose a preference over lotteries is complete and transitive, continuous (if L ≻ M ≻ N there is a mix of L and N indifferent to M) and independent (mixing both sides with the same third lottery does not change the comparison). Then there is a utility u over outcomes such that L ⪰ M exactly when E<sub>L</sub>[u] ≥ E<sub>M</sub>[u], and u is unique up to positive affine transformations. Independence is the axiom that the Allais paradox shows people often break.</p>')}
<p>John von Neumann and Oskar Morgenstern showed in the 1940s that this always works if somebody keeps to four simple rules when choosing between lotteries. Two of them you know, no gaps and no circles. The third says that there is always such a point of hesitation. The fourth says: if you prefer fish to pasta, this must not change because in both cases a coin is tossed beforehand and on tails there is soup anyway. Whoever accepts the four rules behaves as if they were adding up expected utility, whether they know it or not.</p>
<h3>A look ahead at time</h3>
{fxs(fx('Present value', 'PV = ' + frac('FV', '(1 + <i>r</i>)<sup><i>t</i></sup>'), 'For a risky payoff: E[u(X<sub>t</sub>)] ÷ (1 + r)<sup>t</sup>.'))}
<p>If a win comes only in ten years, it is worth less today. For that one divides by the interest that has piled up until then. This is only a first look, the subject has its own chapter.</p>
{ladder(
    '<p>To compare two gambles, multiply what each result is worth to you by how likely it is, add up, and pick the bigger total.</p>',
    '<p>EU(a) = Σ P(xᵢ | a) u(xᵢ). Reduce compound lotteries by multiplying along paths. Expected utility choices survive a u + b with a &gt; 0 but not other increasing transforms, so utility under risk is cardinal.</p>',
    '<p>The von Neumann and Morgenstern axioms (completeness, transitivity, continuity, independence) are exactly what is needed for an expected utility representation. Reduction of compound lotteries is an extra assumption that experiments on ambiguity question.</p>',
    '<p>The Allais paradox breaks independence, and Kahneman and Tversky\'s prospect theory replaces probabilities with decision weights and utility with a value function around a reference point. Rank dependent utility and Choquet expected utility are formal models that relax independence.</p>')}
''', kw=['affine transformation', 'cardinal utility', 'reversal', 'von Neumann Morgenstern', 'independence axiom', 'Allais paradox', 'present value'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('insuring a phone', '<p>A phone worth 100 has a 50 percent chance of breaking this year. Expected money without insurance is 50. Many people still pay more than 50 to be covered for sure, because losing everything hurts more than its money value suggests. Expected utility, not expected money, explains this.</p>')}
{steps('Work it out: sure 40 or a coin toss for 100 or 0, with u(x) = √x', ['Expected money of the toss: 0.5 × 100 = 50, more than 40.', 'Expected utility of the toss: 0.5 × √100 + 0.5 × 0 = 5.', 'Utility of the sure amount: √40 = 6.32.', eq('6.32 > 5, so this person takes the sure 40')])}
<p>The person with the square root takes the certain 40, although the coin brings 50 on average. Nobody has made a mistake in the calculation here. The person has calculated correctly, only in utility and not in money.</p>
<h3>A second example: the garden wedding in Levoča</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zuzana is organising the wedding of her sister Lenka, in their parents&rsquo; garden in Levoča, in the middle of June. The only thing still open is the marquee. It is big and white, it stands on the lawn like a whale, and one has to order it by Thursday.</p>
<p>Their father is against it. &ldquo;The garden is lovely. If it doesn&rsquo;t rain, you&rsquo;ll be sitting in a tent and looking at canvas.&rdquo; Zuzana wants to do it properly. She takes a sheet of paper and asks Lenka: &ldquo;Best of all would be sunshine and no tent. That&rsquo;s 100. Worst is rain and no tent. That&rsquo;s 0. Now, tent and sunshine?&rdquo; Lenka thinks about it. &ldquo;80. It&rsquo;s nice in there as well, with the lights.&rdquo; &ldquo;Tent and rain?&rdquo; &ldquo;75. Then it&rsquo;s even a bit cosy.&rdquo;</p>
<p>The forecast says 20 per cent rain. Zuzana calculates out loud. Without a tent: 0.8 times 100, plus 0.2 times 0, that is 80. With a tent: 0.8 times 80, plus 0.2 times 75, that is 64 plus 15, 79. &ldquo;Ha!&rdquo; says the father. &ldquo;No tent.&rdquo; &ldquo;By one point,&rdquo; says Zuzana.</p>
<p>Their mother has been listening the whole time while peeling potatoes. &ldquo;Lenka,&rdquo; she says, &ldquo;you&rsquo;ve put rain without a tent at 0. And what&rsquo;s at 0 otherwise? What else is that bad?&rdquo; Lenka does not understand. &ldquo;Well,&rdquo; says her mother, &ldquo;if the band cancels, for example. How much is that?&rdquo; &ldquo;Oh, 40 perhaps. We&rsquo;d put on music.&rdquo; &ldquo;And if the cake falls down?&rdquo; &ldquo;60.&rdquo; &ldquo;And eighty people in their best clothes, your grandmother in a wheelchair on a wet lawn, and the food gets rained on. Is that as far below the band as the band is below the sunshine?&rdquo;</p>
<p>It is quiet for a moment. &ldquo;No,&rdquo; says Lenka. &ldquo;That&rsquo;s much further down.&rdquo; She crosses out the 0 and writes −100. Zuzana calculates again. Without a tent: 80 minus 20, that is 60. With a tent it is still 79. The order of the four outcomes has not changed at all. Rain without a tent was last before and is last now.</p>
<p>&ldquo;So the forecast doesn&rsquo;t matter any more?&rdquo; asks the father. &ldquo;It does,&rdquo; says Zuzana, and after some scribbling: &ldquo;At less than 7 per cent I&rsquo;d leave the tent out.&rdquo; He looks out of the window. &ldquo;And we&rsquo;ve got 20.&rdquo; He goes to the telephone himself.</p>
<p>On the day the sun shines from morning till evening. The father stands in the tent with a glass in his hand and looks at the canvas. &ldquo;You see,&rdquo; he says to Zuzana, &ldquo;we wouldn&rsquo;t have needed it.&rdquo; &ldquo;No,&rdquo; says Zuzana. &ldquo;But we couldn&rsquo;t have known that on Thursday.&rdquo;</p>
<h3>What real people do</h3>
{deep('the analysis', '<p>The von Neumann and Morgenstern theorem: if preferences over lotteries are complete, transitive, continuous and satisfy independence (mixing two lotteries with a third in the same proportion keeps their order), then there is a utility u such that lottery L is preferred to M exactly when E<sub>L</sub>[u] ≥ E<sub>M</sub>[u]. The utility is unique up to a positive affine change a·u + b with a > 0, which is why cardinal differences now matter.</p>')}
{deep('the research view', '<p>The Allais paradox shows real people break the independence axiom, and prospect theory (Kahneman and Tversky 1979) models this with reference points and distorted probability weights. In AI, an agent that maximises expected reward is an expected utility maximiser, so choosing the reward function is choosing its vN-M utility.</p>')}
<p>People do not always keep to the four rules. They like certain things more than the calculation allows. From 99 to 100 per cent is an enormous step for many, from 49 to 50 hardly any. And they count from where they are standing: losing ten euros hurts more than finding ten gives pleasure. Daniel Kahneman and Amos Tversky described this in 1979. For whoever builds a machine the message is nevertheless simple. If a program collects rewards and makes the expected sum as big as possible, then the rewards are its numbers on the tins. If one has put them at the wrong distance, the machine will do the wrong thing with great care.</p>
{note('Expected value and expected utility differ whenever u is not a straight line. Write which one a question asks for.', 'warn')}
<h3>A wrong belief: it went well, so it was right</h3>
<p>Zuzana&rsquo;s father says it, and we all say it. &ldquo;We didn&rsquo;t need it, so it was superfluous.&rdquo; But a decision can only use what one knew at the time. Whoever drives home drunk and arrives safely has not decided well. Whoever wears a seat belt for forty years and never needs it has not decided badly. One should judge a decision by the numbers on the sheet, and the outcome by the photographs.</p>
<p>With learning machines this is a practical problem. If one rewards a program only for the result of a single attempt, it will learn from luck. That is why one lets it try many times and takes the average.</p>
<h3>What you should take with you</h3>
<p>If an action has several possible outcomes, multiply the utility of each by its probability and add it all up. The action with the biggest sum is the best. Multiply by the utility and not by the money. If one chance is inside another, multiply along each way and add up the ways with the same end. As soon as chance is involved, the distances between the numbers count, and one may only stretch and shift them, everything evenly. One can measure these distances by asking at what probability somebody hesitates.</p>
<p>Something for today: take a small decision with a risk, going without a jacket or taking the later train. Give the best outcome 100 and the worst 0, and put numbers on those in between with the wheel of fortune. Then calculate. If your gut says something different, find out which of the numbers was not true.</p>
''', kw=['expected utility', 'vN-M axioms', 'independence axiom', 'Allais paradox', 'prospect theory'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'EU(a) for a discrete lottery is', ['Σ pᵢ xᵢ', 'Σ pᵢ u(xᵢ)', 'max u(xᵢ)', 'u(Σ pᵢ xᵢ)'], 1,
       'Utility, weighted by probability.', 'Expected utility weights each outcome\'s utility by its probability.')
K.quiz('e', 'R&D: what is P(10) for action G after reduction?', ['0.5', '0.625', '0.75', '0.9'], 2,
       '0.625 × 0.9 + 0.375 × 0.5.', '0.5625 + 0.1875 = 0.75.')
K.quiz('e', 'R&D with u(10) = 10 and u(0) = 0: EU(G) and EU(S) are', ['7.5 and 5', '10 and 5', '6.25 and 5', '7.5 and 7.5'], 0,
       'Probability of 10 times 10.', '0.75 × 10 = 7.5 and 0.5 × 10 = 5.')
K.quiz('e', 'To reduce a compound lottery you', ['Add along paths, multiply across', 'Multiply along each path and add paths with the same outcome', 'Take the largest branch', 'Average the branches'], 1,
       'Paths and products.', 'Each path\'s probability is a product. Paths that end at the same payoff add.')
K.quiz('m', 'Which transformation always keeps expected utility choices?', ['u³', 'eᵘ', '3u − 4', '−u'], 2,
       'a u + b with a > 0.', '3u − 4 is positive affine. u³ and eᵘ keep ranking but can flip lottery choices.')
K.quiz('m', 'In the lecture reversal, changing u(B) from −1 to −8 makes EU(G)', ['6.5', '5', '4.75', '2'], 2,
       '0.75 × 9 + 0.25 × (−8).', '6.75 − 2 = 4.75, now below EU(S) = 5.')
K.quiz('m', 'The pessimistic rule prefers the lottery with', ['The higher chance of the best outcome', 'The lower chance of the worst outcome', 'The higher mean', 'More outcomes'], 1,
       'Fear the worst.', 'It compares the probabilities of the worst outcome and picks the lower one.')
K.quiz('m', 'With u(x) = √x, 100 with 0.3 and 40 with 0.7, is E[u(X)] equal to u(E[X])?', ['Yes', 'No, 7.43 against 7.62', 'Only if p = 0.5', 'No, 58 against 7.62'], 1,
       'Compute both.', 'E[u] = 7.43 and u(58) = 7.616.')
K.quiz('h', 'Why does expected utility need cardinal utility?', ['Probabilities are cardinal', 'Weighted sums depend on the sizes of utility gaps, not just their order', 'Utility must be money', 'It does not'], 1,
       'Look at the reversal.', 'Changing one gap without changing the order flipped the choice.')
K.quiz('h', 'Which axiom does the Allais paradox show people break?', ['Completeness', 'Transitivity', 'Independence', 'Reflexivity'], 2,
       'Mixing with a common lottery.', 'People\'s choices change when a common consequence is changed, which breaks independence.')
K.quiz('x', 'If v = a u + b with a > 0, then EU_v(L) − EU_v(M) equals', ['EU_u(L) − EU_u(M)', 'a (EU_u(L) − EU_u(M))', 'a EU_u(L) − EU_u(M) + b', 'b'], 1,
       'The b cancels.', 'Both sides gain b, which cancels, and the difference is scaled by a > 0, so its sign is kept.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Practice problem 5: 100 with 0.3, 40 with 0.7, u(x) = x. What is EU?', '58', 'Σ p x.',
       ['0.3 × 100 = 30.', '0.7 × 40 = 28.', eq('EU = 30 + 28 = 58')], check=58)
K.calc('e', 'Practice problem 9: action B gives 12 with 0.8 and 0 otherwise. What is EU(B)?', '9.6', 'p × payoff.',
       ['0.8 × 12 = 9.6.', '0.2 × 0 = 0.', eq('EU(B) = 9.6')], check=9.6)
K.calc('e', 'R&D: what is P(success and good market)?', '0.5625', 'Multiply along the path.',
       ['P(success) = 0.625.', 'P(good | success) = 0.9.', eq('0.625 × 0.9 = 0.5625')], check=0.5625)
K.calc('m', 'Practice problem 6: 100 with 0.3, 40 with 0.7, u = √x. What is EU? Two decimals.', '7.43', '√100 = 10, √40 ≈ 6.325.',
       ['0.3 × 10 = 3.', '0.7 × 6.325 = 4.427.', eq('EU = 3 + 4.427 = 7.43')], check=0.3 * 10 + 0.7 * 40 ** 0.5, tol=0.005)
K.calc('m', 'Lecture reversal: u = 9, −1, 10, 0 for A, B, C, D. G gives A with 0.75 and B with 0.25. What is EU(G)?', '6.5', 'Weighted sum.',
       ['0.75 × 9 = 6.75.', '0.25 × (−1) = −0.25.', eq('EU(G) = 6.5')], check=6.5)
K.calc('m', 'With u\'(B) = −8 instead, what is EU(G)?', '4.75', 'Only one term changes.',
       ['0.75 × 9 = 6.75.', '0.25 × (−8) = −2.', eq('EU(G) = 4.75 &lt; EU(S) = 5')], check=4.75)
K.calc('m', 'Apply v = 2u + 3 to u = 9, −1, 10, 0. What is EU_v(G) − EU_v(S)?', '3', 'The gap is multiplied by a = 2.',
       ['EU_u(G) − EU_u(S) = 6.5 − 5 = 1.5.', 'An affine map multiplies the gap by a and cancels b.', eq('2 × 1.5 = 3')], check=3)
K.calc('h', 'R&D: what P(success) makes EU(G) = EU(S) = 5, keeping 0.9 and 0.5 for the market?', '0', 'Solve p × 0.9 + (1 − p) × 0.5 = 0.5.',
       ['P(10 | G) = 0.9p + 0.5(1 − p) = 0.5 + 0.4p.', 'Equal to 0.5 only when 0.4p = 0.', eq('p = 0'), 'Any chance of success helps, because failure is no worse than not investing.'], check=0)
K.calc('h', 'R&D with P(good | failure) = 0.2 and the rest as in class. What is EU(G)?', '6.375', 'Recompute the failure branch.',
       ['Success then good: 0.625 × 0.9 = 0.5625.', 'Failure then good: 0.375 × 0.2 = 0.075.', 'P(10) = 0.6375.', eq('EU(G) = 6.375, still above 5')], check=6.375)
K.calc('h', 'Which value of u(B) makes G and S tie, with u(A) = 9, u(C) = 10, u(D) = 0?', '-7', 'Solve 0.75 × 9 + 0.25 u(B) = 5.',
       ['EU(S) = 5.', '6.75 + 0.25 u(B) = 5.', eq('u(B) = −1.75 ÷ 0.25 = −7'), 'Below −7 the choice flips to S.'], check=-7)
K.calc('x', 'A research payoff of 10 arrives in 3 years with probability 0.75 (0 otherwise). With r = 10%, what is its expected present value? Three decimals.', '5.635', 'Discount the expected payoff.',
       ['Expected payoff = 0.75 × 10 = 7.5.', 'Discount factor = 1 ÷ 1.1³ = 1 ÷ 1.331 = 0.7513.', eq('PV = 7.5 × 0.7513 = 5.635'), 'It still beats the sure 5 from not investing. If that 5 also arrived in year 3, it would be worth only 3.757 today.'], check=7.5 / 1.1 ** 3, tol=0.0005)

# ---------------------------------------------------------------- assignments
K.assign('eu', 'e', 'Expected utility',
         '<p>Write <code>expected_utility(lot, u)</code> where lot is a list of (outcome, probability) pairs and u is a function. Return Σ p u(x) rounded to 4 decimals.</p>',
         '''
def expected_utility(lot, u):
    # your code here
    pass
''', [("expected_utility([(100, 0.3), (40, 0.7)], lambda x: x)", 58.0), ("expected_utility([(100, 0.3), (40, 0.7)], lambda x: x ** 0.5)", 7.4272),
      ("expected_utility([(10, 0.75), (0, 0.25)], lambda x: x)", 7.5)],
         '''
def expected_utility(lot, u):
    return round(sum(p * u(x) for x, p in lot), 4)
''', 'Apply u to the outcome before multiplying by its probability.', '<p>The first two tests are practice problems 5 and 6 from the notes.</p>')
K.assign('reduce', 'm', 'Reduce a two stage lottery',
         '<p>Write <code>reduce(stages)</code>. stages is a list of (p, lottery) pairs, where lottery is a list of (payoff, q) pairs. Return a dictionary from payoff to its total probability p × q summed over paths, each rounded to 4 decimals.</p>',
         '''
def reduce(stages):
    # your code here
    pass
''', [("reduce([(0.625, [(10, 0.9), (0, 0.1)]), (0.375, [(10, 0.5), (0, 0.5)])])", {'10': 0.75, '0': 0.25}),
      ("reduce([(0.6, [(10, 0.8), (0, 0.2)]), (0.4, [(10, 0.3), (0, 0.7)])])", {'10': 0.6, '0': 0.4})],
         '''
def reduce(stages):
    out = {}
    for p, lot in stages:
        for pay, q in lot:
            out[str(pay)] = out.get(str(pay), 0) + p * q
    return {k: round(v, 4) for k, v in out.items()}
''', 'Use str(payoff) as the key so the result stays JSON friendly.', '<p>The tests are the R&D example and practice problem 10. Keys are strings so the answer compares cleanly.</p>')

K.must('Expected utility', 'EU(a) = Σ P(xᵢ | a) u(xᵢ), or ∫ u dF. Choose arg max EU, not arg max E[X].')
K.must('R&D compound lottery', 'P(10 | G) = 0.625 × 0.9 + 0.375 × 0.5 = 0.75, EU(G) = 7.5 > EU(S) = 5. Multiply along paths, add paths.')
K.must('Reversal', 'u = 9, −1, 10, 0: EU(G) 6.5 > 5. u(B) = −8: 4.75 < 5. Same ranking, opposite choice.')
K.must('Affine invariance', 'Only v = a u + b with a > 0 keeps every EU comparison. Utility under risk is cardinal.')
K.must('Other rules and PV', 'Optimistic (P best), pessimistic (P worst). PV = FV ÷ (1 + r)ᵗ. vNM axioms give EU.')

T = K.topic(
    slug='expected-utility', topic='expected-utility', step=(2, 'Choice under risk', 'aai-risk', 'Choose when outcomes are uncertain: lotteries, CDFs, expected utility, compound lotteries and attitudes to risk.', 'College'),
    title='Expected utility and compound lotteries', short='Expected utility', badge='2.2', minutes=45,
    lead='Score each lottery by its expected utility, reduce the R&D compound lottery step by step, and see why a mere ranking cannot compare risky choices.',
    desc='Expected utility in discrete and continuous form, expected payoff against expected outcome, the R&D compound lottery and its reduction, optimistic and pessimistic rules, the lecture 2 reversal, positive affine transformations, the von Neumann and Morgenstern axioms, and present value.',
    summary='Expected utility, reducing compound lotteries, the R&D example, the reversal under non affine changes and why utility under risk is cardinal.',
    keywords=['expected utility', 'compound lottery', 'R&D', 'affine transformation', 'cardinal utility', 'von Neumann Morgenstern', 'present value'],
    recap='<p>Weight each outcome\'s utility by its probability. Compound lotteries reduce by multiplying along paths. Only positive affine changes of utility keep every risky choice the same.</p>')
