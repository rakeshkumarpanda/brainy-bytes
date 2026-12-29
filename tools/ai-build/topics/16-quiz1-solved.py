# Chapter 6.1: Quiz 1 of Advanced AI (CSL 7580), solved. Source: the quiz paper (submission date 13.09.2026, 40 points,
# four questions of 10 points). Every number below was checked in Python before it was written down.
# Q1 Cournot with p(q) = a/(q + 1), C(q) = cq, q_i > 0: symmetric NE solves a(q + 1) = c(2q + 1)^2, so
#    q* = ((a - 4c) + sqrt(a^2 + 8ac))/(8c), not (a - c)/3 (a = 10, c = 1 gives 2.4271 against 3), S1 false.
#    Monopoly with cost 2cQ: Q* = sqrt(a/(2c)) - 1 exists whenever a > 2c, so S2 is false in general. Answer B.
# Q2 bananas 0.50 (1.20, 0.60, 0.30), candy 0.25 (0.40, 0.20, 0.10), cash 1.25: buy 2 bananas and 1 candy, spends
#    exactly 1.25, net gain 0.95. Answer A.
# Q3 u = sqrt(w), w = 400, lottery 900 w.p. 0.4 or 10 w.p. 0.6, price p: buys iff 0.4 sqrt(1300 - p) + 0.6 sqrt(410 - p)
#    >= 20, true up to p* = 267.99. A and B both hold, C and D fail. The ambiguity is flagged.
# Q4 u = x^2, delta = 1/2, three periods: convex objective, corner (K, 0, 0) with payoff K^2.
from cvkit import Kit, fx, fxs, frac, sqrt, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('q1', r'''
# Quiz 1, question 1: symmetric Cournot equilibrium with p = a / (q + 1) and cost c q
import math
a, c = 10, 1
q = ((a - 4 * c) + math.sqrt(a * a + 8 * a * c)) / (8 * c)      # root of 4c q^2 + (4c - a) q + (c - a) = 0
print("equilibrium q per firm:", round(q, 4), "  claimed (a - c) / 3:", round((a - c) / 3, 4))
print("check a(q + 1) = c(2q + 1)^2:", round(a * (q + 1), 4), round(c * (2 * q + 1) ** 2, 4))
print("price:", round(a / (2 * q + 1), 4))

# a firm's best reply to q = 3 is not 3, so (3, 3) cannot be an equilibrium
profit = lambda qi, qj: a * qi / (qi + qj + 1) - c * qi
print("profit at 3 vs 2.5 when the rival plays 3:", round(profit(3, 3), 4), round(profit(2.5, 3), 4))

Q = math.sqrt(a / (2 * c)) - 1                                    # joint monopoly with cost 2cQ
print("monopoly quantity:", round(Q, 4), " exists because a > 2c:", a > 2 * c)
''')

K.code('q2', r'''
# Quiz 1, question 2: try every affordable basket
cash, pb, pc = 1.25, 0.50, 0.25
def value(first, n):                   # 1.20 + 0.60 + 0.30 ... halves each time
    return sum(first / 2 ** k for k in range(n))

best = None
for b in range(0, 4):
    for k in range(0, 6):
        cost = b * pb + k * pc
        if cost <= cash + 1e-9:
            net = value(1.20, b) + value(0.40, k) - cost
            if best is None or net > best[0] + 1e-9:
                best = (round(net, 2), b, k, cost)
print("best: net", best[0], "with", best[1], "bananas and", best[2], "candy, spending", best[3])
''')

K.code('q3', r'''
# Quiz 1, question 3: buy when expected utility after paying p beats keeping 400
import math
def gain(p):
    return 0.4 * math.sqrt(400 - p + 900) + 0.6 * math.sqrt(400 - p + 10) - math.sqrt(400)

lo, hi = 0, 410
for _ in range(60):                    # bisection for the break even price
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if gain(mid) > 0 else (lo, mid)
print("gain at p = 18:", round(gain(18), 3))
print("break even price p* =", round(lo, 2))
for p in (0, 18, 100, 268, 300):
    print("p =", p, "buy" if gain(p) > 0 else "do not buy")
''')

K.lesson('q1', 'Question 1: Cournot with a curved demand', f'''
<h3>Going through a quiz afterwards</h3>
<p>After a test most people look at the number of points and put the sheet away. That is a pity, for the sheet is worth more now than before. Each mistake on it is a signpost that somebody has put up just for you. In this chapter we go through Quiz 1 of the course slowly, four questions of ten points each. Take a sheet of paper and try each question first, before you read on. Ten minutes for each. Even if you only get halfway, you will read the solution with different eyes.</p>
<p>The question (10 points). Market demand is p(q) = a/(q + 1) with a > 0. Two firms each have cost C(q) = cq with c > 0, and neither may choose qᵢ = 0. S1: if the firms choose quantities simultaneously to maximize profit, in the Nash equilibrium each firm produces (a − c)/3 and the price is a ÷ (2(a − c)/3 + 1). S2: if the firms collude as a monopoly with joint cost C*(q) = 2cq, no total quantity maximizes total profit. Options: A both true, B both false, C only S1 true, D only S2 true.</p>
<h3>The first look</h3>
<p>Two companies, quantities, the same cost. &ldquo;Cournot!&rdquo; says your head, and at the same moment: &ldquo;(a − c) divided by 3.&rdquo; And there it is, in S1, word for word. How nice.</p>
<p>This is exactly the moment at which one should put the pencil down. The question was written by somebody who knows that you know this formula. Look at the demand. In the lecture it was a straight line, p = a − bq. Here it is a fraction. It is a curve that falls quickly at first and then more and more slowly. The formula with the 3 was calculated from the straight line. If one changes the line, one has to calculate anew. The way remains the same, the result does not.</p>
{fxs(
    fx('Profit of firm i', 'π<sub><i>i</i></sub> = ' + frac('<i>a q</i><sub><i>i</i></sub>', '<i>q</i><sub><i>i</i></sub> + <i>q</i><sub><i>j</i></sub> + 1') + ' − <i>c q</i><sub><i>i</i></sub>', 'Price times own quantity, minus cost.'),
    fx('First order condition', frac('<i>a</i>(<i>q</i><sub><i>j</i></sub> + 1)', '(<i>q</i><sub><i>i</i></sub> + <i>q</i><sub><i>j</i></sub> + 1)²') + ' = <i>c</i>', 'The derivative of a qᵢ/(qᵢ + qⱼ + 1) is a(qⱼ + 1)/(Q + 1)².', key=True),
    fx('Symmetric equilibrium', '<i>q</i>* = ' + frac('(<i>a</i> − 4<i>c</i>) + ' + sqrt('<i>a</i>² + 8<i>ac</i>'), '8<i>c</i>'), 'From a(q + 1) = c(2q + 1)², a quadratic 4cq² + (4c − a)q + (c − a) = 0.', key=True),
    fx('Joint monopoly', '<i>Q</i>* = ' + sqrt(frac('<i>a</i>', '2<i>c</i>')) + ' − 1', 'From a/(Q + 1)² = 2c. Positive exactly when a &gt; 2c.', key=True))}
<p>The way consists of the three steps from chapter 4.2. Write down the profit: price times my quantity minus my cost. Look for the place where one more brings just as much as it costs. And because the two companies are equal, put the same letter in for both of them at the end.</p>
<p>But not before the derivative. This is a frequent mistake. If one sets both quantities equal first and then takes the derivative, one pretends that the other one automatically does what I do. That would be an agreement and not a competition.</p>
{steps('Statement S1', [
    'Set qᵢ = qⱼ = q in the first order condition: a(q + 1) = c(2q + 1)².',
    'Expand: 4cq² + (4c − a)q + (c − a) = 0. The positive root is q* = ((a − 4c) + √(a² + 8ac)) ÷ 8c.',
    'Try a = 10, c = 1: q* = (6 + √180) ÷ 8 = 2.4271, while (a − c)/3 = 3.',
    'Check directly: if the rival makes 3, producing 2.5 earns more than producing 3, so (3, 3) is not an equilibrium.',
    eq('S1 is false. The formula (a − c)/3b belongs to linear demand a − bq, not to a/(q + 1)')])}
<p>At the end there is a quadratic equation. That is not nice, but it does not need to be solved in general at all. To show that a statement is false, one counterexample is enough. a = 10, c = 1, and out comes 2.427 instead of 3.</p>
<p>The fourth line is even quicker and worth remembering. Suppose S1 were true. Then for each company 3 would have to be the best answer to 3. Try 2.5 instead. If that brings more, 3 was not the best, and S1 is done for. For this one does not need any derivative, only a pocket calculator.</p>
{steps('Statement S2', [
    'Joint profit Π(Q) = aQ/(Q + 1) − 2cQ for Q &gt; 0.',
    'Π′(Q) = a/(Q + 1)² − 2c = 0 gives Q* = √(a/2c) − 1, and Π″ = −2a/(Q + 1)³ &lt; 0, so it is a maximum.',
    'Q* &gt; 0 whenever a &gt; 2c. With a = 10, c = 1, Q* = 1.236.',
    'Only when a ≤ 2c does profit fall from the start, so that no positive Q is best, since Q = 0 is ruled out.',
    eq('S2 claims no maximizer in general, which is false. Answer B: both statements are false')])}
<p>The second statement claims that there is no best quantity at all. That is a strong claim. If the costs are not too high, there is one, and one can even write it down. Only if a is very small, at most 2c, is it best to make less and less, without ever arriving at zero, for zero is forbidden. In general, however, the statement is false. So B.</p>
{viz('q1cournot')}
<p>In the animation the two curves are on the left with their real crossing point, and next to it the place that S1 claims. On the right is the profit of the monopoly with its hill. With the third tip the hill disappears, and the profit falls from the beginning. This is the special case in which S2 would be true.</p>
{code('q1')}
<p>The program checks everything at once. The two sides of the equation are both 34.2705, so the root is right. At a rival quantity of 3 one earns 1.2857 with 3 and 1.3462 with 2.5.</p>
{note('The trap in S1 is pattern matching. (a − c)/3 is the textbook Cournot answer, but it comes from demand a − bq. With a different demand curve you must redo the first order condition.', 'exam')}
''', kw=['Quiz 1', 'question 1', 'Cournot', 'nonlinear demand', 'first order condition', 'monopoly', 'answer B'])

K.lesson('q2', 'Question 2: bananas and candy', f'''
<h3>The corner shop</h3>
<p>The question (10 points). A banana costs $0.50 and a candy $0.25. You have $1.25 and you value money. The first banana is worth $1.20 to you and each further one half the previous ($0.60, $0.30, …). The first candy is worth $0.40, then $0.20, $0.10, … The two values do not affect each other. Should you spend all your money? Options: A yes, B no, C not enough information.</p>
<p>This question looks like primary school, and that is why many people fail at it. They look for the trick. &ldquo;You value money, so one shouldn&rsquo;t spend everything.&rdquo; Or: &ldquo;The value isn&rsquo;t given in general, so not enough information.&rdquo; Both are guesses about what the examiner wants to hear. But one can simply work it out.</p>
<p>Imagine that you are really standing in the shop. You are holding the first banana. It costs 50 cents, and it is worth 1.20 to you. A bargain, into the basket. The second one: worth 60 to you, costs 50. Still a small bargain. The third: worth 30, costs 50. Put it back. Whoever puts it in would rather have the banana than the money, and that is not so.</p>
{fxs(fx('Buy one more unit when', 'marginal value ≥ price', 'Because you value money, a unit is worth buying only if it is worth more to you than what it costs.', key=True))}
<p>This is the whole rule. Ask at every single item, not for the whole basket. &ldquo;Is this next one worth more to me than what it costs?&rdquo; The word &ldquo;marginal&rdquo; means precisely this next one.</p>
{table(['Unit', 'Marginal value', 'Price', 'Worth buying?'], [
    ['Banana 1', '$1.20', '$0.50', 'Yes, +0.70'], ['Banana 2', '$0.60', '$0.50', 'Yes, +0.10'], ['Banana 3', '$0.30', '$0.50', 'No, −0.20'],
    ['Candy 1', '$0.40', '$0.25', 'Yes, +0.15'], ['Candy 2', '$0.20', '$0.25', 'No, −0.05']])}
{steps('Solve it', [
    'Every unit worth more than its price: two bananas and one candy.',
    'Cost: 2 × 0.50 + 0.25 = $1.25, exactly your cash.',
    'Value: 1.20 + 0.60 + 0.40 = $2.20.',
    eq('Net gain = 2.20 − 1.25 = $0.95, the best of all affordable baskets'),
    'The best basket uses all the money, so the answer is A: yes, spend it all.'])}
<p>Two bananas and one candy. And they happen to cost precisely what you have in your pocket. So the answer is yes, but not because it is good to spend everything. It is because every cent in this basket brought more than it cost.</p>
{viz('snacks')}
<p>In the animation each box is a basket that you can afford. The green one is the best. Take the second tip: there a candy is worth only 20 cents, and at once the best basket leaves a quarter in your pocket. With the third you have three dollars and still only spend 1.25.</p>
{code('q2')}
<p>The program does not think at all, it tries every basket. Four numbers of bananas, six numbers of candies, 24 combinations, of which it throws out those that are too expensive. For small tasks that is a wonderful check. If the clever way and the stupid way arrive at the same thing, one can sleep well.</p>
{note('The answer depends on the numbers, not on a rule like "always spend" or "never spend". With $3 you would still stop at $1.25, because the third banana and the second candy are worth less than they cost.', 'tip')}
''', kw=['Quiz 1', 'question 2', 'marginal value', 'budget', 'diminishing value', 'answer A'])

K.lesson('q3', 'Question 3: buying a lottery ticket', f'''
<h3>The lottery ticket</h3>
<p>The question (10 points). A decision maker with u(w) = √w and wealth ₹400 is offered a lottery that pays ₹900 with probability 0.4 and ₹10 with probability 0.6, sold at ₹p. Options: A she will definitely buy if p < 18, B she will definitely buy if p = 18, C she will definitely buy if p > 18, D she will never buy.</p>
<p>The most important word in this question is wealth. She does not have nothing. She has 400 rupees in her pocket, and she will still have most of it after buying. So the utility must be calculated from what she has at the end, and not from the prize alone.</p>
<p>Think of two people who are offered the same ticket for 18 rupees. One has exactly 18 rupees left until the end of the month. The other has 400. It is the same ticket, but it is not the same decision.</p>
{fxs(
    fx('Buy when', '0.4 ' + sqrt('400 − <i>p</i> + 900') + ' + 0.6 ' + sqrt('400 − <i>p</i> + 10') + ' ≥ ' + sqrt('400') + ' = 20', 'Expected utility of final wealth after paying p and receiving the prize, against keeping ₹400.', key=True),
    fx('Break even price', '<i>p</i>* ≈ 267.99', 'Found by bisection. Below p* she buys, above it she does not.', key=True))}
<p>So there are two worlds at the end. She wins: 400 minus the price plus 900. She does not win: 400 minus the price plus 10. Take the root of each, multiply by the probabilities, add up. Compare this with the root of 400, that is 20. If more comes out, she buys.</p>
{steps('Solve it', [
    'At p = 18: 0.4 × √1282 + 0.6 × √392 = 0.4 × 35.805 + 0.6 × 19.799 = 14.322 + 11.879 = 26.20.',
    '26.20 &gt; 20, so she buys at 18. The left side falls as p rises, so she buys at every p &lt; 18 too.',
    'The left side reaches 20 at about p* = 267.99. At p = 300 she refuses, so C fails, and D fails as well.',
    eq('A is true and B is true under this reading')])}
<p>At a price of 18 it is 26.20 against 20. That is not close. She would still buy at 100, at 200, at 260. Only at almost 268 does it tip over. This also shows where the number 18 in the question probably does not come from: it is not the limit. Whoever thought &ldquo;the options turn round at 18, so 18 must be the limit&rdquo; has let the options lead them by the nose.</p>
{viz('buylottery')}
<p>Pull the price slowly from 18 to the right and wait until the violet curve goes below the orange line. Then set the wealth to zero, as in the second tip, and see how the picture changes.</p>
{code('q3')}
<p>The program finds the limit by halving. It knows that she buys at 0 and does not at 410. So it tries the middle, and takes the half in which it must turn round. After sixty halvings it knows the place more exactly than anybody needs it.</p>
{note('This question has two true options under the standard reading (prizes added to wealth after paying p). If only one option may be marked, A is the safer choice because it covers every price below 18, and B is a special case. It is worth asking the instructor whether the question allows more than one answer.', 'warn')}
<p>What does one do if, according to one&rsquo;s own calculation, two options are true? First calculate again. Then write both down with the reason, if the form allows it, or ask. It happens that a question is not quite cleanly put. It is no disgrace to notice this, neither for you nor for the person who wrote it.</p>
{deep('Other readings and why they do not change the verdict', '<p>If wealth is ignored, the lottery alone has E[√X] = 0.4 × 30 + 0.6 × 3.162 = 13.90, a certainty equivalent of about ₹193, still far above 18. If she were risk neutral, the break even price would be the expected prize, 0.4 × 900 + 0.6 × 10 = ₹366. Under every sensible reading the price 18 is well below the break even price, so A and B hold and C and D fail.</p>')}
<p>The box checks whether another way of reading the question would change something. This is a good habit. If all sensible readings arrive at the same answer, one may stop worrying about the wording.</p>
''', kw=['Quiz 1', 'question 3', 'lottery', 'square root utility', 'break even price', 'certainty equivalent', 'ambiguous question'])

K.lesson('q4', 'Question 4: consumption with a convex payoff', f'''
<h3>All at once or a little at a time</h3>
<p>The question (10 points). A decision maker lives for 3 periods and splits ₹K among them. Each period&rsquo;s payoff is u(xₜ) = xₜ², discounted by δ = ½, so v(x₁, x₂, x₃) = x₁² + ½x₂² + ¼x₃² with 0 ≤ xₜ ≤ K and x₁ + x₂ + x₃ = K. Find the optimal plan.</p>
<p>In the lecture there was a logarithm at this place, and one had to distribute the money. The hand starts writing by itself: derivative, equals λ, solve. And precisely the person whose hand writes the quickest gets it wrong here.</p>
<p>Look at the function once before you calculate. x². From 1 to 2 it climbs by 3. From 9 to 10 by 19. Here each further rupee is worth more than the one before. Whoever feels like that does not want to distribute anything. They want one enormous feast. And if there is going to be a single feast, then today, for tomorrow only counts half.</p>
{fxs(
    fx('Objective', '<i>v</i> = <i>x</i>₁² + ½ <i>x</i>₂² + ¼ <i>x</i>₃²', 'A convex function on the triangle x₁ + x₂ + x₃ = K.'),
    fx('Answer', '(<i>x</i>₁, <i>x</i>₂, <i>x</i>₃) = (<i>K</i>, 0, 0), &nbsp; <i>v</i> = <i>K</i>²', 'Spend everything in period 1.', key=True))}
{steps('Solve it', [
    'u = x² has u″ = 2 &gt; 0, so v is convex. Setting the derivatives to zero finds a minimum, not a maximum.',
    'A convex function on a triangle is maximized at a corner: (K, 0, 0), (0, K, 0) or (0, 0, K).',
    'The corner values are K², ½K² and ¼K².',
    eq('Best: (K, 0, 0) with total payoff K²'),
    'Why not spread? Moving ε from period 1 to period 2 changes v by −2Kε + ε² + ½ε², which is negative for small ε.'])}
<p>Three corners, three values: K², half of it, a quarter of it. The first wins. For a full mark there should also be the reason why one only has to look at the corners: because the function bends upwards everywhere, and something like that is always highest at the edge. Think of a bowl. Its lowest point is in the middle, and the highest ones are on the rim.</p>
{viz('consume', T='3', u='sq', d=0.5, K=100)}
<p>Switch between the logarithm and x² in the animation. With the first the three bars are nearly equally high. With the second all the money jumps into the first period. The only difference is the bend of the curve.</p>
{steps('What the Lagrange method would have given', [
    'Interior first order conditions: 2x₁ = λ, x₂ = λ, ½x₃ = λ, so x₁ : x₂ : x₃ = 1 : 2 : 4.',
    'With K = 7 that is (1, 2, 4) and v = 1 + 2 + 4 = 7.',
    eq('The corner gives K² = 49. The stationary point is the minimum, as in lecture 4\'s x² example')])}
<p>This last box shows how expensive the automatic way would have been. With K = 7 it gives the distribution 1, 2, 4 and a value of 7. The corner gives 49. The derivative is zero there, that is true. But it is the bottom of the bowl. A calculation can be free of mistakes and still answer the wrong question.</p>
{ladder(
    '<p>Read the question carefully, do not trust a formula you remember from a different setting, and check the answer with numbers.</p>',
    '<p>Q1: redo the first order conditions for the new demand. Q2: buy while marginal value ≥ price. Q3: compare expected utility of final wealth with the sure wealth. Q4: convex payoffs go to a corner.</p>',
    '<p>Each question tests the second order condition in disguise: concavity guarantees that first order conditions find a maximum, and its failure (Q4) or the boundary (Q1, S2 with a ≤ 2c) changes the answer.</p>',
    '<p>Existence of Cournot equilibria with general demand needs conditions such as decreasing marginal revenue (Novshek 1985). Convex intertemporal objectives appear in models of lumpy consumption and in risk seeking reinforcement learning, where policies collapse to extreme actions.</p>')}
<h3>What the four questions have in common</h3>
<p>If one puts the four next to each other, one notices something. None of them needs anything difficult. And in each one there is a tempting shortcut. In the first a formula that one knows by heart, but for another curve. In the second a saying, &ldquo;one should save&rdquo;. In the third a number in the options that looks like a limit. In the fourth a procedure that fits nearly always, only not here. The examiner is not testing whether you can calculate. They are testing whether you look before you calculate.</p>
<h3>A second example: the birthday cake in Kežmarok</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Matej is in his first year as an apprentice in a bakery in Kežmarok. On Friday his master, Mrs Hudáková, has to go to the dentist. &ldquo;The order for tomorrow is on the board,&rdquo; she says. &ldquo;Nut cake, 40 centimetres. You know the recipe.&rdquo; He does know it. He has made it ten times, always in the tin with 20 centimetres, with one kilo of dough.</p>
<p>40 is twice 20. So twice the dough. Matej kneads two kilos, spreads it in the big tin and is surprised at how thin it is. &ldquo;It&rsquo;ll rise,&rdquo; he thinks. He puts it in the oven for 45 minutes, as always. When he takes it out, it is as flat as a plate and as hard as one.</p>
<p>Mrs Hudáková comes back with half her face numb. She looks at the plate. She does not scold him. She takes two of the small tins and puts them next to each other into the big one. Between them and above and below them there is a lot of room. &ldquo;How many would you need so that it&rsquo;s full?&rdquo; Matej looks at it. &ldquo;Four, roughly.&rdquo; &ldquo;And how much dough goes into four?&rdquo; He turns red. &ldquo;Twice as wide and twice as long,&rdquo; he says slowly. &ldquo;That&rsquo;s not double. That&rsquo;s double of double.&rdquo;</p>
<p>He makes the dough again, four kilos. &ldquo;And how long does it go in?&rdquo; asks Mrs Hudáková. &ldquo;45 min...&rdquo; He stops. He is beginning to learn. &ldquo;I don&rsquo;t know,&rdquo; he says. &ldquo;It&rsquo;s just as high as the small one, but it&rsquo;s bigger. I&rsquo;d have a look after 40, and then every five minutes.&rdquo; Mrs Hudáková nods, as far as she can with that cheek.</p>
<p>After 55 minutes the wooden stick comes out dry. On Saturday the cake is collected. In the evening Matej writes into his recipe book, and not under &ldquo;nut cake&rdquo; but at the very front, on the first page: &ldquo;Every recipe has a tin.&rdquo;</p>
<h3>A wrong belief: whoever knows all the formulas passes the test</h3>
<p>Matej knew his recipe by heart, and it was correct. A formula is an answer that somebody has worked out for a particular tin. (a − c)/3 has a tin: straight demand, equal and constant costs, two companies. &ldquo;Set the derivative to zero&rdquo; has a tin: a hill. If you learn a formula, learn on the same slip when it is true. Then you will notice at the first look whether the question has brought the right tin with it.</p>
<p>And if it has not, that is no reason to panic. The way along which the formula was found nearly always still works. That is why it is worth being able to derive the few important ones yourself.</p>
<h3>What you should take with you</h3>
<p>Read the question to the end, and then look at what is different from the lecture. To refute a statement, a single example with easy numbers is enough. When buying, ask at each next piece whether it is worth more than it costs. With lotteries calculate with the wealth at the end and not with the prize alone. Before you set a derivative to zero, check whether it is a hill or a bowl, and look at the corners. And if something seems strange to you, put numbers in and check.</p>
<p>Something for today: take a task that you have got wrong at some time, and do not look for the right solution but for the moment at which you turned off. Write down in one sentence what you had overlooked in the question. After five such sentences you will know your own personal trap.</p>
''', kw=['Quiz 1', 'question 4', 'convex', 'corner solution', 'consumption', 'Lagrange', 'answer K squared'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Quiz 1 Q1: the correct option is', ['A', 'B', 'C', 'D'], 1,
       'Check each statement.', 'S1 is false (q* = 2.427 for a = 10, c = 1, not 3) and S2 is false whenever a > 2c.')
K.quiz('e', 'Quiz 1 Q2: should you spend all $1.25?', ['Yes', 'No', 'Not enough information'], 0,
       'Two bananas and one candy.', 'That basket costs exactly 1.25 and gives the largest net gain, 0.95.')
K.quiz('e', 'Quiz 1 Q4: the optimal plan is', ['(K/3, K/3, K/3)', '(K, 0, 0)', '(0, 0, K)', '(K/7, 2K/7, 4K/7)'], 1,
       'Convex objective.', 'A convex payoff is maximized at a corner, and period 1 has the largest weight.')
K.quiz('m', 'Quiz 1 Q3: at p = 18, the expected utility of buying is about', ['13.9', '20', '26.2', '30'], 2,
       '0.4√1282 + 0.6√392.', '14.32 + 11.88 = 26.20 > 20, so she buys.')
K.quiz('m', 'Quiz 1 Q3: the break even price is about', ['18', '193', '268', '366'], 2,
       'Solve the buy condition with equality.', 'Bisection gives p* = 267.99.')
K.quiz('m', 'Why is (a − c)/3 wrong in Quiz 1 Q1?', ['It is right', 'It comes from linear demand a − bq, not from a/(q + 1)', 'Costs are quadratic', 'There are three firms'], 1,
       'Where does the formula come from?', 'The first order condition depends on the demand curve, so the answer changes with it.')
K.quiz('m', 'Quiz 1 Q2: why not buy a third banana with spare money?', ['It costs too much in total', 'Its value 0.30 is below its price 0.50', 'Bananas run out', 'Candy is better'], 1,
       'Marginal value against price.', 'Keeping the money is worth more than the third banana.')
K.quiz('h', 'Quiz 1 Q1, S2 is true only when', ['a > 2c', 'a ≤ 2c', 'a = c', 'Never'], 1,
       'When is √(a/2c) − 1 positive?', 'If a ≤ 2c joint profit falls on Q > 0, and Q = 0 is not allowed, so no maximizer exists.')
K.quiz('h', 'Quiz 1 Q4: setting the derivatives to zero finds', ['The maximum', 'The minimum on the budget line', 'A saddle', 'Nothing'], 1,
       'Convex objective.', 'The stationary point x₁ : x₂ : x₃ = 1 : 2 : 4 is the worst plan on the line.')
K.quiz('x', 'Quiz 1 Q3: which options hold under the standard reading?', ['Only A', 'Only B', 'A and B', 'C and D'], 2,
       'p = 18 is far below 268.', 'She buys at every price up to about 268, so both A and B are true.')

# ---------------------------------------------------------------- worked problems
K.calc('m', 'Quiz 1 Q1: with a = 10 and c = 1, what is the equilibrium quantity of each firm? Four decimals.', '2.4271', 'q* = ((a − 4c) + √(a² + 8ac)) ÷ 8c.',
       ['a − 4c = 6.', '√(100 + 80) = √180 = 13.4164.', eq('q* = 19.4164 ÷ 8 = 2.4271')], check=((10 - 4) + 180 ** 0.5) / 8, tol=0.00005)
K.calc('m', 'Quiz 1 Q1: with a = 10 and c = 1, what is the equilibrium price? Four decimals.', '1.7082', 'p = a ÷ (2q* + 1).',
       ['2q* + 1 = 5.8541.', 'p = 10 ÷ 5.8541.', eq('p = 1.7082')], check=10 / (2 * ((6 + 180 ** 0.5) / 8) + 1), tol=0.00005)
K.calc('m', 'Quiz 1 Q1: with a = 10 and c = 1, what joint quantity maximizes the colluding firms\' profit? Four decimals.', '1.2361', '√(a/2c) − 1.',
       ['a/2c = 5.', '√5 = 2.2361.', eq('Q* = 1.2361')], check=5 ** 0.5 - 1, tol=0.00005)
K.calc('e', 'Quiz 1 Q2: what is the net gain of the best basket?', '0.95', 'Value minus cost.',
       ['Two bananas and one candy: value 1.20 + 0.60 + 0.40 = 2.20.', 'Cost 1.25.', eq('net = 0.95')], check=0.95)
K.calc('e', 'Quiz 1 Q2: what is the net gain of buying only two bananas?', '0.8', 'Value 1.80, cost 1.00.',
       ['Value 1.20 + 0.60 = 1.80.', 'Cost 1.00.', eq('net = 0.80 &lt; 0.95')], check=0.8)
K.calc('m', 'Quiz 1 Q3: what is 0.4√1282 + 0.6√392? Two decimals.', '26.2', 'Wealth after paying 18 and winning or losing.',
       ['√1282 = 35.805, times 0.4 = 14.322.', '√392 = 19.799, times 0.6 = 11.879.', eq('sum = 26.20 &gt; 20')], check=0.4 * 1282 ** 0.5 + 0.6 * 392 ** 0.5, tol=0.005)
K.calc('h', 'Quiz 1 Q3: what is the break even price p*? Two decimals.', '267.99', 'Solve 0.4√(1300 − p) + 0.6√(410 − p) = 20.',
       ['The left side falls as p rises.', 'At p = 260 it is 20.17, at p = 270 it is 19.95.', 'Bisection narrows it down.', eq('p* = 267.99')], check=267.99133448222767, tol=0.005)
K.calc('h', 'Quiz 1 Q3: what would the break even price be for a risk neutral buyer?', '366', 'Expected prize.',
       ['With u(w) = w, buy when 400 − p + E[prize] ≥ 400.', 'E[prize] = 0.4 × 900 + 0.6 × 10 = 366.', eq('p* = 366, higher than 268 because there is no risk discount')], check=366)
K.calc('e', 'Quiz 1 Q4: with K = 10, what is the optimal total payoff?', '100', 'Plan (K, 0, 0).',
       ['All in period 1: x₁ = 10.', 'v = 10² + 0 + 0.', eq('v = 100')], check=100)
K.calc('h', 'Quiz 1 Q4: with K = 7, what is the payoff of the stationary point x₁ : x₂ : x₃ = 1 : 2 : 4?', '7', 'Plan (1, 2, 4).',
       ['x₁² = 1.', '½ × 2² = 2 and ¼ × 4² = 4.', eq('v = 7, far below K² = 49')], check=7)

T = K.topic(
    slug='quiz1-solved', topic='quiz1-solved', kind='revision',
    step=(6, 'Quiz and exam revision', 'aai-review', 'Check yourself with Quiz 1 fully solved, then revise the whole subject by exam style from school level to IIT, MIT and Cambridge.', 'All levels'),
    title='Quiz 1 solved: all four questions', short='Quiz 1 solved', badge='6.1', minutes=45,
    lead='Every question of Advanced AI Quiz 1 with the full working, an animation to test each answer, and the traps that cost marks.',
    desc='Question 1 on Cournot with demand a/(q + 1) and collusion, question 2 on bananas and candy, question 3 on buying a lottery with square root utility, and question 4 on consumption with a convex payoff, each with steps, code and a note on the trap.',
    summary='Worked answers to Quiz 1: B, A, A and B under the standard reading, and (K, 0, 0).',
    keywords=['Quiz 1', 'solutions', 'Cournot', 'lottery', 'consumption', 'marginal value', 'CSL 7580'],
    recap='')
