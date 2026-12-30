# Chapter 4.2: genetic algorithms. Source: slide Set 2, slides 84 to 87 (genes and chromosomes, crossover and
# mutation with flip, switch and scramble, roulette wheel and tournament selection, the worked example that
# maximises f(x) = x^2 over 5 bit strings with its tables, and the comparison table of hill climbing, simulated
# annealing and genetic algorithms) and the class of 1 February 2026. The 8 queens example and the schema theorem
# follow Russell and Norvig, AIMA 4th ed., section 4.1.4, and Holland (1975).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('gen1', r'''
# One generation of the slide example: maximise f(x) = x * x where x is a 5 bit number.
population = ["01101", "11000", "01000", "10011"]

fitness = []
for s in population:
    x = int(s, 2)                       # read the bits as a whole number
    fitness.append(x * x)
total = sum(fitness)
average = total / len(fitness)
print("fitness:", fitness, " total:", total, " average:", average)

for i in range(4):
    p = fitness[i] / total              # chance of being picked by the roulette wheel
    expected = fitness[i] / average     # expected number of copies in the mating pool
    print(population[i], " p =", round(p, 2), " expected copies =", round(expected, 2))

def crossover(a, b, cut):
    return a[:cut] + b[cut:], b[:cut] + a[cut:]

# the slide mating pool: string 2 twice, string 3 dropped. Pairs and cut points from the slide.
print(crossover("01101", "11000", 4))   # -> 01100 and 11001
print(crossover("11000", "10011", 2))   # -> 11011 and 10000
''')

K.code('roulette', r'''
# Roulette wheel selection: each string gets a slice of the wheel as big as its fitness.
import random
random.seed(1)

population = ["01101", "11000", "01000", "10011"]
fitness = [169, 576, 64, 361]

def spin():
    point = random.random() * sum(fitness)   # where the ball stops
    running = 0
    for i in range(len(fitness)):
        running = running + fitness[i]
        if point < running:
            return population[i]
    return population[-1]

counts = {}
for k in range(20):
    s = spin()
    counts[s] = counts.get(s, 0) + 1
print(counts)       # 11000 (fitness 576) should come up most often
''')

K.lesson('idea', 'Search by evolution', f'''
<h3>Grandmother&rsquo;s soup and the neighbour&rsquo;s soup</h3>
<p>Two families have been cooking lentil soup for generations. In one it is the base that is perfect, slowly fried onions, a bit of cumin. In the other it is what goes in at the end, lemon and fresh coriander. A child from the one family marries a child from the other. At some point there is a pot on the stove with the base of the one and the ending of the other, and it is better than both.</p>
<p>Nobody planned this. Nor did all the mixtures work. One cousin took the ending of the one and the base of the other the wrong way round, and nobody ever cooked that again. The bad soups were forgotten, the good ones were passed on. And now and then somebody made a mistake, put in smoked paprika instead of sweet, and it turned out to be a good idea.</p>
<p>This is a genetic algorithm. It does not have one attempt in its hand, as in the last chapter, but a whole crowd of them. It mixes them, it changes a small thing here and there, and it lets the better ones have more descendants.</p>
{src('slide Set 2, slides 84 to 87, and the class of 1 February 2026.')}
{wwh('A genetic algorithm (GA) keeps a population of candidate solutions, each written as a string (a chromosome) of genes. Better solutions are more likely to be chosen as parents, and children are made by mixing parents (crossover) and making small random changes (mutation).',
     'It searches many regions at once, so it is less likely to get stuck than one hill climber. Crossover can join good parts found by different parents into one better solution.',
     'Each generation: measure the fitness of every individual, select parents in proportion to fitness, cross them over at a random point, mutate a few genes, and replace the old population with the children. Repeat for many generations or until a good enough solution appears.')}
<p>One more thing is different from the climber in the last chapter. If he is standing on a small hill, he is alone with it. In a crowd some are standing on this hill, some on that one, and a few in the valley. If two of them have a child, it may land somewhere where neither of its parents has ever been. That is a big jump, but not a blind one, because each half comes from somebody who has proved themselves.</p>
<p>The words come from biology, and most of them mean something quite simple here.</p>
{table(['Word', 'Meaning', 'In the x² example'], [
    ['Gene', 'One encoded decision value', 'One bit'],
    ['Chromosome (individual)', 'A full candidate solution, a string of genes', '01101'],
    ['Population', 'The set of individuals in one generation', '4 strings'],
    ['Fitness function', 'How good an individual is (higher is better)', 'f(x) = x², with x the number the bits encode'],
    ['Selection', 'Choosing parents, fitter ones more often', 'Roulette wheel'],
    ['Crossover', 'Swap the tails of two parents after a cut point', '0110|1 and 1100|0 give 01100 and 11001'],
    ['Mutation', 'A small random change', 'Flip one bit']])}
<p>A chromosome is a recipe, written as a row of characters. A gene is one position in it, for example &ldquo;how much cumin&rdquo;. The population is all the recipes that are being cooked at the moment. Fitness is how good it tastes. Crossover means: the front half from the one, the back half from the other. Mutation means: change one position by chance.</p>
{algo('Genetic algorithm', [
    'function GENETIC-ALGORITHM(population, FITNESS):',
    '    repeat:',
    '        new_population = empty',
    '        for i = 1 to size(population):',
    '            x = RANDOM-SELECTION(population, FITNESS)',
    '            y = RANDOM-SELECTION(population, FITNESS)',
    '            child = REPRODUCE(x, y)          # crossover at a random cut point',
    '            with a small probability: child = MUTATE(child)',
    '            add child to new_population',
    '        population = new_population',
    '    until some individual is fit enough, or enough time has passed',
    '    return the best individual'])}
<p>Notice how little the method has to know. It does not have to understand why a soup is good. It only needs a taster who gives a number, and a way of writing recipes so that one can cut them in the middle. That is its strength. It is also its weakness, because it does not learn a reason for anything.</p>
''', kw=['genetic algorithm', 'population', 'chromosome', 'gene', 'fitness', 'selection', 'crossover', 'mutation'])

K.lesson('example', 'The slide example: maximise x² with 5 bits', f'''
<h3>Four strips of paper with noughts and ones</h3>
<p>The lecture has an example that can be calculated by hand. Look for the number between 0 and 31 whose square is the biggest. Of course you know that it is 31. That is precisely why it is a good example: one can see whether the method is moving in the right direction.</p>
<p>Each number is written with five bits. 01101 means 8 + 4 + 1 = 13. 11000 means 16 + 8 = 24. A strip of paper with five places is one recipe.</p>
{src('slide Set 2, slide 85.')}
{table(['String', 'x', 'f(x) = x²', 'P(pick) = f ⁄ ∑f', 'Expected copies = f ⁄ average', 'Actual copies'], [
    ['01101', '13', '169', '0.14', '0.58', '1'],
    ['11000', '24', '576', '0.49', '1.97', '2'],
    ['01000', '8', '64', '0.05 (the slide rounds to 0.06)', '0.22', '0'],
    ['10011', '19', '361', '0.31', '1.23', '1'],
    ['Total', '', '1170', '1.00', '4.00', '4'],
    ['Average', '', '292.5 (the slide rounds to 293)', '', '', ''],
    ['Maximum', '', '576', '', '', '']])}
<p>Go through the columns from left to right. 13 squared is 169, 24 squared is 576, 8 squared is 64, 19 squared is 361. All together 1,170. Now each one gets a share of the future that corresponds to its share of the sum. 576 of 1,170 is almost a half. So one would expect about two copies of the second strip, one of the fourth, roughly half a one of the first, and hardly any of the third.</p>
{steps('Making the next generation', [
    'Selection: the mating pool is 01101, 11000, 11000, 10011. The best string gets two copies, the worst none.',
    'Pair 1: 0110|1 and 1100|0, cut after bit 4. Children 01100 (x = 12, f = 144) and 11001 (x = 25, f = 625).',
    'Pair 2: 11|000 and 10|011, cut after bit 2. Children 11011 (x = 27, f = 729) and 10000 (x = 16, f = 256).',
    'New total 144 + 625 + 729 + 256 = 1754, average 438.5, maximum 729.',
    eq('in one generation the average rose from 292.5 to 438.5 and the best from 576 to 729')])}
<p>Watch the cut in pair 1. 0110|1 and 1100|0 are cut after the fourth place, and the last bits change sides. That gives 01100 and 11001. In pair 2 the cut comes after the second place. 11|000 and 10|011 become 11|011 and 10|000. And 11011 is 27, squared 729. That is better than anything that was there before. From one it has the front, from the other the back, just like the soup.</p>
<p>The sum rises from 1,170 to 1,754. The average from 292.5 to 438.5. In one round.</p>
{note('The slide table lists x = 10 for the string 10000. In binary 10000 is 16, and 16² = 256 matches the f column, so x should read 16.', 'warn')}
{viz('genetic', mode='slide', pop='01101 11000 01000 10011', gens=1, mu=0)}
<p>In the animation the first tip shows exactly this example, with the wheel, the cuts and the children. Then take four generations with random choices and a small chance of mutation. The best value climbs in the direction of 961, which is 31 squared. It does not do so evenly. Sometimes a good strip is lost and has to be found again.</p>
{code('gen1')}
<p>The program calculates the same table. <code>int(s, 2)</code> reads the strip as a number. <code>a[:cut] + b[cut:]</code> is the front of one with the back of the other. If you compare the output with the table, the only difference is in the rounding.</p>
<p>One thing about this example is worth keeping in mind. In the third position from the left there is a 1 in only one of the four strips, namely in the first, 01101. If it dies out, then no amount of mixing will ever bring back a 1 in this place. That is what mutation is for. It is rare, it usually does harm, and without it a gene that has been lost is gone for ever.</p>
''', kw=['x squared example', 'roulette wheel', 'expected copies', 'crossover point', 'fitness table'])

K.lesson('operators', 'Selection, crossover and mutation in detail', f'''
<h3>Who may pass on their recipe</h3>
<p>At a village fair a prize is to be drawn. One can make it in two ways. Either every jar of jam that has been handed in gets as many lottery tickets as it has points. Then the best one has the best chance, but an average one can win as well. Or one takes three jars at random, tastes them, and the best one of these three wins.</p>
<p>The first is called the roulette wheel, the second a tournament.</p>
{table(['Selection method', 'How it works', 'Strength', 'Weakness'], [
    ['Roulette wheel (fitness proportionate)', 'P(i) = f<sub>i</sub> ⁄ ∑f. Spin a wheel with slices sized by fitness', 'Simple, matches the theory', 'One very fit individual can take over too early. Needs positive fitness'],
    ['Tournament', 'Pick k individuals at random, the fittest of them wins', 'Easy to tune with k, works with any fitness scale', 'Large k is very greedy'],
    ['Rank', 'Sort by fitness, pick by rank, not by raw value', 'Not fooled by huge fitness gaps', 'Ignores how much better the best is'],
    ['Elitism', 'Copy the best few unchanged into the next generation', 'Never loses the best found so far', 'Can reduce diversity']])}
<p>The weakness of the wheel is easy to see if one jar has 1,000 points and all the others 10. Then practically every ticket belongs to this one jar. After two rounds there is only this kind of jam, in twenty copies, and mixing is no longer any use, because there is nothing different to mix. With the tournament that does not happen so easily, for there it only matters who is better and not by how much.</p>
{code('roulette')}
<p>The function <code>spin</code> throws a ball onto a line that is as long as all the points together, and goes along it until it has passed the ball. In 20 throws the string with 576 points comes 6 times, the one with 361 comes 8 times. Did something go wrong? No. Twenty throws are few, and chance is like that. With 20,000 it would be clear. With small populations luck plays a big part, and one should not be surprised by it.</p>
<p>Then there is a small precaution that nearly everybody uses. The best recipe of a round is copied into the next one unchanged. This is called elitism. Without it, it can happen that the best soup of all is torn apart by the scissors and nobody ever cooks it again. With it, the best value can never fall from one round to the next. One should only take one or two in this way. If one takes half of them, there is no room left for anything new.</p>
{table(['Operator (slide 84)', 'Example', 'Note'], [
    ['One point crossover', 'AB|CD and MN|OP give ABOP and MNCD', 'The cut point is chosen at random'],
    ['Two point and uniform crossover', 'Swap a middle segment, or each gene with chance 0.5', 'Mix more freely'],
    ['Flip mutation', '01101 → 01001', 'For bit strings'],
    ['Switch (swap) mutation', 'ABCD → ADCB', 'Keeps a permutation valid, for example a tour'],
    ['Scramble mutation', 'ABCD → ACBD (shuffle a segment)', 'Bigger jump']])}
<p>The operators for mixing and changing have to suit the way of writing. With bits one can cut anywhere. With a route through eight towns one cannot.</p>
{note('For problems like the travelling salesperson, plain one point crossover makes invalid tours (a city twice). Use order crossover or swap mutation, which always give valid permutations.', 'warn')}
<p>Imagine it: one route is A B C D, the other one D C B A. Cut in the middle and put together you get A B B A. Two towns twice, two not at all. That is not a bad route, it is no route at all. So for routes one uses other scissors: for example swapping two towns within one route. Then each town is still in it exactly once.</p>
''', kw=['roulette wheel', 'tournament selection', 'rank selection', 'elitism', 'one point crossover', 'flip mutation', 'swap mutation', 'scramble'])

K.lesson('queens', 'A GA for 8 queens', f'''
<h3>Two halves of a chessboard</h3>
<p>The eight queens from the last chapter can also be written as a strip: eight digits, one for each column, and the digit says in which row the queen stands. 24748552 means: in the first column the second row, in the second column the fourth, and so on.</p>
<p>Now a big number is supposed to be good, so one does not count the pairs that attack each other but those that leave each other in peace. With eight queens there are 8 × 7 ÷ 2 = 28 pairs. So 28 is perfect.</p>
{steps('Selection in the AIMA example', [
    'Four boards have fitness 24, 23, 20 and 11. The total is 78.',
    'Selection chances: 24 ⁄ 78 = 31 percent, 23 ⁄ 78 = 29 percent, 20 ⁄ 78 = 26 percent, 11 ⁄ 78 = 14 percent.',
    'Crossover joins the left columns of one parent with the right columns of the other.',
    eq('if each parent has its queens placed well on one side, the child can be good on both sides')])}
{fxs(
    fx('Fitness for 8 queens', 'fitness = 28 − (number of attacking pairs)', '28 is the number of pairs among 8 queens, 8 × 7 ⁄ 2.'),
    fx('Search space for the digit string', '8<sup>8</sup> ≈ 16.8 million', 'The same as for hill climbing on 8 queens.'))}
<p>Why should it be any use to stick the left half of one board to the right half of another? Because the queens on the left mostly have to do with each other. If they are at peace among themselves there, this is a finished piece that is worth keeping. If one glues it to a right half that is also at peace, then only the pairs across the middle have to be right. That is a much smaller task.</p>
<p>Then compare that with a bad way of writing. Suppose somebody wrote the eight columns in the order 1, 5, 2, 6, 3, 7, 4, 8. It is the same information. But if one cuts in the middle now, one tears neighbours apart, and each child is a heap of broken pieces.</p>
{note('Crossover helps when nearby genes form meaningful blocks, like the left half of the board. If the encoding scatters related decisions, crossover mostly breaks good solutions, and a GA is no better than random restarts.', 'tip')}
<p>So the most important decision is not made during the evolution but beforehand, at the desk: what belongs together has to stand together.</p>
''', kw=['8 queens GA', 'non attacking pairs', 'encoding', 'building blocks'])

K.lesson('maths', 'The maths: selection pressure and schemata', f'''
<h3>Which pieces survive</h3>
<p>A librarian notices that in the cookery books that have been borrowed most often there is almost always the same sentence: &ldquo;Let the onions fry slowly for twenty minutes.&rdquo; The books are otherwise completely different. This one sentence has prevailed, without anybody having voted on it.</p>
<p>There is a way of calculating this. One describes a piece with fixed places and stars. 1**** means: a 1 at the front, the rest does not matter. This is called a schema.</p>
{fxs(
    fx('Roulette wheel probability', 'P(i) = f<sub>i</sub> ⁄ ∑<sub>j</sub> f<sub>j</sub>', 'Expected copies of i in a population of n: n P(i) = f<sub>i</sub> ⁄ f̄.', key=True),
    fx('Schema theorem (Holland)', 'E[m(H, t + 1)] ≥ m(H, t) · (f(H) ⁄ f̄) · [1 − p<sub>c</sub> δ(H) ⁄ (l − 1) − o(H) p<sub>m</sub>]', 'm(H, t) individuals match schema H (like 1***1). f(H) is their average fitness, δ(H) the defining length, o(H) the order (fixed positions), l the string length, p<sub>c</sub> and p<sub>m</sub> the crossover and mutation rates.'),
    fx('Chance a string escapes mutation', '(1 − p<sub>m</sub>)<sup>l</sup>', 'With p<sub>m</sub> = 0.01 and l = 5: 0.99⁵ ≈ 0.951.'))}
<p>The second formula looks heavy. Read it as a sentence. The number of recipes with this piece in the next round is at least: the number now, times how much better than the average these recipes are, times the chance that the piece will not be torn apart. That is all. The part in square brackets is the chance of surviving the scissors and the mutation.</p>
<p>From this you can see which pieces do well. They are better than the average. They are short, so that the scissors rarely go through the middle. And they have few fixed places, so that a mutation seldom hits them.</p>
{steps('Worked example: the schema 1**** in the slide example', [
    'Strings matching 1****: 11000 (576) and 10011 (361). m = 2, average f(H) = (576 + 361) ⁄ 2 = 468.5.',
    'Population average f̄ = 292.5.',
    'δ(H) = 0 (one fixed position) and o(H) = 1, so crossover cannot break it. With no mutation the factor in brackets is 1.',
    eq('E[m] ≥ 2 × 468.5 ⁄ 292.5 ≈ 3.2 copies next generation (all 4 children start with 1 except 01100)')])}
<p>The schema 1**** says &ldquo;the number is at least 16&rdquo;. Two of the four strips have it, with an average of 468.5. The average of all is 292.5. So one expects 2 × 468.5 ÷ 292.5, about 3.2 strips in the next round. In fact it is three: 25, 27 and 16. The nought at the front has almost died out, after a single round, and nobody told the method that the first place is the most important one.</p>
{note('Short, low order schemata with above average fitness grow exponentially. These are the "building blocks" that crossover combines.', 'tip')}
''', kw=['schema theorem', 'building blocks', 'selection pressure', 'mutation rate'])

K.lesson('compare', 'Comparing hill climbing, annealing and genetic algorithms', f'''
<h3>A climber, a smith and a village</h3>
{src('slide Set 2, slide 86.')}
{versus('The slide 86 comparison', ['Feature', 'Hill climbing', 'Simulated annealing', 'Genetic algorithm'], [
    ['Inspiration', 'Climbing a hill', 'Annealing in metallurgy', 'Natural selection and evolution'],
    ['Search space', 'Local', 'Broad (with controlled randomness)', 'Very broad (population based)'],
    ['Moves to worse solutions', 'No', 'Yes (probabilistic)', 'Yes (via mutation and crossover)'],
    ['Avoids local optima', 'No', 'Yes', 'Yes'],
    ['Memory usage', 'Low', 'Medium', 'High'],
    ['Parameter tuning needed', 'Minimal', 'High (temperature, cooling)', 'High (population, mutation rate)'],
    ['Speed', 'Fast', 'Moderate', 'Slower (population evolution)'],
    ['Complexity', 'Simple', 'Moderate', 'High'],
    ['Best use case', 'Small or simple problems', 'Problems with many local optima', 'Complex optimisation problems']],
    'a GA is worth its cost when good solutions are built from parts that can be found separately and combined. Otherwise annealing or restarts are simpler.')}
<p>The climber has one attempt and always goes up. The smith has one attempt and sometimes goes down as well. The village has many attempts and mixes them. You pay for this breadth. If the taster needs an hour for each recipe, then fifty recipes in a hundred rounds are 5,000 hours. The climber would have been satisfied with a few dozen.</p>
<p>So ask yourself two questions. Is it cheap to try something out? And can a good piece of one solution be of use in another? If you answer yes twice, a genetic algorithm is worth a try. If the answer to the second question is no, mixing is only an expensive kind of dice throwing, and the climber with restarts is better.</p>
{scene('designing an antenna', '<p>NASA used an evolutionary algorithm to design the antenna of the ST5 spacecraft (2006). Each individual was a sequence of bending and branching instructions. The fitness came from a simulation of the radio pattern. The evolved shape looked like a bent paper clip that no engineer would draw, yet it met the mission needs, which is the classic strength of evolutionary search: it does not need intuition about what a good design looks like.</p>')}
<p>The antenna is a good example of both answers. A simulation can calculate quickly how well a bent wire receives. And a well-shaped piece of the wire remains useful if the rest looks different. What came out was so crooked that no engineer would have dared to suggest it. The method did not know that antennas are supposed to look tidy.</p>
''', kw=['comparison', 'slide 86', 'NASA antenna', 'evolutionary design'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Three times evolution</h3>
{ladder(
    '<p>A genetic algorithm copies nature: the fitter animals have more children, children mix their parents, and small random changes sometimes help. Over many generations the population gets better.</p>',
    '<p>Encode solutions as strings, choose parents by fitness (roulette, tournament, rank, elitism), cross over at a random point, mutate with a small probability. In the slide example the average fitness rose from 292.5 to 438.5 in one generation.</p>',
    '<p>The schema theorem explains why short, fit building blocks spread. Diversity matters: too much selection pressure leads to premature convergence on one local optimum. Encodings must keep children valid (order crossover for permutations).</p>',
    '<p>Research descendants include evolution strategies with self adapted mutation (CMA-ES), genetic programming that evolves programs as trees, neuroevolution of network weights and shapes (NEAT), and multi objective GAs (NSGA-II) that return a Pareto front of trade offs instead of one answer.</p>')}
<h3>A second example: the kites of Bielefeld</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every autumn there is a kite day on a hill near Bielefeld. Aylin and her grandfather Hermann have decided to build the kite that flies the highest. Neither of them knows much about it. &ldquo;Then we&rsquo;ll breed one,&rdquo; says Aylin, who is thirteen and has just read about it.</p>
<p>Hermann laughs, but he joins in. They decide on six things that can be different: width, length, bend of the cross stick, length of the tail, where the string is attached, paper or foil. In a row, like a telephone number. &ldquo;What belongs together goes side by side,&rdquo; says Aylin. &ldquo;Width and length, and tail and string point.&rdquo;</p>
<p>On the first weekend they build eight kites from what is lying around, all different, thrown together with a die. On the hill each one gets three minutes, and Aylin measures with a protractor how high it gets. One reaches 61 degrees, four are around 30, three do not get off the ground.</p>
<p>In the evening they sit at the kitchen table. &ldquo;The best gets more children,&rdquo; says Aylin. &ldquo;But not all of them. We&rsquo;ll draw three, and the best of them may.&rdquo; They do that twice for each new kite, and then she cuts the two rows of numbers apart with scissors and glues them together again. &ldquo;Front from this one, back from that one.&rdquo; At the very end she throws a die for each number. With a six it is changed. With one kite this turns the tail from two metres into four. &ldquo;Nonsense,&rdquo; says Hermann, &ldquo;it&rsquo;ll be far too heavy.&rdquo;</p>
<p>The second weekend: 58, 52, 64, and five in the thirties. The third: four over 60. On the fourth there is a storm, and suddenly the one with the four-metre tail, which had been lying at the back of the garage since then, is the only one that stays quietly in the sky. 71 degrees. &ldquo;So it wasn&rsquo;t nonsense,&rdquo; says Hermann. &ldquo;On that day it was,&rdquo; says Aylin. &ldquo;It was only good when there was wind.&rdquo;</p>
<p>That gives her something to think about. In the fifth round nearly all the kites have a long tail, because the storm preferred it. On kite day the air is mild. Her best one gets to 48 degrees. The winner is a shop-bought one.</p>
<p>On the way home they agree on what went wrong. It was not the breeding. &ldquo;We measured on one day and bred for that day,&rdquo; says Aylin. &ldquo;Next year each one has to go up three times, in different winds, and only the average counts.&rdquo; Hermann nods. &ldquo;And we&rsquo;ll put two aside that aren&rsquo;t good. So that we still have something different when the weather changes.&rdquo;</p>
<p>The following spring Hermann builds a wind tunnel out of a big fan and a cardboard box, for small models. &ldquo;Fifty kites in one afternoon,&rdquo; he says. He has understood which part of the whole thing was expensive. Building and measuring, not thinking.</p>
<h3>A wrong belief: evolution finds the best solution by itself</h3>
<p>Evolution finds what the taster rewards. If the taster only comes on stormy days, one gets storm kites. If in a program one rewards &ldquo;fast&rdquo; and forgets &ldquo;correct&rdquo;, then after a hundred rounds one gets something that is very quick to give a wrong answer. This has happened again and again, and the results are sometimes funny and sometimes expensive. The work does not lie in the mixing, that is twenty lines. It lies in measuring what one really wants.</p>
''', kw=['schema', 'premature convergence', 'CMA-ES', 'genetic programming', 'NEAT', 'NSGA-II'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A genetic algorithm has many attempts at the same time, written as strips. Good ones have more children, children get a front from one parent and a back from the other, and now and then a position changes by chance. Mixing helps if neighbouring positions belong together. Mutation brings back what has been lost. Short, good pieces prevail by themselves. And everything stands or falls with the taster: you get what you measure.</p>
{recap([
    'A <b>genetic algorithm</b> evolves a population of chromosomes (strings of genes) using a fitness function.',
    'Each generation: <b>selection</b> by fitness, <b>crossover</b> at a cut point, <b>mutation</b> with a small probability.',
    'Roulette wheel: P(i) = f<sub>i</sub> ⁄ ∑f, expected copies f<sub>i</sub> ⁄ f̄. Slide example: 169, 576, 64, 361, total 1170, chances 0.14, 0.49, 0.06, 0.31.',
    'After one generation the children are 01100, 11001, 11011, 10000 with best fitness 729 (x = 27).',
    'Crossover helps when good solutions are built from blocks. GAs search broadly but use more memory and need more tuning than hill climbing or annealing.'],
    'chapter 5.1 turns to problems with explicit constraints: constraint satisfaction.')}
<p>Something for today: ask two people for their recipe for the same simple thing, tea or scrambled eggs. Write both in the same number of steps. Cut them in the middle, swap the halves, and read them out. Decide which of the two children you would cook, and which piece of it is the good one.</p>
{nbcard('genetic-algorithms', 'Compute the slide fitness table, spin a roulette wheel, then write crossover, mutation and one full generation yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In a genetic algorithm, a chromosome is', ['One bit', 'A full candidate solution', 'The fitness function', 'The population size'], 1,
       'A string of genes.', 'Each individual is one chromosome.')
K.quiz('e', 'Which operator swaps the tails of two parents after a cut point?', ['Mutation', 'Selection', 'Crossover', 'Elitism'], 2,
       'Two parents.', 'Crossover mixes the parents.')
K.quiz('e', 'In the slide example, what is the fitness of 11000?', ['24', '576', '361', '169'], 1,
       'x = 24.', '24² = 576.')
K.quiz('e', 'Roulette wheel selection picks an individual with probability', ['Equal for all', 'Proportional to its fitness', 'Proportional to its length', 'Only the best'], 1,
       'Slice size.', 'P(i) = f<sub>i</sub> ⁄ ∑f.')
K.quiz('m', 'Crossing 0110|1 with 1100|0 after bit 4 gives', ['01100 and 11001', '01101 and 11000', '01000 and 11101', '11100 and 01001'], 0,
       'Swap the last bit.', '0110 + 0 = 01100 and 1100 + 1 = 11001.')
K.quiz('m', 'Which selection method never loses the best individual?', ['Roulette wheel', 'Tournament', 'Elitism', 'Random'], 2,
       'Copy it unchanged.', 'Elitism keeps the best few as they are.')
K.quiz('m', 'Which mutation keeps a tour of cities valid?', ['Bit flip', 'Swap two cities', 'One point crossover', 'Adding a city'], 1,
       'Permutations.', 'Swapping two positions keeps every city exactly once.')
K.quiz('m', 'In the AIMA 8 queens GA, the fitness of a solution is', ['0', '8', '28', '56'], 2,
       'Non attacking pairs.', '8 × 7 ⁄ 2 = 28 pairs, none attacking.')
K.quiz('h', 'Premature convergence means', ['The GA finds the global optimum early', 'The population loses diversity and settles on a local optimum', 'Mutation is too high', 'Crossover is skipped'], 1,
       'Everyone looks the same.', 'Strong selection can make all individuals copies of one good but not best solution.')
K.quiz('h', 'According to the schema theorem, which schemata grow fastest?', ['Long and high order with low fitness', 'Short, low order, above average fitness', 'Any schema with a 0', 'Only the full string'], 1,
       'Building blocks.', 'They are rarely broken by crossover or mutation and are selected more.')
K.quiz('x', 'In the style of a Stanford CS221 question: all individuals have fitness between 1000 and 1001. Why does roulette wheel selection work badly, and what fixes it?', ['It works well, no fix', 'All chances are almost equal, so selection pressure vanishes. Use rank or tournament selection', 'Fitness must be negative', 'Use more crossover'], 1,
       'Look at f ⁄ ∑f.', 'Each gets about 1 ⁄ n of the wheel, so the GA becomes a random search. Rank and tournament depend only on order.')
K.quiz('x', 'In the style of an IISc exam: when is a GA likely to beat random restart hill climbing?', ['When the encoding places related decisions next to each other so crossover combines good blocks', 'When the fitness has one smooth peak', 'When the population is 1', 'Never'], 0,
       'What crossover needs.', 'Without meaningful blocks, crossover is just a large random mutation.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Total fitness of 01101, 11000, 01000, 10011 under f(x) = x².', '1170', '169 + 576 + 64 + 361.',
       ['169 + 576 = 745.', '64 + 361 = 425.', eq('745 + 425 = 1170')], check=1170)
K.calc('e', 'Average fitness of that population.', '292.5', '1170 ⁄ 4.',
       ['Total 1170.', '4 strings.', eq('292.5')], check=292.5)
K.calc('e', 'Fitness of the child 11011.', '729', 'x = 27.',
       ['11011 = 16 + 8 + 2 + 1 = 27.', '27².', eq('729')], check=729)
K.calc('m', 'Selection chance of 11000 (2 decimals).', '0.49', '576 ⁄ 1170.',
       ['576 ⁄ 1170.', '= 0.4923.', eq('≈ 0.49')], check=576 / 1170, tol=0.005)
K.calc('m', 'Expected copies of 10011 (2 decimals).', '1.23', '361 ⁄ 292.5.',
       ['f ⁄ average.', '361 ⁄ 292.5 = 1.234.', eq('≈ 1.23')], check=361 / 292.5, tol=0.005)
K.calc('m', 'Average fitness of the new population 144, 625, 729, 256.', '438.5', 'Sum ⁄ 4.',
       ['144 + 625 = 769. 729 + 256 = 985.', '769 + 985 = 1754.', eq('1754 ⁄ 4 = 438.5')], check=438.5)
K.calc('m', 'AIMA 8 queens: selection chance of the board with fitness 24, out of 24 + 23 + 20 + 11 (percent, whole number).', '31', '24 ⁄ 78.',
       ['Total 78.', '24 ⁄ 78 = 0.3077.', eq('≈ 31 percent')], check=24 / 78 * 100, tol=0.5)
K.calc('h', 'Chance a 5 bit string has no mutation when each bit flips with p = 0.01 (3 decimals).', '0.951', '0.99⁵.',
       ['Each bit survives with 0.99.', '0.99⁵.', eq('≈ 0.951')], check=0.99 ** 5, tol=0.001)
K.calc('h', 'Schema 1**** in the slide population: expected copies next generation using m × f(H) ⁄ f̄ (1 decimal).', '3.2', 'm = 2, f(H) = 468.5.',
       ['f(H) = (576 + 361) ⁄ 2 = 468.5.', '2 × 468.5 ⁄ 292.5.', eq('≈ 3.2')], check=2 * 468.5 / 292.5, tol=0.05)
K.calc('x', 'In the style of a CMU 10-707 problem: tournament selection with k = 2 (pick 2 at random with replacement, keep the fitter). What is the chance the best of n = 4 individuals wins one tournament? Give a decimal.', '0.4375', '1 − (3 ⁄ 4)².',
       ['The best wins if it is picked at least once.', 'P(not picked in 2 draws) = (3 ⁄ 4)² = 0.5625.', eq('1 − 0.5625 = 0.4375')], check=1 - 0.75 ** 2)

# ---------------------------------------------------------------- assignments
K.assign('xover', 'e', 'Crossover and mutation',
         '<p>Write <code>crossover(a, b, cut)</code> that returns [child1, child2]: child1 is a[:cut] + b[cut:] and child2 is b[:cut] + a[cut:]. Also write <code>flip(s, i)</code> that returns s with bit i flipped (0 to 1 or 1 to 0).</p>',
         '''
def crossover(a, b, cut):
    # your code here
    pass

def flip(s, i):
    # your code here
    pass
''', [("crossover('01101', '11000', 4)", ['01100', '11001']), ("crossover('11000', '10011', 2)", ['11011', '10000']),
      ("flip('01101', 0)", '11101'), ("flip('01101', 4)", '01100')],
         '''
def crossover(a, b, cut):
    child1 = a[:cut] + b[cut:]
    child2 = b[:cut] + a[cut:]
    return [child1, child2]

def flip(s, i):
    if s[i] == "0":
        new_bit = "1"
    else:
        new_bit = "0"
    return s[:i] + new_bit + s[i + 1:]
''', 'Use string slices. A string cannot be changed in place, so build a new one.', '<p>These are the two crossovers of the slide example.</p>')
K.assign('table', 'm', 'The fitness table of one generation',
         '<p>Write <code>ga_table(population)</code> for f(x) = x² where each member is a bit string. Return [fitness list, total, chances rounded to 2 decimals, expected copies rounded to 2 decimals].</p>',
         '''
def ga_table(population):
    # your code here
    pass
''', [("ga_table(['01101', '11000', '01000', '10011'])", [[169, 576, 64, 361], 1170, [0.14, 0.49, 0.05, 0.31], [0.58, 1.97, 0.22, 1.23]]),
      ("ga_table(['00001', '00010'])", [[1, 4], 5, [0.2, 0.8], [0.4, 1.6]])],
         '''
def ga_table(population):
    fitness = []
    for s in population:
        x = int(s, 2)
        fitness.append(x * x)
    total = sum(fitness)
    average = total / len(fitness)
    chances = []
    copies = []
    for f in fitness:
        chances.append(round(f / total, 2))
        copies.append(round(f / average, 2))
    return [fitness, total, chances, copies]
''', 'int(s, 2) reads a bit string as a number.', '<p>64 ⁄ 1170 = 0.0547, which rounds to 0.05. The slide shows 0.06, rounding up by hand.</p>')

K.must('GA words', 'Gene, chromosome, population, fitness, selection, crossover, mutation.')
K.must('Roulette wheel', 'P(i) = f<sub>i</sub> ⁄ ∑f. Expected copies f<sub>i</sub> ⁄ f̄.')
K.must('Slide example', 'Fitness 169, 576, 64, 361, total 1170, average 292.5. Children 01100, 11001, 11011 (729), 10000.')
K.must('Other selections', 'Tournament, rank, elitism. Rank and tournament ignore the scale of fitness.')
K.must('When GAs help', 'When good solutions are built from blocks crossover can combine. Watch diversity to avoid premature convergence.')

T = K.topic(
    slug='genetic-algorithms', topic='genetic-algorithms', step=(4, 'Local and evolutionary search', 'cai-local', 'Improve one state or a population step by step when the space is too big to explore: hill climbing, annealing and genetic algorithms.', 'College'),
    title='Genetic algorithms', short='Genetic algorithms', badge='4.2', minutes=45,
    lead='Search with a whole population that evolves: fitter solutions get more children, children mix their parents, and small mutations keep variety. Follow the slide example that maximises x² one generation at a time.',
    desc='Genes, chromosomes and fitness, the GA loop, the x² worked example with its tables, roulette wheel, tournament, rank and elitism, crossover and mutation types, 8 queens, the schema theorem and the slide comparison of hill climbing, annealing and GAs.',
    summary='Population, fitness, selection, crossover and mutation, the slide x² example, and when a GA beats other local search.',
    keywords=['genetic algorithm', 'crossover', 'mutation', 'roulette wheel', 'tournament selection', 'schema theorem', 'evolutionary search'],
    recap='<p>Select by fitness, cross over, mutate, repeat. The slide example lifts the best fitness from 576 to 729 in one generation.</p>',
    nb={'gen1': 'One generation of the slide x² example', 'roulette': 'Roulette wheel selection'})
