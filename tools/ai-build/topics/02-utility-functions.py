# Chapter 1.2: utility functions. Source: lecture 1 (utility as a real number per outcome, representation
# x ⪰ y iff u(x) >= u(y), the OCR note on equality, ordinal against cardinal utility, increasing transformations,
# utility is not money, existence for finite X with complete and transitive preferences, the construction proof by
# top ranked classes, why a best outcome exists, ties at the top, n! strict rankings and the 20! remark).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('construct', r'''
# Build a utility function from a ranking by peeling off the best class again and again
weak = {("A","A"),("B","B"),("C","C"),("D","D"),
        ("A","B"),("A","C"),("A","D"),("B","D"),("C","D"),("B","C"),("C","B")}
left = ["A", "B", "C", "D"]
classes = []
while left:
    top = [x for x in left if all((x, y) in weak for y in left)]   # best among what is left
    classes.append(top)
    left = [x for x in left if x not in top]

u = {}
for level, cls in enumerate(classes):
    for x in cls:
        u[x] = len(classes) - level                 # best class gets the largest number
print("classes from best to worst:", classes)
print("utility:", u)
''')

K.code('transform', r'''
# Any strictly increasing transformation keeps the ranking, so it represents the same preference
import math
u = {"A": 10, "B": 5, "C": 5, "D": 1}
for name, f in [("2u + 7", lambda t: 2 * t + 7), ("u cubed", lambda t: t ** 3),
                ("log u", math.log), ("-u", lambda t: -t)]:
    v = {x: round(f(t), 3) for x, t in u.items()}
    same = all((u[x] >= u[y]) == (v[x] >= v[y]) for x in u for y in u)
    print(name.ljust(7), v, " same ranking:", same)
''')

K.lesson('represent', 'A number for every outcome', f'''
<h3>Twenty kinds of tea</h3>
<p>In a tea shop there are twenty tins on the shelf. If you wanted to know which is your favourite and only ever compared two, you would be busy for a while. For all the pairs there would be 190 questions. You would do it differently. You would taste each once and write a number on the tin with a pencil. Then you no longer compare anything. You look for the biggest number.</p>
<p>This is a utility function. It gives each outcome one number, in such a way that bigger means better. From many comparisons it makes a list that can be sorted.</p>
{fxs(
    fx('Utility function', '<i>u</i> : <i>X</i> → ℝ', 'A score for each outcome. It may stand for satisfaction, value, benefit or happiness. It is not money unless the model says so.'),
    fx('Representation', '<i>x</i> ⪰ <i>y</i> ⟺ <i>u</i>(<i>x</i>) ≥ <i>u</i>(<i>y</i>)', 'u represents ⪰ when the order of the numbers is exactly the order of the preference.', key=True),
    fx('The two consequences', '<i>x</i> ≻ <i>y</i> ⟺ <i>u</i>(<i>x</i>) &gt; <i>u</i>(<i>y</i>), &nbsp; <i>x</i> ∼ <i>y</i> ⟺ <i>u</i>(<i>x</i>) = <i>u</i>(<i>y</i>)', 'Strict preference matches a strictly larger number, and a tie matches equal numbers.'))}
<p>The second box is the condition, and it goes in both directions. If Darjeeling is at least as good as Assam for you, then the number on the Darjeeling must be at least as big. And the other way round: if its number is at least as big, then you must also like it at least as much. If this is true for every pair, one says that u represents the preference. The numbers and the taste tell the same story.</p>
<p>Two of them follow from this by themselves. Really better means really bigger. Equally good means the same number.</p>
<p>Be careful with the word &ldquo;utility&rdquo;. It does not mean usefulness, and it does not mean money. It is only the number on the tin. For a walk in the rain it can be bigger than for a new telephone.</p>
{note('The slide transcript once read "u(x) = u(y) ⟺ x ⪰ y". That is a transcription slip. The correct condition for weak preference uses ≥. Equality belongs to indifference only.', 'warn')}
{viz('utilbuild')}
<p>In the animation the numbers are made in front of your eyes. The best ones left are taken out, get the biggest number that is still free, and disappear from the list. Then the next ones. Those that are equally good go out together and get the same number. Set the best value to 100 and the gap to 20: completely different numbers, the same order.</p>
{steps('Lecture example: A ≻ B, A ≻ C, B ∼ C', [
    'We need u(A) larger than both u(B) and u(C), and u(B) = u(C).',
    'One choice: u(A) = 10, u(B) = 5, u(C) = 5.',
    'Another choice: u(A) = 100, u(B) = −10, u(C) = −10.',
    eq('Both satisfy u(A) &gt; u(B) = u(C), so both represent the same preference.')])}
<p>Two people have written numbers on the same three tins. One 10, 5, 5, the other 100, −10, −10. They have the same taste. One could buy tea for either of them, and it would be right. A number may also be negative. It does not say &ldquo;I dislike this&rdquo;, it only says &ldquo;it comes after that one&rdquo;.</p>
''', kw=['utility function', 'payoff', 'representation', 'real numbers', 'utility is not money'])

K.lesson('ordinal', 'Ordinal and cardinal utility', f'''
<h3>What the numbers do not say</h3>
<p>At a running race there are places: first, second, third. The places say who was faster. They do not say by how much. Perhaps the first was a tenth of a second ahead, perhaps a quarter of an hour. Whoever says &ldquo;the first was three times as good as the third, because three is three times one&rdquo; has misunderstood something.</p>
<p>The numbers on the tins are of the same kind. Only the order counts. This is called ordinal.</p>
{fxs(
    fx('Ordinal invariance', 'if <i>f</i> is strictly increasing, &nbsp; <i>v</i>(<i>x</i>) = <i>f</i>( <i>u</i>(<i>x</i>) ) represents the same ⪰', 'Examples: 2u + 7, u³, eᵘ, and log u when u is positive. A decreasing f such as −u reverses the ranking.', key=True),
    fx('Cardinal utility', '<i>u</i>(<i>A</i>) − <i>u</i>(<i>B</i>) compared with <i>u</i>(<i>C</i>) − <i>u</i>(<i>D</i>)', 'Cardinal utility treats the size of a difference as meaningful. It needs more assumptions than ranking alone, and it returns in chapter 2.2 with lotteries.'))}
<p>If only the order counts, one may do anything with the numbers that leaves the order as it is. Double them and add 7. Cube them. Take the logarithm if they are positive. All these are strictly increasing: what was bigger stays bigger. If one puts a minus in front, everything is turned upside down, and the best tea is suddenly the worst.</p>
{code('transform')}
<p>The program does it four times. Look at the last column. Three times <code>True</code>, and with the minus <code>False</code>. With <code>2u + 7</code> it says 27, 17, 17, 9 instead of 10, 5, 5, 1. If you go shopping with one of these lists, you cannot tell from your basket which one you had.</p>
{steps('Proof that an increasing f keeps the ranking', [
    'Assume u represents ⪰ and f is strictly increasing, which means a ≥ b ⟺ f(a) ≥ f(b).',
    'Take any x and y. By representation, x ⪰ y ⟺ u(x) ≥ u(y).',
    'Apply f to both sides. Because f is strictly increasing, u(x) ≥ u(y) ⟺ f(u(x)) ≥ f(u(y)).',
    eq('So x ⪰ y ⟺ v(x) ≥ v(y), and v = f ∘ u represents ⪰.')])}
<p>The proof has three lines and one idea: &ldquo;increasing&rdquo; means precisely that it does not matter whether one compares before or after. If a is taller than b, then a is still taller than b if both stand on the same chair.</p>
{table(['Statement about u(A) = 10, u(B) = 5, u(C) = 1', 'Ordinal meaning', 'Cardinal meaning'], [
    ['A is preferred to B', 'Yes, meaningful', 'Yes, meaningful'],
    ['A is twice as good as B', 'Not meaningful', 'Not meaningful either. Ratios change with 2u + 7'],
    ['The step from B to A is bigger than from C to B', 'Not meaningful', 'Meaningful only when u is cardinal']])}
<p>The table is about sentences that one hears every day. &ldquo;A is twice as good as B.&rdquo; That is never meaningful with such numbers. Add 7 to both, and it is no longer twice. &ldquo;The step from B to A is bigger than the one from C to B.&rdquo; That is only meaningful if one has agreed that the distances mean something too. This stronger kind is called cardinal, and we will need it as soon as chance comes into it. For choosing between certain things, the order is enough.</p>
{scene('star ratings', '<p>A film site shows 1 to 5 stars. Saying a 5 star film is better than a 3 star film uses only order. Saying the 5 star film is worth as much as the 3 star film and the 2 star film together treats the stars as cardinal, which the ratings were never designed to support.</p>')}
<p>You can observe the mistake with the stars on every website. Somebody gives 5 stars, somebody else 3, and the program makes 4 out of it. To be allowed to do that, the step from 3 to 4 would have to be the same for everybody as the one from 4 to 5. Nobody has ever asked anybody about that.</p>
''', kw=['ordinal utility', 'cardinal utility', 'increasing transformation', 'invariance', 'utility differences'])

K.lesson('existence', 'When does a utility function exist?', f'''
<h3>Is it always possible</h3>
<p>Can one put numbers on every taste? No. Think of the circle from the last chapter: tea better than juice, juice better than coffee, coffee better than tea. The number on the tea would have to be bigger than the one on the juice, that one bigger than on the coffee, and that one bigger than on the tea. So the number on the tea would have to be bigger than itself.</p>
<p>But if there is no circle and no gap, and if there is only a finite number of things, then it always works. That is the main theorem.</p>
{fxs(fx('Existence theorem', '<i>X</i> finite and ⪰ complete and transitive ⟹ some <i>u</i> : <i>X</i> → ℝ represents ⪰', 'Three conditions: finitely many outcomes, completeness, transitivity.', key=True))}
{steps('Proof by construction, as given in class', [
    'Find the top ranked outcomes, the x with x ⪰ y for every remaining y. Ties at the top all count.',
    'Give every one of them the same number, the largest still unused.',
    'Remove them from the set and repeat with what is left.',
    'Because X is finite, the process stops after at most |X| rounds.',
    eq('A ≻ B ∼ C ≻ D gives classes {A}, {B, C}, {D} and u = 3, 2, 2, 1')])}
{viz('utilbuild', rank='A > B ~ C > D')}
<p>This proof is nice because it does not only say that it works but shows how. It is a recipe. Take the best out, give them the biggest number, go on with the rest. In the animation you can watch it at work: with four outcomes and one tie there are three rounds.</p>
<p>But there is a small hole in the recipe, and a careful person asks about it: is there always a best one at all?</p>
{steps('Why a top ranked outcome always exists', [
    'Suppose no outcome is top ranked. Then every outcome is beaten by some other outcome.',
    'Start at any x₁. Some x₂ ≻ x₁. Some x₃ ≻ x₂. Keep going.',
    'X is finite, so some outcome must appear twice in this chain.',
    'The repeat creates a cycle, and transitivity of ≻ would give that outcome ≻ itself.',
    eq('That is impossible, so a top ranked outcome exists.')])}
<p>Suppose there were none. Then for each there would be a better one. So one goes from one to the better one, and from there to the one that is better still. But there are only finitely many things. At some point one arrives at one where one has already been. And then one has gone round in a circle, which we have forbidden. So it cannot be.</p>
{code('construct')}
<p>The program does the same thing. <code>all((x, y) in weak for y in left)</code> asks: is x at least as good as everything that is still there? Whoever passes this test goes into the class. The output shows three classes and the numbers 3, 2, 2, 1.</p>
<h3>Which of the conditions one can do without</h3>
{table(['Condition dropped', 'What goes wrong'], [
    ['Transitivity', 'A ≻ B ≻ C ≻ A would need u(A) &gt; u(B) &gt; u(C) &gt; u(A), so u(A) &gt; u(A). Impossible.'],
    ['Completeness', 'Real numbers are always comparable, so any u would rank pairs the agent cannot rank.'],
    ['Finiteness', 'The construction may never end. Lexicographic preference on the plane has no utility at all.']])}
<p>None of the three. If there are circles, it does not work at all. If there are gaps, one would put numbers on things that the person cannot compare, and numbers can always be compared. So one would put words into their mouth. And with infinitely many things the recipe may never come to an end.</p>
<h3>How many different tastes there are</h3>
<p>How many orders are there for five things? For the first place five candidates, for the second four, then three, two, one. 5 × 4 × 3 × 2 × 1, that is 120. For twenty tins of tea it is a number with 19 digits, 2.43 × 10¹⁸. If every person on earth has their own order, nearly all of them remain unused.</p>
{viz('orderings')}
<p>With the slider you can see how quickly it grows, and that there are even more if one allows ties. All these numbers are enormous. But they are finite, and that is all that the theorem needs.</p>
{deep('Lexicographic preference: an infinite case with no utility', '<p>Order points (a, b) of the unit square by a first and use b only to break ties, as a dictionary orders words. This relation is complete and transitive. Suppose u represented it. For each a the interval from u(a, 0) to u(a, 1) is non empty, and the intervals for different a do not overlap. Each interval contains a rational number, so we would have uncountably many different rationals. That is impossible, so no utility function exists. Debreu showed that continuity of preferences is the extra condition that rescues the theorem for infinite sets.</p>')}
<p>The box shows the famous case in which it goes wrong. Imagine a person who always looks first at the size of a flat, and only if it is exactly the same at the view. Even the most wonderful view in the world cannot make up for one square centimetre. This person has no gaps and no circles. And yet no numbers can be found for them, because there are simply too many sizes. It is a strange person, and that is a hint: most real people would exchange a square centimetre for a view.</p>
<h3>Doing the recipe by hand</h3>
<p>Take a quiet example and do it with a pencil. Five things for a Sunday: walk, book, swimming, tidying the cellar, visiting relatives. Say walk and swimming are equally good for you, then the book, then the relatives, and the cellar last. Round one: who has nobody above them? Walk and swimming. Take both out, they get the 4. Round two: what is left are the book, the relatives and the cellar. The book is on top, 3. Round three: relatives, 2. Round four: cellar, 1.</p>
<p>Four rounds for five things, because there was one tie. Now do the test. Choose any two things and compare the numbers with your feeling. Book and cellar, 3 and 1, book is better, right. Walk and swimming, 4 and 4, equal, right. If this is true for all ten pairs, the numbers represent your Sunday.</p>
<p>And now make the numbers silly on purpose. Give the walk and swimming a million each, the book 7, the relatives 6.9 and the cellar minus three. Test the ten pairs again. Everything is still right. It is worth doing this once with your own hand, for after that you will never again be impressed when somebody says that their product has reached &ldquo;9.4 out of 10&rdquo;. You will ask: compared with what, and what does the step between 9 and 9.4 mean?</p>
{ladder(
    '<p>If you can rank your choices without going round in circles, you can give each one a score, and the best choice is the one with the highest score.</p>',
    '<p>u represents ⪰ when x ⪰ y exactly when u(x) ≥ u(y). For finite X a rational preference always has such a u, built by peeling off the best class. Any strictly increasing transform gives another valid u.</p>',
    '<p>Ordinal utility is unique only up to strictly increasing transformations. Debreu\'s theorem extends existence to continuous preferences on connected separable spaces. Lexicographic preferences show that completeness and transitivity alone are not enough on infinite sets.</p>',
    '<p>In learning from human feedback, a reward model is a learned utility over outputs fitted to pairwise comparisons, for example with the Bradley Terry model. Intransitive human judgments then show up as label noise that no single scalar reward can fit.</p>')}
''', kw=['existence theorem', 'proof by construction', 'top ranked', 'indifference class', 'n factorial', 'lexicographic', 'Debreu'])


K.lesson('levels', 'From intuition to research', f'''
<h3>From intuition to research</h3>
<p>A number that reproduces an order, that is all. And yet a large part of what chat programs have learned about good and bad answers is contained in such numbers.</p>
{scene('star ratings for restaurants', '<p>A food app gives restaurant A 3 stars, C 2 stars and B 1 star. If the app doubled every rating and added 5 (11, 9 and 7), your choice would not change, because only the order matters for picking the best. That is the meaning of ordinal utility: any strictly increasing change of the numbers describes the same preferences.</p>')}
{steps('Work it out: which changes keep the same ranking?', ['u(A) = 3, u(C) = 2, u(B) = 1.', 'v = 2u + 5 gives 11, 9, 7: same order. w = u² gives 9, 4, 1: same order, since all values are positive.', 'z = −u gives −3, −2, −1: the order is reversed.', eq('Any strictly increasing function keeps the ranking, a decreasing one reverses it')])}
<p>The third line contains a warning. Squaring works well with 3, 2 and 1. If one of the values were −3, it would become 9 and jump to the first place. Squaring is only increasing for positive numbers. The last tip of the first animation shows precisely this.</p>
{deep('the analysis', '<p>A utility function always exists on a finite or countable set of options with complete and transitive preferences. On an uncountable set it can fail. The lexicographic order on pairs (x, y), compare x first and use y only to break ties, has no utility function: each x would need its own interval of utility values with no overlap, and the real line cannot hold uncountably many disjoint intervals that each contain a rational number. Debreu (1954) showed that adding continuity of preferences restores existence.</p>')}
<h3>Numbers from comparisons</h3>
{deep('the research view', '<p>The Bradley and Terry model turns utilities into choice probabilities: P(a chosen over b) = e<sup>u(a)</sup> ÷ (e<sup>u(a)</sup> + e<sup>u(b)</sup>). With u(a) = 2 and u(b) = 1 this gives 0.731. Reinforcement learning from human feedback trains a reward model exactly this way from pairwise human preferences, then optimises a language model against that learned utility.</p>')}
<p>The recipe with the tins goes from the taste to the number. Today it is often done the other way round. One does not ask people for numbers, because they are bad at that. One shows them two answers and asks: which is better? From many thousands of such comparisons a program calculates numbers that fit. If one number is much bigger, this answer will nearly always win. If the two are close together, it is almost a coin toss. The formula in the box says that. This is what people mean when they speak of a reward model.</p>
<h3>A second example: the campsites of Telč</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Radek and his wife Jana have been camping every summer for eleven years, and since the first year Radek has been keeping a list. On the back of an old map of the area around Telč he writes a number for each campsite. The lake with the ducks has 80. The one by the railway line has 20. Bigger is better, that is the only rule he has.</p>
<p>One winter their son Ondra finds the map. He is studying economics in the first semester and is enthusiastic. &ldquo;The lake is four times as good as the railway!&rdquo; Radek frowns. &ldquo;Four times? What&rsquo;s that supposed to mean?&rdquo; &ldquo;Well, 80 divided by 20.&rdquo; &ldquo;I could have put 8 and 2,&rdquo; says Radek. &ldquo;Then it&rsquo;s four times as well.&rdquo; &ldquo;Or 100 and 90,&rdquo; says Radek. &ldquo;I just wrote something, so that I&rsquo;d know later which one was nicer.&rdquo;</p>
<p>Ondra does not give up. &ldquo;And the forest with 60? That&rsquo;s exactly in the middle between the farm with 40 and the lake.&rdquo; Radek thinks about it. The farm was all right. The forest was nice. The lake, he would crawl to it on his knees. &ldquo;No,&rdquo; he says. &ldquo;The forest came after the farm, so it had to have more. And I still had room for something better on top.&rdquo;</p>
<p>Then Jana comes in, and it gets interesting. She has her own list, on the inside of a cupboard door. Forest 5, lake 4, farm 3, railway 1. &ldquo;Then we&rsquo;ll add them up,&rdquo; says Ondra, &ldquo;and we&rsquo;ll see where you should go.&rdquo; Lake: 84. Forest: 65. &ldquo;But I like the forest best,&rdquo; says Jana. &ldquo;My 5 disappears next to his 80.&rdquo; She takes a pencil, crosses out her numbers and writes: forest 500, lake 400. &ldquo;And now?&rdquo; Forest 560, lake 480. &ldquo;That&rsquo;s cheating,&rdquo; says Ondra. &ldquo;Why?&rdquo; asks Jana. &ldquo;It&rsquo;s the same order. You said yourself that only that counts.&rdquo;</p>
<p>Ondra is silent for a while. Then he takes a sheet of paper and does not write a single number on it. He asks both of them: &ldquo;Forest or lake? Lake or farm?&rdquo; They only disagree on one pair. Everything else has been the same for eleven years, in both lists.</p>
<p>&ldquo;So we&rsquo;ll toss a coin,&rdquo; says Radek. &ldquo;Or take turns,&rdquo; says Jana. In the summer they drive to the lake, and the year after to the forest. On the map the 80 is still there. Behind it Ondra has written in small letters: &ldquo;Not 80 of anything.&rdquo;</p>
{note('With ordinal utility, differences mean nothing. u(A) − u(B) = 2 does not say A is liked twice as much as some other pair with difference 1.', 'warn')}
<h3>One number for something that has many sides</h3>
<p>A flat has a price, a size, a view and a neighbour with a drum kit. How does a single number come out of that? Usually one gives each side points and adds them up, with weights: the size counts double, the view once. That is a choice and not a law of nature. Whoever adds up says at the same time: a bad point in one place can always be made up for by a good one somewhere else. For most things this is roughly true. For a few it is not. No view in the world makes up for a flat that is damp.</p>
<p>So before you add up, ask whether there is something among the sides that must not be exchanged. Take these out beforehand as a condition: damp flats do not get onto the list at all. For the rest, add up. This is how people who are good at it do it, and it is also how one does it with machines. A car may weigh comfort against time. It may not weigh comfort against running a red light.</p>
<h3>A wrong belief: one can add up what two people have written down</h3>
<p>It looks so natural, one adds up marks and stars after all. But one person&rsquo;s numbers have a different ruler from the other&rsquo;s. If only the order means something, everybody may stretch their numbers as they please, and with that also the result of the sum. If one wants to add something up between people, one first has to agree on what a step is worth, and that is much more than agreeing on an order.</p>
<h3>What you should take with you</h3>
<p>A utility function writes a number on each outcome so that bigger means better, and equally big means equally good. With finitely many outcomes there is one for every preference without gaps and circles, and one builds it by taking away the best again and again. There are infinitely many such numbers for the same taste, because one may stretch them as one pleases. So for certain things only their order means anything. Neither &ldquo;twice as good&rdquo; nor adding up between people is allowed.</p>
<p>Something for today: write numbers on five films, songs or meals so that bigger means better. Then write a second row of numbers next to it that looks completely different and says the same. Let somebody guess whether both come from the same person.</p>
''', kw=['ordinal utility', 'increasing transformation', 'lexicographic', 'Bradley-Terry', 'reward model'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'u represents ⪰ when', ['x ⪰ y ⟺ u(x) = u(y)', 'x ⪰ y ⟺ u(x) ≥ u(y)', 'u is measured in money', 'u is always positive'], 1,
       'Bigger means at least as good.', 'Weak preference corresponds to ≥. Equality is only for indifference.')
K.quiz('e', 'u(A) = 10, u(B) = 5, u(C) = 5. What does it say about B and C?', ['B ≻ C', 'C ≻ B', 'B ∼ C', 'Nothing'], 2,
       'Equal numbers.', 'u(B) = u(C) means indifference.')
K.quiz('e', 'Which of these represents the same preference as u?', ['−u', '2u + 7', 'u − u²', '1/u for positive u'], 1,
       'Strictly increasing.', '2u + 7 keeps every comparison. −u and 1/u reverse it.')
K.quiz('e', 'A utility of 50 means', ['50 rupees', '50 dollars', 'A score whose meaning depends on the model', '50 percent'], 2,
       'Utility is not automatically money.', 'Utility is a number that represents desirability. Money is the unit only when the model says so.')
K.quiz('m', 'Which three conditions guarantee a utility function in lecture 1?', ['Finite X, completeness, transitivity', 'Continuity, convexity, monotonicity', 'Finite A, finite X, transitivity', 'Completeness, symmetry, reflexivity'], 0,
       'One about size, two about the preference.', 'Finite outcomes plus a rational preference.')
K.quiz('m', 'Why can a cycle A ≻ B ≻ C ≻ A never be represented?', ['It would need u(A) > u(A)', 'It is incomplete', 'X is too small', 'Utility must be positive'], 0,
       'Chain the inequalities.', 'u(A) > u(B) > u(C) > u(A) gives u(A) > u(A).')
K.quiz('m', 'How many strict rankings of 5 outcomes are there?', ['25', '32', '120', '3125'], 2,
       'Orderings of 5 objects.', '5! = 120.')
K.quiz('m', 'Ordinal utility means', ['Only the order of the numbers matters', 'Differences matter', 'Ratios matter', 'Utility is money'], 0,
       'Order.', 'Any strictly increasing transform gives the same ordinal utility.')
K.quiz('h', 'In the construction proof, what gets the same number?', ['All outcomes', 'Outcomes in the same indifference class', 'Outcomes next to each other in the list', 'Only the best outcome'], 1,
       'Ties.', 'Each indifference class gets one value, and values fall as the classes get worse.')
K.quiz('h', 'Which argument shows a top ranked outcome exists in finite X?', ['Induction on probability', 'If none existed, following "is beaten by" would cycle, contradicting transitivity', 'Every set has a maximum', 'Completeness alone'], 1,
       'Finite plus transitive.', 'An endless chain of improvements in a finite set must repeat, which creates a cycle.')
K.quiz('x', 'Why does lexicographic preference on the unit square have no utility function?', ['It is not transitive', 'It would need uncountably many disjoint intervals of reals, each with its own rational', 'It is incomplete', 'It is cyclic'], 1,
       'Count the rationals.', 'Each a needs a non empty interval of u values that does not overlap the others. There are only countably many rationals to fill them.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A ≻ B ∼ C ≻ D. Using the construction with values counting down to 1, what is u(B)?', '2', 'Three classes.',
       ['Classes from best to worst: {A}, {B, C}, {D}.', 'Three classes get 3, 2, 1.', eq('u(B) = 2')], check=2)
K.calc('e', 'How many strict rankings of 4 outcomes exist?', '24', '4!.',
       ['A ranking chooses the best of 4, then the best of the remaining 3, and so on.', '4 × 3 × 2 × 1.', eq('4! = 24')], check=24)
K.calc('e', 'v(x) = 2u(x) + 7 and u(A) = 10. What is v(A)?', '27', 'Substitute.',
       ['v(A) = 2 × u(A) + 7.', '2 × 10 = 20.', eq('v(A) = 20 + 7 = 27')], check=27)
K.calc('m', 'Actions a1, a2, a3 lead to x1, x2, x3 with u = 5, 10, 7. What is the largest action value v(a)?', '10', 'v(a) = u(c(a)).',
       ['v(a1) = u(x1) = 5.', 'v(a2) = u(x2) = 10, v(a3) = u(x3) = 7.', eq('max v = 10, at a2')], check=10)
K.calc('m', 'How many indifference classes does A ∼ B ≻ C ∼ D ∼ E ≻ F have?', '3', 'Count the groups.',
       ['Group 1: A, B.', 'Group 2: C, D, E.', 'Group 3: F.', eq('3 classes')], check=3)
K.calc('m', 'u(A) = 4 and u(B) = 2. Under v = u³ what is v(A) − v(B)?', '56', 'Cube each.',
       ['v(A) = 4³ = 64.', 'v(B) = 2³ = 8.', eq('v(A) − v(B) = 56'), 'The gap changed from 2 to 56, yet the ranking did not. Gaps carry no ordinal meaning.'], check=56)
K.calc('m', 'How many weak orders (rankings with ties allowed) exist on 3 outcomes?', '13', 'Split by the number of tied groups.',
       ['Three groups: 3! = 6.', 'Two groups: pick the tied pair (3 ways) and whether it sits on top or bottom (2 ways): 6.', 'One group: 1.', eq('6 + 6 + 1 = 13')], check=13)
K.calc('h', 'A ranking of 10 strict outcomes is listed one per second. How many days does it take to list all of them? Round to one decimal.', '42.0', '10! seconds.',
       ['10! = 3,628,800 rankings.', 'One day has 86,400 seconds.', eq('3,628,800 ÷ 86,400 = 42.0 days')], check=42.0, tol=0.05)
K.calc('h', 'How many digits does 20! have?', '19', 'Use 20! ≈ 2.43 × 10¹⁸.',
       ['20! = 2,432,902,008,176,640,000.', 'In scientific form that is about 2.43 × 10¹⁸.', eq('A number between 10¹⁸ and 10¹⁹ has 19 digits.')], check=19)
K.calc('h', 'u(A) = 3, u(B) = 2, u(C) = 2, u(D) = 1. Find a and b for v = a·u + b so that v(A) = 100 and v(D) = −5. Give a.', '52.5', 'Two equations, two unknowns.',
       ['3a + b = 100.', 'a + b = −5.', 'Subtract: 2a = 105.', eq('a = 52.5, b = −57.5, so v(B) = v(C) = 47.5')], check=52.5)
K.calc('x', 'How many weak orders exist on 4 outcomes?', '75', 'Count by the number of tied groups k, using surjections.',
       ['k = 4: 4! = 24.', 'k = 3: choose the tied pair (6) and order 3 groups (6): 36.', 'k = 2: split 4 into two ordered non empty groups: 2⁴ − 2 = 14.', 'k = 1: 1.', eq('24 + 36 + 14 + 1 = 75')], check=75)

# ---------------------------------------------------------------- assignments
K.assign('build', 'm', 'Build a utility function',
         '<p>Write <code>utility(X, weak)</code> that applies the construction from class. Repeatedly take the outcomes that are at least as good as every remaining outcome, give them the next value, and remove them. The worst class gets 1. Return a dictionary from outcome to value.</p>',
         '''
def utility(X, weak):
    # your code here
    pass
''', [("utility(['A','B','C'], {('A','A'),('B','B'),('C','C'),('A','B'),('A','C'),('B','C'),('C','B')})", {'A': 2, 'B': 1, 'C': 1}),
      ("utility(['A','B','C','D'], {('A','A'),('B','B'),('C','C'),('D','D'),('A','B'),('A','C'),('A','D'),('B','D'),('C','D'),('B','C'),('C','B')})", {'A': 3, 'B': 2, 'C': 2, 'D': 1})],
         '''
def utility(X, weak):
    left = list(X)
    classes = []
    while left:
        top = [x for x in left if all((x, y) in weak for y in left)]
        classes.append(top)
        left = [x for x in left if x not in top]
    return {x: len(classes) - i for i, cls in enumerate(classes) for x in cls}
''', 'Collect the classes first, then number them from the end so the worst one gets 1.',
         '<p>This is exactly the proof by construction. On a cyclic relation the top list would be empty and the loop would never end, which is the proof that cycles have no utility.</p>')
K.assign('samerank', 'e', 'Do two utilities agree?',
         '<p>Write <code>same_preference(u, v)</code> for two dictionaries over the same outcomes. Return True when u(x) ≥ u(y) exactly when v(x) ≥ v(y) for every pair.</p>',
         '''
def same_preference(u, v):
    # your code here
    pass
''', [("same_preference({'A': 10, 'B': 5, 'C': 5}, {'A': 100, 'B': -10, 'C': -10})", True),
      ("same_preference({'A': 10, 'B': 5, 'C': 1}, {'A': 10, 'B': 1, 'C': 5})", False),
      ("same_preference({'A': 1, 'B': 2}, {'A': -1, 'B': -2})", False)],
         '''
def same_preference(u, v):
    return all((u[x] >= u[y]) == (v[x] >= v[y]) for x in u for y in u)
''', 'Compare the result of ≥ for every ordered pair.', '<p>The first test is the lecture example: both functions represent A ≻ B ∼ C.</p>')

K.must('Representation', 'x ⪰ y ⟺ u(x) ≥ u(y). Strict gives >, indifference gives =. Not "=" for weak preference.')
K.must('Ordinal', 'Only order matters. Any strictly increasing f gives f(u), another valid utility. Gaps and ratios mean nothing.')
K.must('Existence', 'Finite X + complete + transitive ⟹ a utility exists. Build it by peeling off top classes: A ≻ B ∼ C ≻ D gives 3, 2, 2, 1.')
K.must('Best exists', 'In finite X an endless chain of improvements must cycle, which transitivity forbids. Ties at the top are allowed.')
K.must('Counting', 'n strict outcomes give n! rankings (5! = 120). With ties: 1, 3, 13, 75 weak orders.')

T = K.topic(
    slug='utility-functions', topic='utility-functions', step=(1, 'Rational choice', 'aai-choice', 'Turn choice into mathematics: preferences, utility functions and picking the best action when outcomes are certain.', 'School and college'),
    title='Utility functions', short='Utility', badge='1.2', minutes=40,
    lead='Turn a ranking into numbers, see why only the order of those numbers matters, and prove that every rational preference over a finite set has a utility function.',
    desc='Utility as a representation of preference, the correct ≥ condition, ordinal against cardinal utility, increasing transformations with proof, the existence theorem and its proof by construction, why a best outcome exists, what fails without each condition, and counting rankings.',
    summary='Utility representation, ordinal invariance, the existence theorem with its construction proof, and counting rankings.',
    keywords=['utility function', 'ordinal utility', 'cardinal utility', 'existence theorem', 'representation', 'increasing transformation', 'n factorial'],
    recap='<p>A utility function scores outcomes so that bigger means better. Only the order of the scores matters. A rational preference over finitely many outcomes always has one, built class by class from the top.</p>')
