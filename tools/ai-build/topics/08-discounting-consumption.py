# Chapter 3.2: discounting and consumption over time. Source: lecture 4 (the bank interest derivation of
# delta = 1/(1+r), A delta^n, delta as patience not a choice, the operation example, the discounted R&D branch 10 delta - 1,
# exponential against hyperbolic discounting, two period ln consumption x1 = K/(1+delta), the three period whiteboard
# solution, diminishing marginal utility, homework 1 with linear utility, homework 2 time consistency, the convex x^2
# corner example with K = 10 and delta = 0.8, practice problem B (520.2) and practice problem D (K = 181 gives 100 and 81)).
from cvkit import Kit, fx, fxs, frac, sqrt, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('pv', r'''
# Present value of a stream of payments with discount factor delta
def present_value(payments, delta):
    return sum(x * delta ** t for t, x in enumerate(payments, start=1))

delta = 0.9
print("scholarship PV =", round(present_value([200, 150, 300], delta), 2))
print("implied interest rate r =", round(1 / delta - 1, 4))
for d in (1.0, 0.9, 0.5, 0.1):
    print(f"delta = {d}: 100 a year for 5 years is worth {present_value([100] * 5, d):7.2f} today")
''')

K.code('consume', r'''
# Three period consumption with u = ln x: the formula, then a check that nearby plans are worse
import math
K, d = 100, 0.9
s = 1 + d + d * d
plan = (K / s, d * K / s, d * d * K / s)
print("formula :", [round(x, 3) for x in plan])

def V(x1, x2):
    return math.log(x1) + d * math.log(x2) + d * d * math.log(K - x1 - x2)

# Move 1 unit between periods: every nearby plan is worse
for dx1, dx2 in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)]:
    gap = V(plan[0] + dx1, plan[1] + dx2) - V(plan[0], plan[1])
    print("shift", (dx1, dx2), "change in value", round(gap, 5))

# Time consistency: re-plan in period 2 with what is left
R = K - plan[0]
print("re-plan :", round(R / (1 + d), 3), round(d * R / (1 + d), 3), " same as the original x2, x3")
''')

K.lesson('discount', 'Why money later is worth less', f'''
<h3>Now or in a year</h3>
<p>&ldquo;I&rsquo;ll give you 100 euros. Today, or the same 100 in a year.&rdquo; Nobody has to think about this. Today. But why, actually? It is the same note.</p>
<p>There are three reasons, and it is good to know them all. If you had it today, you could take it to the bank, and in a year it would be 105. Something could come in between: the person forgets, moves away, loses their money. And then there is something quite human about it. A cake now is nicer than the promise of a cake.</p>
{fxs(
    fx('Discount factor', 'δ = ' + frac('1', '1 + <i>r</i>') + ', &nbsp; 0 &lt; δ &lt; 1', 'A rupee next period is worth δ rupees today.', key=True),
    fx('n periods ahead', 'value today of <i>A</i> received after <i>n</i> periods = <i>A</i> δ<sup><i>n</i></sup> = ' + frac('<i>A</i>', '(1 + <i>r</i>)<sup><i>n</i></sup>'), 'Two periods: 100 grows to 100(1 + r)², so it is worth 100δ² today.', key=True),
    fx('Present value of a stream', 'PV = ∑<sub><i>t</i></sub> <i>x</i><sub><i>t</i></sub> δ<sup><i>t</i></sup>', 'Discount each payment by its own delay, then add.'))}
<p>One puts all this together into a single number, the discount factor δ, spoken &ldquo;delta&rdquo;. It says what a euro is worth today if it comes only in the next period. With δ = 0.9 it is 90 cents. The bank gives us one way of working it out. If it pays the interest r, then an amount X today grows to X times (1 + r). So that 100 come out, X has to be 100 ÷ (1 + r).</p>
<p>If one waits for two years, one is discounted twice. 90 cents of 90 cents are 81. After three years 73. It is like a jug that loses a tenth of what is still in it every day. It never becomes quite empty, but after 44 days there is only one hundredth left.</p>
{viz('discount')}
<p>Each bar is a payment, and the violet part is what is left of it today. With the second tip interest is zero, and everything is violet. With the third it is halved every year, and the later payments shrink to a small foot. The last tip has another shape. It falls quickly at the beginning and slowly later. Remember this picture, it comes up again in the third lesson.</p>
{steps('Practice problem B: a scholarship pays 200, 150 and 300 at the ends of years 1, 2 and 3, with δ = 0.9', [
    '200 × 0.9 = 180.',
    '150 × 0.81 = 121.5.',
    '300 × 0.729 = 218.7.',
    eq('PV = 180 + 121.5 + 218.7 = 520.2'),
    'The implied interest rate is r = 1/δ − 1 = 1/0.9 − 1 ≈ 11.1% a year.'])}
<p>650 euros of scholarship are promised, but they are only worth 520.20 today. That does not mean that somebody is being cheated. It only means: if somebody offered you 530 in your hand instead, you should take it. And with 510 you should not.</p>
<h3>How patient somebody is</h3>
<p>The lecturer had a drastic example. Somebody needs an operation today. You offer them ten times the amount next month. That is of no use to them. Their δ is almost zero. Somebody who has everything they need can wait. Their δ is close to one. So patience is not only a question of character. Often it is a question of how full the fridge is.</p>
{code('pv')}
<p>The program calculates what 100 a year for five years are worth. With complete patience 500. With 0.9 there are 368.56. With 0.5 less than one single payment, 96.88. And with 0.1 only 11.11. The very impatient one practically only sees the first payment, and even that only as a small thing, because it does not come until the end of the first year.</p>
<p>There is a small trap in the tree with the research. If research costs 1 today and brings 10 in the next period, it is worth 10δ − 1. Only the 10 is discounted. The 1 has to be paid now, and now is now. Whoever writes (10 − 1)δ has discounted the bill as well, and no craftsman will accept that.</p>
''', kw=['discount factor', 'present value', 'interest rate', 'patience', 'delta', 'time value of money', 'practice problem B'])

K.lesson('consume', 'Spreading consumption over time', f'''
<h3>The bag of sweets for the long journey</h3>
<p>A child gets a bag of sweets for a three-day train journey. There are two extreme children. One has eaten everything by the first evening, feels sick, and is sad for two days. The other does not touch anything and brings the full bag home. Both have got less out of it than would have been possible.</p>
<p>The first sweet of a day is the best. The tenth hardly counts any more. So it is worth spreading them. If yesterday I took ten and today none, then moving one from yesterday to today would lose almost nothing and win a lot.</p>
{fxs(
    fx('Two periods, u = ln x', 'max ln <i>x</i>₁ + δ ln(<i>K</i> − <i>x</i>₁) &nbsp; ⟹ &nbsp; <i>x</i>₁* = ' + frac('<i>K</i>', '1 + δ') + ', &nbsp; <i>x</i>₂* = ' + frac('δ<i>K</i>', '1 + δ'), 'From 1/x₁ = δ/(K − x₁).', key=True),
    fx('Three periods, u = ln x', '<i>x</i>₁* = ' + frac('<i>K</i>', '1 + δ + δ²') + ', &nbsp; <i>x</i>₂* = ' + frac('δ<i>K</i>', '1 + δ + δ²') + ', &nbsp; <i>x</i>₃* = ' + frac('δ²<i>K</i>', '1 + δ + δ²'), 'The board solution from lecture 4.', key=True),
    fx('Equal discounted marginal utility', '1/<i>x</i>₁* = δ/<i>x</i>₂* = δ²/<i>x</i>₃*', 'No small move of money between two periods can raise the total.'))}
<p>And now both ideas come together. One spreads, because the first ones are always worth the most. And one eats a little more at the beginning, because one is not infinitely patient. How much more exactly? The formula for the logarithm is beautifully simple. The portions are in the proportion 1 to δ to δ². With δ = 0.9, for every 100 on the first day there are 90 on the second and 81 on the third.</p>
{steps('The whiteboard derivation for three periods', [
    'Maximize ln x₁ + δ ln x₂ + δ² ln(K − x₁ − x₂).',
    '∂/∂x₁: 1/x₁ − δ²/(K − x₁ − x₂) = 0. ∂/∂x₂: δ/x₂ − δ²/(K − x₁ − x₂) = 0.',
    'Both equal the same δ²/x₃, so 1/x₁ = δ/x₂, giving x₁ = x₂/δ. Likewise x₃ = δx₂.',
    'ln is increasing, so spend everything: x₂/δ + x₂ + δx₂ = K.',
    eq('x₂*(1 + δ + δ²) = δK, so x₂* = δK/(1 + δ + δ²)')])}
<p>The derivation looks like a lot of work, but there is only one idea behind it. At the best division it must not be possible to gain anything by moving one euro. What one more euro brings today must be exactly as much as what it would bring tomorrow, discounted. If the two were not equal, one would move it.</p>
{viz('consume')}
<p>Take the first tip and look at the three bars, each a little lower than the one before. Then push δ to 1: all equally high. And then to 0.3: almost everything is on the first day. Do not change anything else and look for the δ that fits you.</p>
{code('consume')}
<p>The formula gives 36.90, 33.21 and 29.889. Then the program does what one should always do with a formula: it pushes one unit back and forth and looks at whether it gets better. Six attempts, and each time there is a minus in front. The numbers are tiny, −0.0008. That is typical of the top of a hill. Up there it is almost flat, and small mistakes hardly cost anything. So nobody has to divide their money up to the last cent.</p>
{note('Diminishing marginal utility means u″ &lt; 0, not u′ falling to zero. Going from 10 to 11 rupees adds more than going from 110 to 111, but both add something. The first order condition sets the derivative of the whole objective to zero, never u′ itself.', 'tip')}
{steps('Practice problem D: u = √x, two periods', [
    'Maximize √x₁ + δ√(K − x₁).',
    'Derivative: 1/(2√x₁) − δ/(2√(K − x₁)) = 0, so √(K − x₁) = δ√x₁.',
    'Square: K − x₁ = δ²x₁, so x₁* = K/(1 + δ²).',
    eq('K = 181, δ = 0.9: x₁* = 181/1.81 = 100 and x₂* = 81')])}
<p>With the square root instead of the logarithm the portions are different, 100 and 81. The root bends less strongly. So one is less punished for an uneven division, and the impatience shows more: the second portion is not 90 but 81 per cent of the first.</p>
''', kw=['consumption smoothing', 'two period', 'three period', 'first order conditions', 'diminishing marginal utility', 'practice problem D', 'Euler equation'])

K.lesson('corners', 'Corners, homework and time consistency', f'''
<h3>When spreading makes no sense</h3>
<p>Everything so far depended on the first one being the best. What if that is not so?</p>
{fxs(fx('Linear utility', '<i>x</i>* = (<i>K</i>, 0, 0)', 'A linear objective over a budget is maximized at a corner.'))}
<p>If each euro is worth the same, whether it is the first or the thousandth, there is no reason to spread. Then only impatience is left, and it says: everything now. This is the first homework. It is as with a voucher that loses a tenth of its value every month. You do not divide it up. You use it.</p>
{steps('Lecture example: K = 10, δ = 0.8, u = x²', [
    'v(x) = x² + 0.8(10 − x)².',
    'v′(x) = 2x − 1.6(10 − x) = 0 gives x = 16/3.6 = 4.44, where v = 44.4. That is the minimum.',
    'Corners: v(10) = 100 and v(0) = 80.',
    eq('Best: x₁ = 10, x₂ = 0, payoff 100')])}
<p>And if later ones are even worth more? There are such things. Half a bicycle is of no use to you, and half a holiday flight neither. If you save 5 today and 5 tomorrow, you have twice nothing. Then one should put everything on one day.</p>
<p>This is the trap that the example shows. Whoever only learned &ldquo;set the derivative to zero&rdquo; gets 4.44 and is proud of it. But this is the lowest point of a valley. It is the worst of all divisions, 44.4, whereas the end brings 100. So always look: is it a hill or a valley, and what happens at the ends?</p>
<h3>Do I still want this tomorrow</h3>
<p>Now to something that everyone knows. On Sunday evening you plan the week. &ldquo;Monday jogging, Tuesday jogging.&rdquo; On Monday evening the sofa is very soft. The plan was good, but the person who is to carry it out is another one.</p>
{steps('Re-plan in period 2 with what is left', [
    'After x₁* = K/(1 + δ + δ²), the remaining money is R = Kδ(1 + δ)/(1 + δ + δ²).',
    'From period 2 the problem is the two period one with R: x₂ = R/(1 + δ), x₃ = δR/(1 + δ).',
    'Substitute R: x₂ = Kδ/(1 + δ + δ²) and x₃ = Kδ²/(1 + δ + δ²).',
    eq('These are the original x₂* and x₃*, so the plan is time consistent')])}
<p>With our δ this does not happen. The second homework shows it. In period 2 the person calculates everything anew with what is left, and arrives at exactly the same portions. This is called time consistent. The reason is that tomorrow compared with the day after is always in the same proportion, 1 to 0.9, no matter from where one looks.</p>
{table(['Discounting', 'Weight on period t', 'Re-planning later'], [
    ['Exponential', 'δ<sup>t</sup>', 'Keeps the original plan (time consistent)'],
    ['Hyperbolic', '1/(1 + kt)', 'Wants to change it (time inconsistent): impatience is strongest about the near future']])}
<p>But real people often look differently. Ask somebody: &ldquo;100 euros today, or 110 tomorrow?&rdquo; Many take the 100. Then ask: &ldquo;100 in a year, or 110 in a year and a day?&rdquo; Almost everybody takes the 110. But it is the same question, only further away. What is near shines especially brightly. This is the other curve from the first animation, the one that falls quickly at the beginning. It is called hyperbolic.</p>
<p>With it one makes plans that one overturns oneself. Whoever knows this can help themselves. One puts the running shoes in front of the door. One arranges to meet somebody. One lets the savings be taken off the account on the first of the month, before one has seen them.</p>
{deep('Why exponential discounting is time consistent', '<p>The trade off between periods t and t + 1 has relative weight δ<sup>t+1</sup>/δ<sup>t</sup> = δ, the same no matter when you look at it. So today\'s view of tomorrow against the day after is the same as tomorrow\'s view. With hyperbolic weights 1/(1 + kt), the ratio between t and t + 1 seen from today is (1 + kt)/(1 + k(t + 1)), close to 1 for large t, but seen from period t it becomes 1/(1 + k), much smaller. Plans made today for the far future look too patient once that future arrives, which is the economics of procrastination.</p>')}
<h3>Small percentages and long times</h3>
<p>One loses one&rsquo;s feeling for this kind of calculation if the time becomes long. Take 5 per cent interest. After a year 100 has become 105. After ten years not 150 but 163, because the interest earns interest too. After fifty years 1,147. Read the other way round: 1,147 that somebody promises you in fifty years are worth 100 today. This is why it is so hard to calculate with things that lie far away, a dam, a forest or the climate. If one takes a big rate, everything that happens to our grandchildren disappears into almost nothing. If one takes a tiny one, it weighs as heavily as today. The number looks technical, but behind it is the question of how much people who are not yet born count for us.</p>
<p>There is a handy rule for estimating. Divide 72 by the percentage, and you have roughly the number of years in which something doubles, or in which a later payment is halved. At 6 per cent 12 years, at 8 per cent 9, at 2 per cent 36. Check it with the formula: 1.06 multiplied by itself twelve times is 2.01. That is exact enough for a conversation at the kitchen table, and it helps one to notice when an offer sounds too good.</p>
{ladder(
    '<p>A rupee today is worth more than a rupee next year, because today\'s rupee could earn interest. If more money makes you a little less happy each time, you should spread spending out instead of spending it all at once.</p>',
    '<p>δ = 1/(1 + r), and A received in n periods is worth Aδⁿ. With concave u the optimal plan equalizes discounted marginal utilities, so for ln x the shares are 1 : δ : δ². Linear or convex u sends everything to a corner.</p>',
    '<p>The intertemporal Euler equation u′(x<sub>t</sub>) = δ(1 + r) u′(x<sub>t+1</sub>) generalizes the first order conditions. Exponential discounting is the only time consistent stationary scheme. Quasi hyperbolic β δ discounting (Laibson 1997) models present bias.</p>',
    '<p>In reinforcement learning the discount γ in Σ γ<sup>t</sup> r<sub>t</sub> plays the role of δ, keeping returns finite and trading off near against far rewards. Work on hyperbolic discounting in RL (Fedus et al. 2019) learns values for many γ at once and combines them into a hyperbolic weighting.</p>')}
''', kw=['corner solution', 'linear utility', 'convex utility', 'time consistency', 'exponential discounting', 'hyperbolic discounting', 'homework'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('1000 rupees now or 1100 next year', '<p>If a bank pays 8 percent interest, 1000 rupees today grows to 1080 in a year. An offer of 1100 next year is therefore better than 1000 today. The present value of 1100 is what you would need to deposit today to reach it.</p>')}
{steps('Work it out: present value at r = 0.08', ['Discount factor δ = 1 ÷ (1 + r) = 1 ÷ 1.08 = 0.9259.', 'Present value of 1100 = 1100 × 0.9259.', eq('= 1018.52 > 1000, so waiting is better'), 'At r = 0.12 the present value is 1100 ÷ 1.12 = 982.14, and taking the money now is better.'])}
<p>The same offer, once with 8 per cent and once with 12, and the answer turns round. So &ldquo;Is it worth waiting?&rdquo; has no answer as long as one does not know what the money could do in the meantime.</p>
<h3>A second example: a winter on Gozo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Carmen rents out paddle boats on Gozo. At the end of November the last tour group pays its bill, 2,710 euros. After that nothing comes in until March. The boats lie upside down on the beach, and she has three months ahead of her.</p>
<p>Her brother Pawlu, who fishes and always has something, asks: &ldquo;How much are you going to spend a month?&rdquo; &ldquo;I&rsquo;ll divide it by three,&rdquo; says Carmen. Then she thinks about it. &ldquo;Actually a bit more in December. There&rsquo;s Christmas, and who knows, perhaps I&rsquo;ll find some work in February.&rdquo; For January she would put aside nine tenths of what she spends in December, and for February again nine tenths of that. She tries it out until it fits. 1,000, 900, 810. Added up it is precisely 2,710.</p>
<p>In December she keeps to it. On the 3rd of January she is sitting at the kitchen table with 1,710 euros. The sensible thing, she thinks, is to calculate again, now that Christmas is over. She does it honestly, as if she had never made a plan. Two months, the second is to get nine tenths of the first. 900 and 810. &ldquo;It&rsquo;s the same,&rdquo; she says to Pawlu. &ldquo;Of course it&rsquo;s the same,&rdquo; he says. &ldquo;Not of course,&rdquo; says Carmen. &ldquo;Last year it wasn&rsquo;t.&rdquo;</p>
<p>Last year she had also made a plan in November. In December she had said: &ldquo;In January I&rsquo;ll save.&rdquo; In January she had said: &ldquo;From February on.&rdquo; On the 10th of February she had borrowed 200 euros from Pawlu. &ldquo;Each time I meant it,&rdquo; she says. &ldquo;And each time today was more important than I had thought it would be.&rdquo;</p>
<p>This year she has done something else. Of the 1,710 she carries 810 straight to her aunt Rita, who has a tin box and no understanding at all for exceptions. &ldquo;February,&rdquo; it says on the envelope. On the 20th of January she stands at her aunt&rsquo;s door. There are boots in the shop window, reduced. Rita looks at the envelope. &ldquo;It says February on it,&rdquo; she says and offers her a biscuit.</p>
<p>In the last week of January a man comes who wants to have a boat repaired. &ldquo;I can give you 300 now,&rdquo; he says, &ldquo;or 330 at the end of March, when I&rsquo;ve been paid myself.&rdquo; Two months. Carmen calculates in her head. Nine tenths of nine tenths of 330, that is about 267. &ldquo;300 now,&rdquo; she says. &ldquo;Though if you&rsquo;d come in August, I&rsquo;d have taken the 330.&rdquo; In August the till is full.</p>
<p>At the beginning of February she fetches the envelope. The boots have been sold. &ldquo;Do you mind?&rdquo; asks Rita. Carmen looks out at the sea. &ldquo;In January I&rsquo;d have said yes.&rdquo;</p>
<h3>What this has to do with learning machines</h3>
{deep('the analysis', '<p>For lifetime utility ∑ δ<sup>t</sup> u(c<sub>t</sub>) with interest rate r, the first order condition is the Euler equation u′(c<sub>t</sub>) = δ(1 + r) u′(c<sub>t+1</sub>). With δ(1 + r) = 1 marginal utilities are equal across periods, so a concave u gives equal consumption: people smooth spending. Exponential discounting is time consistent, a plan made today is still optimal tomorrow.</p>')}
{deep('the research view', '<p>Reinforcement learning maximises ∑ γ<sup>t</sup> r<sub>t</sub>, and 1 ÷ (1 − γ) is the effective planning horizon: γ = 0.99 looks about 100 steps ahead. People often discount hyperbolically, 1 ÷ (1 + kt), which makes plans time inconsistent (Laibson 1997): the gym plan made on Sunday is dropped on Monday.</p>')}
<p>In a learning program δ is called γ, gamma, and the person who builds the program sets it. It is one of the most important screws. With 0.5 the program thinks about two steps ahead, with 0.99 about a hundred. A robot with too small a value will not pick up a tool that it only needs in fifty steps, because the reward for that has long since disappeared when it arrives in its calculation. One then gets a machine that is not stupid but impatient.</p>
{note('The discount rate r and the discount factor δ = 1 ÷ (1 + r) are different numbers. A higher rate means a lower factor.', 'warn')}
<h3>Tying one&rsquo;s own hands</h3>
<p>Carmen&rsquo;s trick with the aunt has a long history. In an old Greek story the captain Odysseus lets himself be tied to the mast, because he knows that he will jump into the sea as soon as he hears the sirens singing. He does not trust the man he will be in an hour. So the man of now makes sure that the man of later cannot do anything.</p>
<p>Many everyday things work like this. A savings plan that is deducted automatically. A telephone that is charging in the kitchen and not next to the bed. A friend waiting at the swimming pool at seven. One does not even have to make the wrong thing impossible, a small obstacle is often enough. If the biscuits are at the top at the back, one eats fewer of them, although one knows precisely where they are.</p>
<p>It only works in one direction, however. The obstacle must be put there in advance, at a time when the temptation is still far away and one judges coolly. In the kitchen, standing in front of the open tin, it is too late for planning. That is the practical message of the second curve in the first lesson.</p>
<h3>A wrong belief: it is only about inflation</h3>
<p>Many people believe money later is worth less because everything becomes more expensive. That comes on top. But even if a loaf of bread costs exactly the same in ten years as today, you would rather have the 100 euros now. You could do something with it in the meantime, and nobody can take it away from you any more. The interest of a bank usually contains both, and that is why one should ask, if one wants to be precise, what is left of it after the prices have risen.</p>
<p>The other mistake is to consider patience a virtue and impatience a weakness. Carmen takes the 300 in January and would take the 330 in August. She is the same person. Only her till is different. Whoever wants people to plan ahead should first take care that they get through the month.</p>
<h3>What you should take with you</h3>
<p>What comes later is worth less today. The discount factor δ says how much is left per period, and with several periods one multiplies it several times. If the first ones are always worth the most, it is best to spread, with slightly smaller portions towards the back. If each one is worth the same or later ones are worth more, spreading makes no sense, and the best lies at an end. With a constant δ one still wants tomorrow what one planned today. People who love the present too much do not, and they help themselves by tying their own hands a little.</p>
<p>Something for today: ask yourself which amount in a year is just as good for you as 100 euros now. Divide 100 by it, that is your δ. Then ask yourself the same about 100 euros in five years and an amount in six. If the second δ is bigger, you have found the hyperbolic curve in yourself.</p>
''', kw=['present value', 'discount factor', 'Euler equation', 'hyperbolic discounting', 'RL horizon'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'With interest rate r, the discount factor is', ['1 + r', '1/(1 + r)', 'r', '1 − r'], 1,
       'X(1 + r) = 100.', 'δ = 1/(1 + r), which lies between 0 and 1.')
K.quiz('e', 'A payoff A received n periods from now is worth today', ['A', 'Aδ', 'Aδⁿ', 'A/n'], 2,
       'One factor of δ per period.', 'Two periods: 100 grows to 100(1 + r)², so it is worth 100δ².')
K.quiz('e', 'A very impatient person has δ', ['Close to 1', 'Close to 0', 'Above 1', 'Negative'], 1,
       'Tomorrow matters little.', 'Small δ means future money counts for very little today.')
K.quiz('e', 'Can a player choose its own δ in this model?', ['Yes, to maximize payoff', 'No, δ describes the player\'s patience', 'Only in games', 'Only when r = 0'], 1,
       'It is a property, not an action.', 'Actions are things like g or s. δ is part of who the player is.')
K.quiz('m', 'In the discounted R&D branch, the value is', ['(10 − 1)δ', '10δ − 1', '10 − δ', '10 − 1'], 1,
       'When is each paid?', 'The cost is paid today, the gain arrives next period, so only the gain is discounted.')
K.quiz('m', 'Two periods, u = ln x: x₁* =', ['K/2', 'K/(1 + δ)', 'δK/(1 + δ)', 'K'], 1,
       '1/x₁ = δ/(K − x₁).', 'Solving gives K − x₁ = δx₁.')
K.quiz('m', 'With u(x) = x and 0 < δ < 1 over three periods, the optimal plan is', ['(K/3, K/3, K/3)', '(K, 0, 0)', '(0, 0, K)', 'Any plan'], 1,
       'Largest coefficient.', 'x₁ has weight 1, the biggest, and there is no curvature to spread for.')
K.quiz('m', 'For u = x² over two periods, setting the derivative to zero finds', ['The best split', 'The worst split', 'The time consistent plan', 'Nothing'], 1,
       'The objective is convex.', 'A convex function has a minimum at its stationary point, so the maximum is at a corner.')
K.quiz('h', 'Exponential discounting is time consistent because', ['δ is small', 'The relative weight of t + 1 against t is always δ, whenever you look', 'Money grows', 'u is concave'], 1,
       'Look at the ratio.', 'δ^(t+1)/δ^t = δ for every t, so later selves agree with earlier ones.')
K.quiz('h', 'At the ln optimum over three periods, which holds?', ['x₁ = x₂ = x₃', '1/x₁ = δ/x₂ = δ²/x₃', 'x₁ = δx₂', 'x₃ > x₂ > x₁'], 1,
       'Equal discounted marginal utility.', 'u′(x) = 1/x, weighted by δᵗ, must be equal across periods.')
K.quiz('x', 'Hyperbolic discounting 1/(1 + kt) leads to', ['Time consistency', 'Plans that later selves want to change', 'Linear utility', 'Corner solutions only'], 1,
       'Present bias.', 'The ratio of weights between two dates depends on when you evaluate it, so re-planning changes the plan.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'r = 25%. What is δ?', '0.8', 'δ = 1/(1 + r).',
       ['1 + r = 1.25.', 'δ = 1 ÷ 1.25.', eq('δ = 0.8')], check=0.8)
K.calc('e', 'δ = 0.9. What is 100 received in 2 periods worth today?', '81', '100δ².',
       ['δ² = 0.81.', '100 × 0.81.', eq('= 81')], check=81)
K.calc('e', 'Practice problem B: PV of 200, 150, 300 at the end of years 1, 2, 3 with δ = 0.9?', '520.2', 'Discount each one.',
       ['200 × 0.9 = 180.', '150 × 0.81 = 121.5 and 300 × 0.729 = 218.7.', eq('PV = 520.2')], check=520.2, tol=0.001)
K.calc('m', 'Two periods, ln utility, K = 190, δ = 0.9. What is x₁*?', '100', 'K/(1 + δ).',
       ['1 + δ = 1.9.', 'x₁* = 190 ÷ 1.9.', eq('x₁* = 100, x₂* = 90')], check=100)
K.calc('m', 'Three periods, ln utility, K = 100, δ = 0.9. What is x₁*? Three decimals.', '36.900', 'K/(1 + δ + δ²).',
       ['1 + 0.9 + 0.81 = 2.71.', 'x₁* = 100 ÷ 2.71.', eq('x₁* = 36.900, x₂* = 33.210, x₃* = 29.889')], check=100 / 2.71, tol=0.0005)
K.calc('m', 'Practice problem D: √x utility, K = 181, δ = 0.9. What is x₂*?', '81', 'δ²K/(1 + δ²).',
       ['δ² = 0.81 and 1 + δ² = 1.81.', 'x₁* = 181 ÷ 1.81 = 100.', eq('x₂* = 181 − 100 = 81')], check=81)
K.calc('m', 'Discounted R&D: what is 10δ − 1 when δ = 0.9?', '8', 'Discount only the gain.',
       ['10 × 0.9 = 9.', 'Subtract the cost paid today.', eq('9 − 1 = 8')], check=8)
K.calc('h', 'Convex example: K = 10, δ = 0.8, u = x². Where is the stationary point of v(x) = x² + 0.8(10 − x)²? Four decimals.', '4.4444', 'Solve 2x − 1.6(10 − x) = 0.',
       ['v′(x) = 2x − 1.6(10 − x).', '2x + 1.6x = 16, so 3.6x = 16.', eq('x = 4.4444, where v = 44.44, the minimum'), 'The corners give v(10) = 100 and v(0) = 80, so consume all now.'], check=16 / 3.6, tol=0.00005)
K.calc('h', 'Three periods, ln, K = 100, δ = 0.9. After x₁*, how much money R is left? Three decimals.', '63.100', 'R = K − x₁*.',
       ['x₁* = 36.900.', 'R = 100 − 36.900.', eq('R = 63.100, and R/(1 + δ) = 33.210 = x₂*')], check=100 - 100 / 2.71, tol=0.0005)
K.calc('h', 'Hyperbolic weights 1/(1 + kt) with k = 0.5. What is the PV of 100 at each of t = 1 and t = 2? Two decimals.', '116.67', 'Add 100/1.5 and 100/2.',
       ['t = 1: 100 ÷ 1.5 = 66.67.', 't = 2: 100 ÷ 2 = 50.', eq('PV = 116.67')], check=100 / 1.5 + 50, tol=0.005)
K.calc('x', 'Two periods, CRRA utility with u′(x) = x^(−2) and δ = 0.81. What share of K goes to period 1? Four decimals.', '0.5263', 'Equal discounted marginal utility: x₁^(−2) = δ x₂^(−2).',
       ['x₁<sup>−2</sup> = δ x₂<sup>−2</sup> gives x₂ = √δ x₁ = 0.9 x₁.', 'x₁ + 0.9x₁ = K.', eq('x₁ = K/1.9, share 0.5263'), 'Stronger curvature than ln makes the plan smoother: ln would give 1/1.81 = 0.5525.'], check=1 / 1.9, tol=0.00005)

# ---------------------------------------------------------------- assignments
K.assign('pv', 'e', 'Present value of a stream',
         '<p>Write <code>present_value(payments, r)</code>. payments[0] arrives at the end of period 1, payments[1] at the end of period 2, and so on. Use δ = 1/(1 + r) and return the PV rounded to 2 decimals.</p>',
         '''
def present_value(payments, r):
    # your code here
    pass
''', [("present_value([200, 150, 300], 1/0.9 - 1)", 520.2), ("present_value([100, 100], 0)", 200.0), ("present_value([121], 0.1)", 110.0)],
         '''
def present_value(payments, r):
    d = 1 / (1 + r)
    return round(sum(x * d ** t for t, x in enumerate(payments, start=1)), 2)
''', 'Start the exponent at 1, since the first payment is one period away.', '<p>The first test is practice problem B. The third shows 121 next period is worth 110 today at 10%.</p>')
K.assign('plan', 'm', 'Optimal consumption plan',
         '<p>Write <code>ln_plan(K, d, T)</code> for u = ln x over T periods with discount factor d. The optimum gives period t (starting at 0) the share dᵗ ÷ (1 + d + … + d<sup>T−1</sup>). Return the list of amounts rounded to 3 decimals.</p>',
         '''
def ln_plan(K, d, T):
    # your code here
    pass
''', [("ln_plan(190, 0.9, 2)", [100.0, 90.0]), ("ln_plan(100, 0.9, 3)", [36.9, 33.21, 29.889]), ("ln_plan(30, 1, 3)", [10.0, 10.0, 10.0])],
         '''
def ln_plan(K, d, T):
    s = sum(d ** t for t in range(T))
    return [round(K * d ** t / s, 3) for t in range(T)]
''', 'Compute the sum of weights once, then scale.', '<p>With d = 1 the plan is flat: a perfectly patient agent spreads spending evenly.</p>')

K.must('Discount factor', 'δ = 1/(1 + r), 0 < δ < 1, patience not a choice. A after n periods is worth Aδⁿ. Practice B: PV = 520.2.')
K.must('Timing', 'Discount each piece by when it happens: R&D branch 10δ − 1, not (10 − 1)δ.')
K.must('ln consumption', '2 periods K/(1 + δ), δK/(1 + δ). 3 periods K, δK, δ²K over 1 + δ + δ². Equal discounted marginal utility.')
K.must('Corners', 'Linear u: (K, 0, 0). Convex u = x²: FOC finds the minimum, best is a corner. √x: x₁ = K/(1 + δ²), K = 181 gives 100, 81.')
K.must('Time consistency', 'Exponential: re-planning keeps x₂*, x₃*. Hyperbolic 1/(1 + kt) is time inconsistent.')

T = K.topic(
    slug='discounting-consumption', topic='discounting-consumption', step=(3, 'Decisions over time', 'aai-time', 'Plan several moves ahead: backward induction, discounting, consumption over time and the value of information.', 'College and masters'),
    title='Discounting and consumption over time', short='Discounting', badge='3.2', minutes=50,
    lead='Price future payments with a discount factor, split an income over two or three periods, and see when the best plan sits at a corner and why exponential plans never need revising.',
    desc='The bank interest derivation of δ, present value of streams, discounting inside the R&D tree, two and three period consumption with ln utility, the whiteboard derivation, diminishing marginal utility, linear and convex utility corners, time consistency, hyperbolic discounting, and practice problems B and D.',
    summary='Discount factors and present value, optimal consumption with ln and √x, corner solutions, and the time consistency of exponential discounting.',
    keywords=['discount factor', 'present value', 'consumption smoothing', 'time consistency', 'hyperbolic discounting', 'corner solution', 'first order conditions'],
    recap='<p>A payment n periods away is worth δⁿ of its face value. Concave utility spreads spending in the ratio 1 : δ : δ², while linear or convex utility puts it all in one period.</p>')
