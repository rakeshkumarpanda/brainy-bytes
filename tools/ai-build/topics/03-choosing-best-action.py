# Chapter 1.3: choosing the best action. Source: lecture 1 (rational choice assumptions, v(a) = u(c(a)), arg max and
# ties, the regression loss link, maximizing against satisficing), lecture 2 (the INOX and PVR movie decision tree with
# walking costs) and lecture 3 (problem 1.6 fruit trees with and without the variety preference, problem 1.7 city
# parks with the square root benefit, the budget cap, and the corner solution when the benefit changes).
from cvkit import Kit, fx, fxs, frac, sqrt, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('movie', r'''
# The movie problem: utility of the film minus 1 per mile walked
films = {"INOX": [("Aliens", 6), ("Blade Runner", 5), ("Casablanca", 4)],
         "PVR":  [("Doctor Strange", 3), ("Gone with the Wind", 2), ("The Matrix", 1)]}
miles = {"INOX": 1, "PVR": 3}
best = None
for theatre, shows in films.items():
    for film, u in shows:
        net = u - miles[theatre]
        print(f"{theatre:5} {film:20} {u} - {miles[theatre]} = {net}")
        if best is None or net > best[2]:
            best = (theatre, film, net)
print("best plan:", best)
''')

K.code('fruit', r'''
# Problem 1.6: expenditure change for every way of planting at most two trees
from itertools import combinations_with_replacement
trees = {"A": (100, 130), "O": (70, 90), "P": (120, 145)}   # (maintenance, food bill reduction)

def change(plan, variety):
    total, seen = 0, set()
    for t in plan:
        cost, save = trees[t]
        if variety and t in seen:
            save = save / 2              # a second tree of the same kind saves only half
        seen.add(t)
        total += cost - save
    return total

for variety in (False, True):
    plans = [()] + [p for k in (1, 2) for p in combinations_with_replacement("AOP", k)]
    res = {"".join(p) or "none": change(p, variety) for p in plans}
    best = min(res, key=res.get)
    print("variety" if variety else "plain  ", res, " best:", best, res[best])
''')

K.code('parks', r'''
# Problem 1.7: v(c) = sqrt(k c) - c / 80 with c between 0 and the cap
import math
cap = 0.05 * 20_000_000
for k in (400, 1600):
    stationary = (40 * math.sqrt(k)) ** 2          # from v'(c) = sqrt(k) / (2 sqrt(c)) - 1/80 = 0
    best = min(stationary, cap)
    value = math.sqrt(k * best) - best / 80
    print(f"k={k}: stationary point {stationary:,.0f}, feasible best {best:,.0f}, value {value:,.0f}")
''')

K.lesson('rational', 'From preferences to the best action', f'''
<h3>The biggest number wins</h3>
<p>You know what you can do. You know what comes out in each case. And you have a number for each outcome. Now choosing is no longer an art. You look for the action whose outcome has the biggest number.</p>
{fxs(
    fx('Value of an action', '<i>v</i>(<i>a</i>) = <i>u</i>( <i>c</i>(<i>a</i>) )', 'First find the consequence, then score it.', key=True),
    fx('Rational choice', '<i>a</i>* ∈ arg max<sub><i>a</i> ∈ <i>A</i></sub> <i>v</i>(<i>a</i>) &nbsp; ⟺ &nbsp; <i>v</i>(<i>a</i>*) ≥ <i>v</i>(<i>a</i>) for every <i>a</i>', 'arg max is a set. If two actions tie for the top, both are rational.', key=True))}
<p>The value of an action comes in two steps, and one has to read the formula from the inside to the outside. c(a): what comes out if I do a? u of it: how much do I like that? The sign arg max is worth a moment. &ldquo;Max&rdquo; would be the biggest number itself. &ldquo;Arg max&rdquo; is the action at which it occurs. If somebody asks how tall the tallest person in the room is, you say 1.94 metres. If they ask who it is, you say Peter. Arg max is Peter.</p>
{note('The transcript sometimes wrote v(a*) &gt; v(a) for every other a. That strict version only fits when the best action is unique. With ties the right condition is ≥.', 'warn')}
<p>And if two are equally tall? Then arg max has two names in it, and whichever you take, you have done nothing wrong. This is what the note is about.</p>
<h3>The best or good enough</h3>
<p>Hardly anybody really does it like that. If you need a new pair of trousers, you do not try on all the trousers in the city. You go into a shop, and if a pair fits, is not too expensive and does not itch, you buy it.</p>
{table(['', 'Maximizing', 'Satisficing'], [
    ['Rule', 'Pick an action in arg max v', 'Pick any action with v(a) ≥ T, an aspiration level'],
    ['Search', 'Must compare everything', 'Can stop at the first good enough action'],
    ['Used', 'Throughout this course', 'Herbert Simon\'s model of real human choice under limited time']])}
<p>This is called satisficing, a word made up from &ldquo;satisfy&rdquo; and &ldquo;suffice&rdquo;. It comes from Herbert Simon, who received a Nobel prize for it, among other things. It is not lazier, it is often cleverer, because looking costs something too. In this course we nevertheless look for the best. But keep the other possibility in mind. Whoever builds a program for real people should know that they stop at the first good thing.</p>
<h3>What a learning program has to do with it</h3>
{fxs(fx('Loss as negative utility', 'min (<i>y</i> − <i>ŷ</i>)² ⟺ max −(<i>y</i> − <i>ŷ</i>)²', 'Minimizing a loss and maximizing its negative pick the same answer.'))}
<p>If a program learns to guess the price of a flat, one tells it: keep your mistake small. That is the same as: choose the setting with the biggest value, where value means &ldquo;minus the mistake&rdquo;. So learning is choosing, only among an enormous number of settings. And something important follows from this. If one changes how mistakes are counted, another setting becomes the best. The program has not become more stupid or cleverer. It has got a different taste.</p>
''', kw=['rational choice', 'arg max', 'action value', 'satisficing', 'maximizing', 'loss function', 'regression', 'Herbert Simon'])

K.lesson('trees', 'Decision trees: the movie problem', f'''
<h3>Drawing the choice</h3>
<p>If there are several decisions one after another, words soon become confusing. Then one draws a tree, on its side. At each fork one decides something. At the ends, the leaves, there is what comes out, with its number.</p>
<p>The example comes from the lecture. There are two cinemas. INOX is one mile away and shows Aliens, Blade Runner and Casablanca. PVR is three miles away and shows Doctor Strange, Gone with the Wind and The Matrix. Somebody likes the films in alphabetical order, the first gets a 6, the last a 1. And walking is a nuisance: each mile costs one point.</p>
{viz('movie')}
<p>In the animation you can turn everything. Set the cost per mile to 0, then only the film counts. Then move INOX eight miles away. Suddenly the worse cinema wins, although its films have stayed exactly the same. That is because what one gets is not the film. One gets the film and the walk.</p>
{steps('Solve it with walking costs of 1 per mile', [
    'Without walking, the best leaf is Aliens with utility 6, at INOX.',
    'Net payoff = film utility − miles walked.',
    'INOX: Aliens 6 − 1 = 5, Blade Runner 4, Casablanca 3.',
    'PVR: Doctor Strange 3 − 3 = 0, Gone with the Wind −1, The Matrix −2.',
    eq('Best: go to INOX and watch Aliens, net payoff 5')])}
{code('movie')}
<p>The program goes through all six leaves. <code>net = u - miles[theatre]</code> is the number on the leaf. It always remembers the best so far, <code>best</code>. That is the whole art. The best plan is INOX with Aliens, 5 points.</p>
<p>Look at the values for PVR: 0, −1, −2. The last two are negative. That means: compared with staying at home, which would be worth 0, one would be worse off. But staying at home was not on the list. That is a mistake that people make more often than wrong calculations. They choose the best from a list on which the best was missing.</p>
{scene('route planning', '<p>A navigation app builds the same kind of tree. Each junction is a decision node, each road a branch, and each arrival a leaf scored by minus the travel time. The cost of walking in the movie problem is the cost of a longer route here.</p>')}
''', kw=['decision tree', 'decision node', 'leaf', 'movie problem', 'INOX', 'PVR', 'walking cost'])

K.lesson('fruit', 'Problem 1.6: the fruit trees', f'''
<h3>The two trees in the garden</h3>
<p>A family wants to plant fruit trees, two at most. A tree costs money, for fertiliser and cutting. But it also saves money, because one does not have to buy as much fruit.</p>
{table(['Tree', 'Maintenance', 'Food bill reduction', 'Net change per tree'], [
    ['Apple', '$100', '$130', '−30'], ['Orange', '$70', '$90', '−20'], ['Pear', '$120', '$145', '−25']])}
{fxs(
    fx('Spending after a plan', '<i>u</i>(plan) = <i>X</i> + Σ maintenance − Σ reduction', 'X is what you spend with no trees. A smaller number is better.', key=True),
    fx('Variety version', 'second tree of the same kind saves only half', 'Part (d) of the problem. Mixed pairs keep the full saving.'))}
<p>Here less is better, for it is about spending. That trips many people up. If you want to use &ldquo;the biggest number wins&rdquo;, put a minus in front of it. The X in the formula is what the family spends anyway. It is the same in all cases, so it does not matter for the decision. This is a small general rule: what is the same everywhere can be left out when choosing.</p>
{steps('Part (a) and (b): list every action and its spending', [
    'Actions: none, A, O, P, AA, OO, PP, AO, AP, OP. That is 10, since order does not matter.',
    'Single trees: A gives X − 30, O gives X − 20, P gives X − 25.',
    'Pairs: AA = X − 60, OO = X − 40, PP = X − 50, AO = X − 50, AP = X − 55, OP = X − 45.',
    eq('Lowest spending is X − 60: plant two apple trees')])}
<p>First make a complete list. No tree, one of the three kinds, two of the same, two different ones. Ten possibilities. Then calculate each. Whoever begins to calculate before the list is complete almost always forgets &ldquo;none&rdquo; or &ldquo;two of the same&rdquo;.</p>
<p>Two apple trees win. That is no surprise, for the apple saves the most per tree, and if the second one saves as much as the first, one takes the best twice.</p>
<h3>But who wants to eat that many apples</h3>
<p>And that is exactly where it is not true in real life. The first apple tree brings pies and stewed apples. With the second one, buckets of apples are standing in the cellar, and the neighbours close their door when they see one coming. So in the last part of the task a second tree of the same kind only saves half.</p>
{steps('Part (d): a second tree of the same kind saves half', [
    'AA: maintenance 200, saving 130 + 65 = 195, so X + 5.',
    'OO: maintenance 140, saving 90 + 45 = 135, so X + 5.',
    'PP: maintenance 240, saving 145 + 72.5 = 217.5, so X + 22.5.',
    'Mixed pairs and single trees do not change: AP is still X − 55.',
    eq('Lowest spending is now X − 55: plant one apple and one pear')])}
<p>Now two apple trees even cost more than none. An apple tree and a pear tree win. Economists call this diminishing marginal utility: the second of the same is worth less than the first. The second scoop of ice cream, the third pair of black shoes.</p>
{viz('fruit')}
<p>Turn the last slider from 1 to 0.5, slowly. At some point the best plan jumps from &ldquo;two apples&rdquo; to &ldquo;apple and pear&rdquo;. Look for this point. There the two are equally good, and at such places it is worth finding out the numbers more precisely.</p>
{code('fruit')}
<p>The two lines of the output are the same ten plans under two assumptions. In the program the whole difference is one line: <code>if variety and t in seen: save = save / 2</code>.</p>
{note('A change in the payoff structure changed the rational choice. Nothing about the person\'s rationality changed, only the numbers on the leaves.', 'tip')}
''', kw=['problem 1.6', 'fruit trees', 'apple', 'orange', 'pear', 'variety', 'diminishing returns', 'expenditure'])

K.lesson('parks', 'Problem 1.7: how much to spend on parks', f'''
<h3>When one cannot write a list</h3>
<p>Up to now there were six leaves or ten plans. But if a city asks &ldquo;how much money for the parks?&rdquo;, every amount between zero and a million is an answer. Nobody can write that down.</p>
<p>Think of watering a flowerpot. No water at all: bad. A little: much better. More: a bit better still. A bucketful: the plant is standing in a swamp. So there is a hill, and we are looking for the top of it.</p>
{fxs(
    fx('Benefit', '<i>v</i>(<i>c</i>) = ' + sqrt('400<i>c</i>') + ' − ' + frac('<i>c</i>', '80') + ' = 20' + sqrt('<i>c</i>') + ' − ' + frac('<i>c</i>', '80'), 'The action set is the interval A = [0, 1,000,000]. It is continuous, so we cannot list the actions, we must use calculus.', key=True),
    fx('First order condition', '<i>v</i>′(<i>c</i>) = ' + frac('10', sqrt('<i>c</i>')) + ' − ' + frac('1', '80') + ' = 0', 'Marginal benefit equals marginal cost.', key=True),
    fx('Second order condition', '<i>v</i>″(<i>c</i>) = −5 <i>c</i><sup>−3/2</sup> &lt; 0', 'v is strictly concave, so a stationary point inside the interval is the unique maximum.'))}
<p>The benefit grows with the square root. That means: the first euros bring a lot, the later ones less and less. The costs grow in a straight line, each euro hurts the same. At the beginning the benefit of an extra euro is bigger than what it costs. At some point it is smaller. The top is exactly in between, where the next euro brings just as much as it costs. This is what v′ = 0 says. It is the place where the hill is flat.</p>
<p>The second derivative checks that it is a hill and not a valley. In a valley it is flat too.</p>
{steps('Part (b): solve with √(400c)', [
    'Set 10 / √c = 1/80.',
    'Then √c = 800.',
    'Square both sides: c = 640,000.',
    '640,000 lies inside [0, 1,000,000], and v is concave, so this is the maximum.',
    eq('c* = $640,000 and v(c*) = 20 × 800 − 8,000 = 8,000')])}
<p>640,000 dollars. That is less than what is allowed. So the city should not spend everything it is allowed to spend. This surprises many people. &ldquo;If we&rsquo;ve got the money, let&rsquo;s use it.&rdquo; But the last 360,000 would bring less than they cost.</p>
{steps('Part (c): the benefit changes to √(1600c)', [
    'Now v(c) = 40√c − c/80 and v′(c) = 20/√c − 1/80.',
    'Setting v′ = 0 gives √c = 1,600, so c = 2,560,000.',
    'That is more than the legal cap of 1,000,000, so it is not allowed.',
    'v is concave and its peak lies to the right of the cap, so v is increasing on the whole interval.',
    eq('c* = $1,000,000, a corner solution')])}
<p>Now the parks have become more valuable, and the top of the hill lies at 2.56 million. But the law says: a million at most. What now? You are standing on a hillside, and there is a fence. The top is behind it. Then the best place is right at the fence. This is called a corner solution.</p>
{viz('parks')}
<p>Take the first tip and then the second, and watch how the top moves past the orange line. Then switch on the slopes. At the top the two are equal. At the fence they are not: there one more euro would still bring more than it costs. If somebody from the city says &ldquo;the limit hurts us&rdquo;, they mean this difference.</p>
{code('parks')}
<p><code>min(stationary, cap)</code> is the line that takes care of the fence. If the top lies before it, take the top. If it lies behind it, take the fence.</p>
{deep('The recipe for a one variable problem on an interval', '<p>To maximize v(c) on [L, U]: find every c with v′(c) = 0 inside the interval, then evaluate v at those points and at both ends L and U, and keep the largest. The second derivative tells you whether a stationary point is a peak (v″ &lt; 0) or a valley (v″ &gt; 0). For concave v the answer is the stationary point clipped to the interval: min(max(c₀, L), U).</p>')}
<p>The recipe in the box is for everything of this kind: look at the flat places, look at both ends, and take the biggest. Whoever forgets the ends will be wrong as soon as there is a fence.</p>
<h3>How one checks a result without a computer</h3>
<p>After such a calculation one should not simply believe the number. There are three quick tests, and they fit every task of this kind. The first: go a step to each side. If 640,000 is the best amount for the parks, then 630,000 and 650,000 must both be a little worse. The root of 400 times 630,000 is about 15,875, minus 7,875 is just under 8,000. The root of 400 times 650,000 is about 16,125, minus 8,125, again just under 8,000. Both are a hair&rsquo;s breadth below 8,000. That fits.</p>
<p>The second: think about the extremes. If the city spends nothing, the benefit is 0. If it spends the whole million, it is 20,000 minus 12,500, that is 7,500, clearly less than 8,000. So the best really does lie in between.</p>
<p>The third: change one of the numbers in your head and ask in which direction the result ought to go. If the benefit becomes bigger, one should spend more. In the second part of the task that is exactly what happens, 2.56 million instead of 640,000. If a calculation says the opposite, there is a sign the wrong way round somewhere. These three tests take one minute, and they find most of the mistakes that people make in exams.</p>
{ladder(
    '<p>Write down every choice, work out what each one gives you, and pick the one that gives the most. If there are too many choices to list, use a graph or calculus to find the top.</p>',
    '<p>v(a) = u(c(a)) and a* ∈ arg max v. Discrete problems are solved by listing or by a decision tree. Continuous ones are solved with v′ = 0, a check of v″, and a comparison with the boundary.</p>',
    '<p>With constraints, the Karush Kuhn Tucker conditions generalize the boundary check: at a corner the derivative need not be zero, but its sign must point out of the feasible set. Concavity turns these necessary conditions into sufficient ones.</p>',
    '<p>Bounded rationality asks what to do when computing arg max is itself costly. Satisficing, anytime algorithms and the value of computation in metareasoning (Russell and Wefald) treat thinking time as one more action with a cost.</p>')}
''', kw=['problem 1.7', 'city parks', 'square root', 'first order condition', 'concave', 'corner solution', 'budget constraint', 'marginal benefit'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
{scene('choosing how many hours to study', '<p>Each extra hour of study raises your score, but tiredness grows too. If the benefit of x hours is 10x − x², the first hours help a lot and later hours help less, until extra hours start to hurt. The best plan sits where one more hour adds nothing.</p>')}
{steps('Work it out: maximise u(x) = 10x − x² for 0 ≤ x ≤ 8', ['Derivative u′(x) = 10 − 2x, zero at x = 5.', 'Second derivative −2 < 0, so x = 5 is a maximum: u(5) = 25.', 'Check the ends: u(0) = 0 and u(8) = 80 − 64 = 16.', eq('Best action x = 5 with value 25')])}
<p>The study hours are the same hill with other numbers. In the fifth hour one more hour no longer brings anything. In the eighth one would be better off with two hours fewer. Many people only notice this the next morning.</p>
<h3>A second example: the gata bakery in Gyumri</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Anahit bakes gata, a sweet flat bread with a filling of butter and sugar, in a tiny shop in Gyumri. She has one oven. Four trays fit into it per morning. Every day she makes four, and every day she has the feeling that she could do more.</p>
<p>Her nephew Davit works out with her what a day brings. The more she bakes, the cheaper she has to sell the last ones, because the street only has so many hungry people in the morning. For x trays they arrive at 24x − 2x² thousand dram. With one tray that is 22. With four 64. &ldquo;So more is better,&rdquo; says Anahit. &ldquo;Up to now, yes,&rdquo; says Davit.</p>
<p>An uncle offers her his old oven, a big one, eight trays. It costs only the transport. Anahit is delighted. In the first week she fills it. Eight trays every morning, she gets up at three. On Saturday she counts the money. &ldquo;64,&rdquo; she says. She counts again. &ldquo;That&rsquo;s exactly the same as before.&rdquo;</p>
<p>Davit takes the slip and calculates everything that they had never written down, because it had not been possible. Five: 70. Six: 72. Seven: 70. Eight: 64. &ldquo;You&rsquo;ve run over the hill,&rdquo; he says. &ldquo;And down the other side.&rdquo; Anahit looks at the oven. &ldquo;But it&rsquo;s big,&rdquo; she says. &ldquo;It wants to be filled.&rdquo; &ldquo;The oven doesn&rsquo;t want anything.&rdquo;</p>
<p>The next week she makes six. She sleeps an hour longer, and there is most in the till on every single day. The two empty shelves in the oven bother her for a while. Then she puts the tea glasses in them to warm them up.</p>
<p>In the autumn a school wants to buy gata as well. &ldquo;Now the hill has moved,&rdquo; says Davit. They calculate again, now it is 40x − 2x², and the top is at ten. &ldquo;Ten won&rsquo;t fit in,&rdquo; says Anahit. &ldquo;No. So now you fill it. Eight.&rdquo; &ldquo;So that was right after all, what I did in the first week?&rdquo; &ldquo;It was right for a different street,&rdquo; says Davit.</p>
<p>At the New Year he asks her whether she would buy a third oven. She does not say yes or no. She fetches the slip. &ldquo;What does the ninth tray bring me?&rdquo; she asks. He works it out: from eight to nine, from 192 to 198. &ldquo;Six,&rdquo; says Anahit. &ldquo;Then the oven may not cost more than six a day.&rdquo;</p>
<h3>When one only guesses the numbers</h3>
{deep('the analysis', '<p>The Weierstrass theorem guarantees a best action when the value function is continuous and the action set is closed and bounded, as with 0 ≤ x ≤ 8. On an open set such as 0 < x < 1 with u(x) = x there is no best action, only better and better ones. If u is concave, any point where the derivative is zero is a global maximum, which is why economists like concave payoffs.</p>')}
{deep('the research view', '<p>The optimiser’s curse (Smith and Winkler 2006): when you pick the action with the highest estimated value and the estimates are noisy, the chosen estimate is biased upwards. In reinforcement learning the same effect makes Q-learning overestimate values, and double Q-learning (van Hasselt 2010) fixes it by choosing the action with one estimate and scoring it with another.</p>')}
<p>There is a trap that does not come up with Anahit, because she really counted her money. Usually one only has estimates. Suppose you look at twenty flats and take the one with the most beautiful description. Then you are disappointed. That is not bad luck. The one with the most beautiful description is probably also the one with the most exaggerated description. Whoever takes the biggest of many uncertain numbers always takes along a bit of luck. This is called the optimiser&rsquo;s curse, and the learning programs from the chapter on Q-learning suffer from it as well. The remedy is simple: let one estimate choose, and have it checked by a second one that knows nothing about the first.</p>
{note('Setting the derivative to zero is not enough. Check the second derivative and the end points of the allowed range.', 'warn')}
<h3>The possibility that nobody has written down</h3>
<p>In all the examples so far the list of actions fell from the sky. In real life making the list is often the bigger half of the work. A couple argues about whether to spend the holidays at the sea or in the mountains. They compare prices, weather and distances for a whole evening. The next morning the daughter asks whether one could not go to the sea for one week and to the mountains for the other. It was not on the list.</p>
<p>That is why experienced people do something at the beginning that looks like a waste of time. They ask: &ldquo;What if both of these possibilities were forbidden? What would we do then?&rdquo; The answer to that is often the best of all. And they always add two lines to every list: &ldquo;do nothing&rdquo; and &ldquo;wait&rdquo;. Neither costs much to write down, and from time to time one of them wins. A program cannot do this. It finds the biggest number among those it has been given, quickly and without a mistake. Whether the right thing was among them at all is up to the person who wrote the list.</p>
<h3>A wrong belief: one should use up what one is allowed to use</h3>
<p>An oven for eight trays, a budget of a million, ten days of holiday entitlement for a course. A limit says how far one may go. It says nothing about how far one should go. The two only have something to do with each other if the top of the hill lies behind the fence. In all the other cases the fence is just standing there.</p>
<h3>What you should take with you</h3>
<p>The best action is the one whose outcome has the biggest number, and if several are equally big, each of them is right. If there are few possibilities, write all of them down, including &ldquo;nothing&rdquo;. If there are several decisions, draw a tree. If the possibilities are a line, look for the place where one more brings exactly as much as it costs, and do not forget the ends. A limit is only the best answer if the top lies behind it. And whoever chooses the best of many estimates will probably be a little disappointed.</p>
<p>Something for today: find something of which you always take the maximum, the biggest portion, the full washing machine, the longest screen time. Imagine one step less and one step more, and say honestly on which side of the hill you are standing.</p>
''', kw=['argmax', 'Weierstrass', 'concavity', 'optimiser curse', 'double Q-learning'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In the movie problem with walking costs, which plan is best?', ['PVR, Doctor Strange', 'INOX, Aliens', 'INOX, Casablanca', 'Stay home'], 1,
       'Utility minus miles.', 'Aliens at INOX gives 6 − 1 = 5, the largest net payoff.')
K.quiz('e', 'In a decision tree, leaves stand for', ['Choices', 'Outcomes with their payoffs', 'Probabilities', 'Agents'], 1,
       'Where the paths end.', 'Each leaf is a final outcome with its payoff.')
K.quiz('e', 'arg max v(a) is', ['The largest value of v', 'The set of actions that reach the largest value', 'The smallest action', 'Always a single action'], 1,
       'arg returns the input.', 'max gives the value, arg max gives the actions that achieve it. It can contain ties.')
K.quiz('e', 'In problem 1.6 without variety preference, the best plan is', ['AP', 'AA', 'OO', 'PP'], 1,
       'Apple saves the most per tree.', 'AA gives X − 60.')
K.quiz('m', 'With the variety preference, the best plan becomes', ['AA', 'AP', 'OP', 'P alone'], 1,
       'Same kind pairs now lose money.', 'AA and OO give X + 5 and PP gives X + 22.5. AP stays at X − 55, the lowest.')
K.quiz('m', 'Problem 1.7 part (b) gives c* =', ['$400,000', '$640,000', '$800,000', '$1,000,000'], 1,
       '√c = 800.', 'Solving 10/√c = 1/80 gives c = 640,000.')
K.quiz('m', 'Why is the answer to part (c) of problem 1.7 $1,000,000?', ['It is the stationary point', 'The stationary point 2,560,000 is above the cap and v rises up to the cap', 'v is convex', 'Benefits are linear'], 1,
       'Check feasibility.', 'When the unconstrained peak lies outside the interval, the best feasible point is the nearest boundary.')
K.quiz('m', 'A satisficing agent', ['Always finds the best action', 'Stops at an action that meets an aspiration level', 'Never chooses', 'Picks at random'], 1,
       'Good enough.', 'Satisficing accepts any action with v(a) ≥ T.')
K.quiz('h', 'Minimizing squared error is the same as maximizing', ['(y − ŷ)²', '−(y − ŷ)²', '|y − ŷ|', 'ŷ'], 1,
       'Flip the sign.', 'Minimizing L and maximizing −L pick the same ŷ.')
K.quiz('h', 'How many actions are there in problem 1.6 part (a)?', ['6', '9', '10', '12'], 2,
       'None, three singles, six pairs.', '1 + 3 + 6 = 10, since AO and OA are the same plan.')
K.quiz('h', 'v″(c) = −5c^(−3/2) in problem 1.7 tells us', ['v is convex', 'v is strictly concave so the stationary point is a maximum', 'v has no maximum', 'v is linear'], 1,
       'Sign of the second derivative.', 'Negative second derivative means concave, so the first order condition gives a maximum.')
K.quiz('x', 'If v is concave on [L, U] and v′(c₀) = 0 at some real c₀, the maximizer is', ['c₀ always', 'min(max(c₀, L), U)', 'L', 'U'], 1,
       'Clip to the interval.', 'For concave v, the peak is c₀ when it is feasible, and otherwise the nearest end.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Movie problem: INOX is 1 mile away and Blade Runner has utility 5. What is its net payoff?', '4', 'Utility minus miles.',
       ['Net payoff = utility − cost per mile × miles.', '= 5 − 1 × 1.', eq('= 4')], check=4)
K.calc('e', 'Movie problem: what is the net payoff of The Matrix at PVR?', '-2', 'PVR is 3 miles away.',
       ['u(The Matrix) = 1.', 'Walking cost = 3.', eq('1 − 3 = −2')], check=-2)
K.calc('e', 'Problem 1.6: by how much does one orange tree change spending?', '-20', 'Maintenance minus reduction.',
       ['Maintenance adds 70.', 'Food bill falls by 90.', eq('70 − 90 = −20, so spending is X − 20')], check=-20)
K.calc('m', 'Problem 1.6: what is the spending change for the plan AP?', '-55', 'Add both trees.',
       ['Maintenance: 100 + 120 = 220.', 'Reduction: 130 + 145 = 275.', eq('220 − 275 = −55')], check=-55)
K.calc('m', 'Problem 1.6 with the variety preference: what is the change for PP?', '22.5', 'The second pear saves half.',
       ['Maintenance: 240.', 'Reduction: 145 + 72.5 = 217.5.', eq('240 − 217.5 = +22.5')], check=22.5)
K.calc('m', 'Problem 1.7: what is the maximum park spending in dollars?', '1000000', '5% of 20 million.',
       ['Budget = 20,000,000.', 'Cap = 0.05 × budget.', eq('= 1,000,000')], check=1000000)
K.calc('m', 'Problem 1.7 part (b): what is the benefit v(c*) at c* = 640,000?', '8000', 'v = 20√c − c/80.',
       ['√640,000 = 800, so 20 × 800 = 16,000.', '640,000 ÷ 80 = 8,000.', eq('v = 16,000 − 8,000 = 8,000')], check=8000)
K.calc('h', 'Problem 1.7 part (c): what is v at the cap, with v(c) = 40√c − c/80?', '27500', 'c = 1,000,000.',
       ['√1,000,000 = 1,000, so 40 × 1,000 = 40,000.', '1,000,000 ÷ 80 = 12,500.', eq('v = 40,000 − 12,500 = 27,500')], check=27500)
K.calc('h', 'For v(c) = √(kc) − c/80, the stationary point is c₀ = 1600k. For which k does c₀ hit the $1,000,000 cap exactly?', '625', 'Solve 1600k = 1,000,000.',
       ['v′(c) = √k / (2√c) − 1/80 = 0 gives √c = 40√k.', 'So c₀ = 1600k.', eq('1600k = 1,000,000 gives k = 625')], check=625)
K.calc('h', 'With walking cost m per mile, for which m are INOX Aliens and PVR Doctor Strange equally good? INOX is 1 mile, PVR 3 miles.', '-1.5', 'Set 6 − m = 3 − 3m.',
       ['INOX Aliens: 6 − m.', 'PVR Doctor Strange: 3 − 3m.', '6 − m = 3 − 3m gives 2m = −3.', eq('m = −1.5, a negative cost'), 'So for every real walking cost m ≥ 0, INOX wins. PVR wins only if walking were a pleasure worth more than 1.5 per mile.'], check=-1.5)
K.calc('x', 'Satisficing on the 10 fruit plans (plain version) in the order none, A, O, P, AA, OO, PP, AO, AP, OP with aspiration "save at least 40". Which position is chosen?', '5', 'Stop at the first plan with change ≤ −40.',
       ['Changes in order: 0, −30, −20, −25, −60, −40, −50, −50, −55, −45.', 'The first one at or below −40 is AA in position 5.', eq('Satisficing picks position 5, AA'), 'Here it happens to match the maximizer, but with the variety rule the first good enough plan is AO (−50), not the best AP (−55).'], check=5)

# ---------------------------------------------------------------- assignments
K.assign('argmax', 'e', 'All the best actions',
         '<p>Write <code>best_actions(v)</code> that takes a dictionary from action to value and returns the sorted list of every action that reaches the largest value.</p>',
         '''
def best_actions(v):
    # your code here
    pass
''', [("best_actions({'a1': 5, 'a2': 10, 'a3': 7})", ['a2']), ("best_actions({'x': 3, 'y': 3, 'z': 1})", ['x', 'y']), ("best_actions({'only': -4})", ['only'])],
         '''
def best_actions(v):
    m = max(v.values())
    return sorted(a for a, val in v.items() if val == m)
''', 'Find the maximum first, then keep every action equal to it.', '<p>arg max is a set. The second test shows a tie, where both actions are rational.</p>')
K.assign('trees', 'm', 'The fruit tree planner',
         '<p>Write <code>best_plan(trees, variety)</code>. trees maps a letter to (maintenance, reduction). Plans are none ("") and every multiset of one or two trees, written as sorted letters such as "AP". With variety True, a second tree of the same kind saves half. Return (plan, change) for the lowest change, with change rounded to 2 decimals.</p>',
         '''
def best_plan(trees, variety):
    # your code here
    pass
''', [("best_plan({'A': (100, 130), 'O': (70, 90), 'P': (120, 145)}, False)", ['AA', -60]),
      ("best_plan({'A': (100, 130), 'O': (70, 90), 'P': (120, 145)}, True)", ['AP', -55]),
      ("best_plan({'X': (50, 40)}, False)", ['', 0])],
         '''
from itertools import combinations_with_replacement

def best_plan(trees, variety):
    plans = [""] + ["".join(p) for k in (1, 2) for p in combinations_with_replacement(sorted(trees), k)]
    def change(plan):
        total = 0
        for i, t in enumerate(plan):
            cost, save = trees[t]
            if variety and t in plan[:i]:
                save = save / 2
            total += cost - save
        return round(total, 2)
    best = min(plans, key=change)
    return [best, change(best)]
''', 'Use itertools.combinations_with_replacement for the pairs and remember the empty plan.',
         '<p>The third test has a tree that costs more than it saves, so planting nothing is best.</p>')

K.must('Rational choice', 'v(a) = u(c(a)). a* ∈ arg max v, i.e. v(a*) ≥ v(a) for all a. Ties are all rational.')
K.must('Movie tree', 'Utilities 6 to 1, minus 1 per mile. INOX 1 mile, PVR 3. Best: INOX Aliens, net 5.')
K.must('Fruit trees 1.6', 'Plain: AA at X − 60. Second same tree saves half: AA, OO become X + 5, PP X + 22.5, best AP at X − 55.')
K.must('Parks 1.7', 'v = √(400c) − c/80 gives √c = 800, c* = 640,000 under the 1,000,000 cap. With √(1600c) the peak 2,560,000 is infeasible, so c* = 1,000,000.')
K.must('Other ideas', 'Satisficing picks the first v ≥ T. Minimizing loss = maximizing −loss. Check feasibility and boundaries.')

T = K.topic(
    slug='choosing-best-action', topic='choosing-best-action', step=(1, 'Rational choice', 'aai-choice', 'Turn choice into mathematics: preferences, utility functions and picking the best action when outcomes are certain.', 'School and college'),
    title='Choosing the best action', short='Best action', badge='1.3', minutes=50,
    lead='Put preferences to work: solve the movie decision tree, the fruit tree problem 1.6 and the city parks problem 1.7, and learn when the best choice sits at a boundary.',
    desc='The rational individual, arg max and ties, maximizing against satisficing, loss as negative utility, decision trees with the INOX and PVR movie example, problem 1.6 with and without variety, problem 1.7 with calculus, concavity and the corner solution.',
    summary='Rational choice as arg max, decision trees, the movie, fruit tree and city park problems, and constrained optimization on an interval.',
    keywords=['rational choice', 'arg max', 'decision tree', 'problem 1.6', 'problem 1.7', 'corner solution', 'satisficing', 'optimization'],
    recap='<p>Score each action by its outcome and pick the highest. With few actions, list them or draw a tree. With a continuum, set the derivative to zero and then check the result is allowed.</p>')
