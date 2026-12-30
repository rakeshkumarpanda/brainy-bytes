# Chapter 3.2: designing heuristics. Source: slide Set 2, slides 54 to 57 and 67 to 70 (what a heuristic is, food
# for thought IV and V on finding and comparing heuristics) and the class of 31 January 2026. The 8 puzzle
# heuristics, relaxed problems, dominance, pattern databases and the effective branching factor follow Russell and
# Norvig, AIMA 4th ed., section 3.6. The table of nodes generated is our own run: 100 random 8 puzzle states for
# each solution depth, graph search, counting generated nodes (tools in this repository can reproduce it).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('h12', r'''
# Two heuristics for the 8 puzzle. A state is a list of 9 numbers read row by row, 0 is the blank.
start = [7, 2, 4,
         5, 0, 6,
         8, 3, 1]
goal = [0, 1, 2,
        3, 4, 5,
        6, 7, 8]

def misplaced(state):                     # h1: tiles not in their goal square
    count = 0
    for i in range(9):
        if state[i] != 0 and state[i] != goal[i]:
            count = count + 1
    return count

def manhattan(state):                     # h2: total up, down, left, right distance of every tile
    total = 0
    for i in range(9):
        tile = state[i]
        if tile != 0:
            j = goal.index(tile)
            total = total + abs(i // 3 - j // 3) + abs(i % 3 - j % 3)
    return total

print("h1 =", misplaced(start))
print("h2 =", manhattan(start))
''')

K.code('bstar', r'''
# Effective branching factor: find b so that 1 + b + b^2 + ... + b^d = N + 1.
# We use halving (bisection): the left side grows with b, so we can squeeze b between two bounds.
def tree_size(b, d):
    total = 0
    for i in range(d + 1):
        total = total + b ** i
    return total

def effective_b(N, d):
    low = 1.0
    high = 10.0
    for step in range(20):
        mid = (low + high) / 2
        if tree_size(mid, d) < N + 1:
            low = mid
        else:
            high = mid
    return round(low, 2)

print("N = 52, d = 5:", effective_b(52, 5))
# try effective_b(57, 12) and effective_b(164, 12), the A* runs with h2 and h1 at depth 12
''')

K.lesson('idea', 'Two heuristics for the 8 puzzle', f'''
<h3>Two views of an untidy kitchen</h3>
<p>Two people come into a kitchen after a party. &ldquo;How long will it take?&rdquo; asks the first. The second counts the things that are not in their place: eight. &ldquo;So at least eight moves.&rdquo; That is true. For each thing one has to go at least once.</p>
<p>The first looks more closely. The big pot belongs right at the other end, that is four steps. The glass only has to go one shelf up. She adds up the distances and gets to eighteen. &ldquo;At least eighteen.&rdquo; That is true as well, and it says more.</p>
<p>Neither has tidied up anything yet. Both have made an estimate that is certainly not too high. The second one is better, because it is closer to the truth.</p>
{src('slide Set 2, slides 54 to 56 (food for thought IV), and AIMA 4th ed., section 3.6.')}
<p>This chapter is about where such estimates come from. The kitchen is a puzzle here: eight tiles in a frame with nine places, and one is empty. One may slide a tile into the gap. On average it takes about 22 moves to sort a mixed-up one.</p>
{fxs(
    fx('h1: misplaced tiles', 'h1(n) = number of tiles not in their goal square', 'Every misplaced tile needs at least one move.'),
    fx('h2: Manhattan distance', 'h2(n) = ∑<sub>tiles</sub> (|row − goal row| + |column − goal column|)', 'Every tile needs at least as many moves as its distance in rows plus columns.', key=True))}
<p>h1 is the first person in the kitchen: how many tiles are in the wrong place? h2 is the second: how far is each tile from its place, in rows and columns together? This is also called Manhattan distance, because in the middle of New York one cannot walk diagonally through the blocks of houses either.</p>
{viz('puzzle8', s='7 2 4 5 0 6 8 3 1', t='0 1 2 3 4 5 6 7 8')}
<p>In the animation you see tile by tile what is added. In the top row the starting position is 7 2 4, then 5, gap, 6, then 8 3 1. All eight are in the wrong place, so h1 = 8. The distances are 3 + 1 + 2 + 2 + 2 + 3 + 3 + 2 = 18. You can type in your own position, with 0 for the gap.</p>
{code('h12')}
<p>The program calculates the row with <code>i // 3</code> and the column with <code>i % 3</code>. Place 7, for instance, is in row 2 and column 1, because 7 divided by 3 is 2 with a remainder of 1. Then it takes the difference between where the tile is and where it belongs. The gap is not counted. That is not a detail. If you counted it too, one single slide would change the sum by up to 2, and then the estimate could be too high.</p>
<p>In reality this position needs 26 moves. 8 is a long way off, 18 is much closer, neither is too high.</p>
{wwh('A good heuristic is admissible (never too big) and as large as possible, so it is close to the true cost h*.',
     'The closer h is to h*, the fewer nodes A* expands. With h = h* A* walks straight to the goal. With h = 0 it is uniform cost search.',
     'Find h by solving an easier version of the problem exactly (a relaxed problem), or by storing exact costs of sub problems (pattern databases), and take the max of several admissible heuristics.')}
''', kw=['8 puzzle', 'misplaced tiles', 'Manhattan distance', 'h1', 'h2', 'admissible heuristic'])

K.lesson('relax', 'Relaxed problems: where heuristics come from', f'''
<h3>If only there were no walls</h3>
<p>A child is asked how long it takes to get from her room to the ice cream shop. She says: &ldquo;If I could fly, two minutes.&rdquo; That sounds like a silly answer. In fact it is a very useful one, because now we know: it will not be less than two minutes. Whoever may do more is never slower than somebody who may do less.</p>
<p>That is the trick with which nearly all good estimates are made. You take the real problem and cross out a rule. Now it is easier, and you can solve it exactly. The answer to the easy problem is a lower limit for the difficult one. This is called a relaxed problem.</p>
<p>Why does this always work? Because the real solution is still allowed. If the child may fly, she may still walk. So the best solution with flying is at most as long as the best one on foot.</p>
<p>With the puzzle the rule is: a tile may go from A to B if A is next to B and B is empty. There are two conditions, and one can cross out each of them.</p>
{table(['Real rule: a tile can move from square A to square B if', 'Remove this part', 'Heuristic you get'], [
    ['A is next to B and B is blank', '"and B is blank"', 'h2: Manhattan distance'],
    ['A is next to B and B is blank', '"A is next to B"', 'Gaschnig\'s heuristic: number of swaps with the blank'],
    ['A is next to B and B is blank', 'both conditions', 'h1: misplaced tiles (each tile jumps in one move)']])}
<p>If you cross out &ldquo;B is empty&rdquo;, the tiles can slide over one another. Then each one goes by the shortest way to its place, and that is h2. If you cross out both, each tile simply jumps, one move per tile, and that is h1. If you cross out only &ldquo;A is next to B&rdquo;, you get a third one that hardly anybody knows.</p>
<p>So the two estimates from the kitchen did not fall from the sky. They came from crossing out words in a sentence. You can do that with your own problem too: write down the rules as sentences, take a pencil, cross something out, and see whether what is left is easy.</p>
{table(['Problem', 'Relaxation', 'Heuristic'], [
    ['Romania road trip', 'You may fly in a straight line', 'Straight line distance h<sub>SLD</sub>'],
    ['Robot on a grid with walls', 'No walls', 'Manhattan or octile distance'],
    ['Water jugs, get 2 litres', 'Pour any amount you like', '0 if a jug holds 2, else 1'],
    ['Travelling salesperson', 'The tour need not be a cycle', 'Cost of a minimum spanning tree']])}
<p>Try this out with something from your own kitchen. You want to know how long it takes to cook a meal with three dishes. The rules are: one hob, one cook, and the sauce needs the stock from the soup. Cross out &ldquo;one hob&rdquo;, and only the cook&rsquo;s hands count. Cross out &ldquo;one cook&rdquo;, and only the longest dish counts. Cross out &ldquo;the sauce needs the stock&rdquo;, and everything can begin at once. Each time you get a different lower limit. The biggest of them is the best one, and none of them can be too high.</p>
{note('The relaxed problem must be easy to solve, or computing h will cost more than the search saves. Manhattan distance is a sum of independent tile problems, which takes 9 small steps.', 'tip')}
<p>The warning in the note is the reason why one does not always cross out as little as possible. If you cross out only a tiny rule, the problem remains hard, and the estimate takes longer than the search it is supposed to shorten. It should be a tool that you can use a million times in a second.</p>
{scene('food for thought V from the slides', '<p>Making a cup of tea: a relaxation lets you do every step at once, so h = number of steps not done yet (water not boiled, no tea, no milk, ...). It is admissible because every step must still be done at least once. For buying a book, h = number of checkout stages left. For a doctor, h might be the number of tests still needed to separate the remaining possible diseases.</p>')}
''', kw=['relaxed problem', 'relaxation', 'Gaschnig', 'minimum spanning tree', 'straight line distance'])

K.lesson('dominance', 'Dominance and combining heuristics', f'''
<h3>The two weather forecasters</h3>
<p>Two forecasters each tell you every morning how much rain there will be at least. Neither has ever said too much. The first says 2 millimetres, the second 5. On another day 1 and 1. On another 0 and 3. If the second is never below the first, there is no reason to listen to the first any more.</p>
<p>With estimates that is called dominance. If h2 is at least as big as h1 everywhere and neither says too much, then h2 wins.</p>
{fxs(
    fx('Dominance', 'h2 dominates h1 if h2(n) ≥ h1(n) for every n, and both are admissible', 'Then A* with h2 expands no more nodes than A* with h1 (apart from ties).', key=True),
    fx('Why', 'A* surely expands every n with f(n) &lt; C*, that is h(n) &lt; C* − g(n)', 'A node with h2(n) &lt; C* − g(n) also has h1(n) &lt; C* − g(n). So every node expanded with h2 is also expanded with h1.'),
    fx('Combining', 'h(n) = max(h1(n), ..., hk(n))', 'The max of admissible heuristics is admissible, and it dominates each of them. The max of consistent heuristics is consistent.', key=True))}
<p>The reason is in the middle box, and it is short. A* has to look at each place whose total is below the best price. If the estimate is bigger, fewer places are below it. The search gets smaller, and it never gets bigger.</p>
<p>And if none of them always wins? Then you simply ask both and take the bigger number. Two people who never say too much still do not say too much if you listen to the louder one.</p>
{steps('Worked example: Manhattan dominates misplaced', [
    'A misplaced tile is at distance at least 1 from its goal square.',
    'So each misplaced tile adds 1 to h1 and at least 1 to h2. A tile in place adds 0 to both.',
    'So h2(n) ≥ h1(n) for every n.',
    eq('the start state: h2 = 18 ≥ h1 = 8')])}
<p>A tile that is wrong is at least one step away. So with h1 it counts exactly 1, with h2 at least 1. If it is right, it counts 0 with both. So tile by tile h2 is at least as big.</p>
<h3>How much is that worth</h3>
<p>One can argue for a long time about whether 18 is much better than 8. Or one can measure it. Here 100 random positions were solved for each difficulty.</p>
{table(['Depth d', 'BFS nodes', 'A*(h1) nodes', 'A*(h2) nodes', 'b* BFS', 'b* h1', 'b* h2'], [
    ['2', '7', '6', '6', '2.15', '2.00', '2.00'],
    ['6', '81', '17', '15', '1.83', '1.31', '1.26'],
    ['10', '602', '72', '34', '1.74', '1.35', '1.21'],
    ['12', '1,580', '164', '57', '1.72', '1.38', '1.23'],
    ['16', '10,198', '953', '207', '1.68', '1.42', '1.27'],
    ['20', '47,880', '5,508', '725', '1.63', '1.45', '1.29']])}
<p>Go to the row with 20. Without any estimate there are 47,880 slips. With h1 there are 5,508. With h2 there are 725. The computer is the same, the program is the same, the answer is the same. Only a different sum in one line, and the work shrinks to about a sixty-sixth.</p>
<p>Then compare with the row for 2. There it is 7, 6 and 6. With easy tasks a good estimate brings nothing at all. If you only ever test on small examples, you will not notice what you have built.</p>
''', kw=['dominance', 'max of heuristics', 'effective branching factor', 'experiment'])

K.lesson('pdb', 'Pattern databases and learned heuristics', f'''
<h3>The removal man&rsquo;s little book</h3>
<p>An old removal man has a little book. In it there is, for every stairwell in the town, how long it takes to get a piano up there. He did not think up these numbers. He measured each one once. If somebody asks him now, he does not have to calculate anything. He looks it up.</p>
<p>The Manhattan distance has a weakness: it looks at each tile by itself. If tile 1 and tile 2 are in the right row but the wrong way round, it says &ldquo;one step each&rdquo;. In reality one has to get out of the way, and that costs extra. In order to know that, one would have to have looked at both together.</p>
<p>One can do that beforehand. One takes, for instance, tiles 1 to 4, treats all the others as blank wood, and calculates exactly once for every possible arrangement of these four how many moves it takes at least. That goes into a book, or rather into a table in memory. During the search one only looks it up.</p>
{wwh('A pattern database (PDB) stores the exact cost to solve a sub problem, for example to put tiles 1 to 4 in place while the other tiles count as "don\'t care", for every possible position of those tiles.',
     'Manhattan distance treats tiles as independent, so it misses how tiles block each other. A PDB captures those interactions exactly for a group of tiles, giving a much larger admissible h.',
     'Before the search, run a backward BFS from the goal in the abstract space of the pattern tiles and store each cost in a table. During the search, look up the pattern of the current state. Take the max over several PDBs.')}
<p>This is called a pattern database. For four tiles and the gap there are 9 × 8 × 7 × 6 × 5 = 15,120 entries. A computer has calculated that in a moment, and a telephone can hold it without any trouble.</p>
{fxs(
    fx('Disjoint pattern databases', 'h = PDB(tiles 1 to 4) + PDB(tiles 5 to 8)', 'Adding two PDBs is admissible only if each counts only the moves of its own tiles. Then no move is counted twice.', key=True),
    fx('Size of a PDB', 'for k pattern tiles plus the blank on 9 squares: 9! ⁄ (9 − k − 1)! entries', 'For k = 4: 9 × 8 × 7 × 6 × 5 = 15,120 entries.'))}
<p>If you have one book for tiles 1 to 4 and one for 5 to 8, you would like to add them up. Careful: if both books count every move, some moves are counted twice, and then the sum may be too high. So in each book only the moves of its own tiles are counted. Then no move turns up twice, and one may add.</p>
<p>It is like splitting a bill. If both of you put the bottle of water on your list, the total is wrong.</p>
{deep('learning heuristics from data', '<p>A heuristic can be learned: solve many random instances, record features of each state (Manhattan distance, linear conflicts, number of tiles in the right row) and the true cost, and fit a model such as a linear regression h(n) = c1 x1(n) + c2 x2(n). A learned h is usually not admissible, so A* loses its guarantee, but it can find near optimal answers much faster. DeepCubeA (2019) learned a neural network heuristic for the Rubik\'s cube with reinforcement learning and solved it with weighted A*.</p>')}
''', kw=['pattern database', 'disjoint pattern database', 'learned heuristic', 'DeepCubeA'])

K.lesson('maths', 'The maths: effective branching factor', f'''
<h3>How wide is the tree really</h3>
<p>A gardener wants to know how strongly a hedge branches out, without counting every fork. He counts all the twigs, measures how high it is, and asks: if it had branched evenly everywhere, how many branches would there have been at each fork? That does not have to be a whole number. 1.9 is a perfectly good answer.</p>
{fxs(fx('Effective branching factor b*', 'N + 1 = 1 + b* + (b*)² + ... + (b*)<sup>d</sup>', 'N nodes generated for a solution at depth d. b* is the branching factor a uniform tree of depth d would need to hold N + 1 nodes. A good heuristic has b* close to 1.', key=True))}
<p>N is the number of slips that A* has written, d is how deep the solution was. b* is the even branching that fits both. The closer to 1, the straighter the search went to the goal.</p>
<p>The nice thing about this number is that it hardly depends on how difficult the task was. So one can measure it on small examples and get an idea of how it will be on big ones.</p>
{steps('Worked example: N = 52, d = 5', [
    'We need 1 + b + b² + b³ + b⁴ + b⁵ = 53.',
    'b = 1.9: 1 + 1.9 + 3.61 + 6.86 + 13.03 + 24.76 = 51.2, a bit low.',
    'b = 1.92: 1 + 1.92 + 3.69 + 7.08 + 13.59 + 26.09 = 53.4, a bit high.',
    eq('b* ≈ 1.92')])}
<p>Take the two numbers 57 and 164 from the table in the row with depth 12. For the same tasks A* wrote 57 slips with the Manhattan distance and 164 with the misplaced tiles. That sounds like &ldquo;three times as good&rdquo;. In branches it is 1.23 against 1.38. The second way of putting it is more honest, because it also says what will happen at depth 24. There it will no longer be three times as good, but about three times three.</p>
<p>There is no neat formula for this. One tries it out. 1.9 is a little too small, 1.92 a little too big, so it lies in between.</p>
{code('bstar')}
<p>The program does the same thing more systematically. It takes the middle between 1 and 10 and checks whether that is too big or too small. Then it throws away the half in which the answer cannot be, and does it again, twenty times. After that the uncertainty is less than a hundred-thousandth. This is how one looks up a word in a thick dictionary: open it in the middle, further forward or further back, and again.</p>
{steps('Worked example: what one heuristic is worth', [
    'At d = 20, b* = 1.63 for BFS and 1.29 for A*(h2).',
    '1.63²⁰ ≈ 17,500 and 1.29²⁰ ≈ 163.',
    eq('a smaller b* compounds over every level, which is why a good h wins by orders of magnitude')])}
<p>1.63 and 1.29 do not look like much of a difference. But this number is multiplied by itself twenty times. It is like interest: a small difference in the percentage, and after twenty years a completely different sum of money.</p>
''', kw=['effective branching factor', 'bisection', 'b star'])

K.lesson('compare', 'Comparing heuristics', f'''
<h3>Which ruler for which job</h3>
{versus('Heuristics for the 8 puzzle', ['Heuristic', 'Admissible', 'Value at the start state', 'Cost to compute', 'Nodes at d = 20'], [
    ['h = 0 (uniform cost)', 'Yes', '0', 'None', 'about 48,000 (BFS)'],
    ['h1 misplaced tiles', 'Yes', '8', '9 checks', '5,508'],
    ['h2 Manhattan', 'Yes', '18', '9 small sums', '725'],
    ['max(h1, h2)', 'Yes', '18 (= h2, since h2 dominates)', 'Both', '725'],
    ['Pattern database', 'Yes', 'At least as large as one group of tiles needs', 'One table lookup, after building the table', 'Much fewer'],
    ['h* (perfect)', 'Yes', '26', 'As hard as the problem', '26 (straight to the goal)']],
    'pick the largest admissible heuristic that is cheap to compute. Dominance tells you which is better without running anything.')}
<p>In the last column but one you see what the calculation costs, in the last one what it saves. Nine small additions instead of nine comparisons, and in return about seven times fewer slips. That is a good deal. With a pattern database you pay once beforehand, and then only for looking things up.</p>
<p>There is no reason to calculate the maximum of h1 and h2 here, for h2 always wins anyway. It is worth it when you have two estimates that are strong in different situations.</p>
{note('Larger is better only while h stays admissible. 2 × h2 is larger, but it overestimates, so A* may then return a longer solution.', 'warn')}
<p>The warning is the most frequent mistake when improving. &ldquo;18 is better than 8, so 36 is even better.&rdquo; No. 36 is more than the 26 that it really takes. From the lower limit it has become a wrong claim, and A* believes it.</p>
''', kw=['heuristic comparison', 'pattern database', 'perfect heuristic'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From tidying up to the theory</h3>
{ladder(
    '<p>A heuristic is a smart guess. For the sliding puzzle, count how far each tile is from home. The better the guess, the less you need to try.</p>',
    '<p>Get admissible heuristics from relaxed problems. If h2 ≥ h1 everywhere, A* with h2 expands no more nodes. Measure a heuristic with the effective branching factor b*. Combine heuristics with max.</p>',
    '<p>Pattern databases store exact abstract costs, disjoint PDBs can be added, and the 15 puzzle is solved optimally in milliseconds with them. The time to compute h must be weighed against the nodes saved.</p>',
    '<p>Research looks at heuristics from abstraction hierarchies, landmark heuristics in planning (chapter 8.2), cost partitioning to add many heuristics safely, and neural heuristics trained by self play (DeepCubeA), with work on keeping bounded suboptimality when h is learned.</p>')}
<h3>A second example: the piano tuner of Szombathely</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Eszter tunes pianos in and around Szombathely. On Monday she has nine appointments in nine villages, and she may choose the order. She wants to be home as early as possible. Her son Bence, who is seventeen, writes a program that searches with A*. But it needs an estimate: if she has already been to four villages, how many minutes will the rest take at least?</p>
<p>His first idea: &ldquo;Number of villages still to go, times the shortest distance that there is.&rdquo; The shortest is 6 minutes, so with five villages it is 30. That is certainly not too much. The program runs, and runs, and after ten minutes he switches it off.</p>
<p>&ldquo;What does it say?&rdquo; asks Eszter. &ldquo;It thinks that everything still ahead of you is only half an hour,&rdquo; says Bence, &ldquo;so it believes that every beginning is good.&rdquo; She looks at the map. &ldquo;But to Kőszeg alone it&rsquo;s 25.&rdquo;</p>
<p>So he crosses out rules. The real rule is: she has to visit all the villages, one after another in one go, and get home at the end. He first crosses out &ldquo;one after another in one go&rdquo;. Then it is enough if the villages are somehow joined together, like islands that are to be connected with bridges as cheaply as possible. He may branch off wherever he likes. This is easy to calculate: always build the shortest bridge that connects something new.</p>
<p>&ldquo;But I can&rsquo;t be in two places at once,&rdquo; says Eszter. &ldquo;That&rsquo;s exactly it,&rdquo; says Bence. &ldquo;You may do less than my bridges. So you need at least as long.&rdquo; For the five villages the bridges come to 71 minutes. The real best route for them takes 88. So 71 is not too much, and it is a lot closer to the truth than 30.</p>
<p>The program is finished before he has taken his hand off the keyboard.</p>
<p>Then he becomes daring. &ldquo;88 is on average about 1.25 times as much as 71,&rdquo; he says. &ldquo;If I multiply by 1.25, it&rsquo;s even more accurate.&rdquo; It becomes even faster. On Wednesday it suggests a route to Eszter that seems strange to her. She changes two villages around on a piece of paper and is 9 minutes faster. &ldquo;Your machine was wrong,&rdquo; she says. Bence looks at it for a long time. With one group of villages the bridges came to 80 and the best route to 90. 80 times 1.25 is 100. The estimate had said too much, and the right route was thrown out.</p>
<p>He takes the 1.25 out again. For Monday, when there are only nine, it is fast enough as it is.</p>
<p>In the evening he explains it to his mother with her own trade. &ldquo;When you listen to a string and say &rsquo;at least a quarter turn&rsquo;, you can&rsquo;t go wrong. You turn, listen, and turn some more. If you said &rsquo;about half a turn&rsquo; and it was too much, the string could break.&rdquo; Eszter nods. &ldquo;And how do you know that it&rsquo;s at least a quarter?&rdquo; &ldquo;Because of the bridges,&rdquo; says Bence. &ldquo;It isn&rsquo;t a feeling. It&rsquo;s a sum that has been solved exactly, only for a world that is a bit easier than yours.&rdquo;</p>
<h3>A wrong belief: good estimates come from experience and intuition</h3>
<p>Intuition helps to find a rule that one could cross out. But whether an estimate is admissible is not a matter of feeling. If it is the exact solution of an easier problem, then it is certain, without any test. If it was guessed because it &ldquo;usually fits&rdquo;, then you can test a thousand examples and the thousand and first will be the one that costs you the best solution.</p>
''', kw=['abstraction', 'landmarks', 'cost partitioning'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A good estimate never says too much and is otherwise as big as possible. You get one by crossing out a rule and solving the easier problem exactly. If one estimate is never below another, you no longer need the other one, and if they take turns, take the bigger number. What is expensive to calculate can be calculated beforehand and looked up. And whether it was worth it is shown by the effective branching factor, measured on tasks that are not too easy.</p>
{recap([
    '8 puzzle: h1 = misplaced tiles, h2 = Manhattan distance. The textbook start has h1 = 8, h2 = 18 and needs 26 moves.',
    'A <b>relaxed problem</b> removes rules. Its exact cost is an admissible and consistent heuristic (h1, h2, straight line distance).',
    '<b>Dominance</b>: if h2 ≥ h1 and both are admissible, A* with h2 expands no more nodes. The max of admissible heuristics is admissible.',
    '<b>Effective branching factor</b> b* solves N + 1 = 1 + b* + ... + (b*)<sup>d</sup>. At d = 20 we measured 1.63 for BFS, 1.45 for h1 and 1.29 for h2.',
    '<b>Pattern databases</b> store exact costs of sub problems. Disjoint ones can be added.'],
    'chapter 3.3 keeps A* optimal while cutting its memory, with IDA*, RBFS and SMA*.')}
<p>Something for today: think of a way that you often have to go, with changes and waiting. Write down three rules that make it slow, for example &ldquo;the bus only comes every twenty minutes&rdquo;. Cross out one of them and work out how long it would take then. That is a lower limit that you can swear to.</p>
{nbcard('heuristic-design', 'Compute misplaced tiles and Manhattan distance, measure the effective branching factor, and write both functions yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'h1 for the 8 puzzle counts', ['Moves made', 'Misplaced tiles', 'Total Manhattan distance', 'Blank moves'], 1,
       'Misplaced.', 'The number of tiles not in their goal square.')
K.quiz('e', 'For the textbook start 7 2 4 5 0 6 8 3 1, h2 is', ['8', '18', '26', '22'], 1,
       'Add the distances.', '3 + 1 + 2 + 2 + 2 + 3 + 3 + 2 = 18.')
K.quiz('e', 'Straight line distance on Romania comes from which relaxation?', ['Roads are one way', 'You may fly straight to the goal', 'Cities are merged', 'Costs are zero'], 1,
       'Ignore the roads.', 'Flying straight is never longer than driving.')
K.quiz('e', 'A heuristic with b* close to 1 is', ['Very good', 'Very bad', 'Inadmissible', 'Inconsistent'], 0,
       'Like a straight line.', 'b* = 1 means the search walks straight down to the goal.')
K.quiz('m', 'h2 dominates h1 means', ['h2 ≤ h1 everywhere', 'h2 ≥ h1 everywhere and both are admissible', 'h2 is faster to compute', 'h2 is inconsistent'], 1,
       'Bigger but still optimistic.', 'Then A* with h2 expands no more nodes than with h1.')
K.quiz('m', 'Why is the cost of an optimal relaxed solution admissible?', ['It is always 0', 'Every real solution is also a relaxed solution', 'It is random', 'It is computed by A*'], 1,
       'Fewer rules.', 'So the best relaxed solution is at most as costly as the best real one.')
K.quiz('m', 'Which combination of admissible h1, h2 is guaranteed admissible?', ['h1 + h2', 'max(h1, h2)', '2 × h1', 'h1 × h2'], 1,
       'The larger, not the sum.', 'max(h1, h2) ≤ h* because each is ≤ h*.')
K.quiz('m', 'Removing only "B is blank" from the 8 puzzle rule gives', ['h1', 'h2', 'Gaschnig', 'h = 0'], 1,
       'Tiles move to neighbours freely.', 'Each tile then needs exactly its Manhattan distance.')
K.quiz('h', 'When can two pattern database values be added and stay admissible?', ['Always', 'When the patterns use disjoint tiles and each counts only its own tiles\' moves', 'Never', 'Only for the 15 puzzle'], 1,
       'No double counting.', 'Then every real move is counted in at most one table.')
K.quiz('h', 'A learned heuristic from regression is usually', ['Admissible', 'Not guaranteed admissible', 'Always consistent', 'Equal to h*'], 1,
       'A fit can overestimate.', 'It may overestimate, so A* loses its optimality guarantee.')
K.quiz('x', 'In the style of a Stanford CS221 exam: h1 and h2 are admissible. Is h = (h1 + h2) ⁄ 2 admissible?', ['Yes, always', 'No, never', 'Only if h1 = h2', 'Only if consistent'], 0,
       'Average of two lower bounds.', 'If both are ≤ h*, so is their average. It is dominated by max(h1, h2).')
K.quiz('x', 'In the style of a CMU 15-381 exam: is the number of tiles out of their goal ROW plus the number out of their goal COLUMN admissible for the 8 puzzle?', ['Yes', 'No', 'Only for even states', 'Only if the blank is in place'], 0,
       'Each tile out of its row needs a vertical move.', 'A tile out of its row needs at least one up or down move and out of its column at least one sideways move. It is a relaxed bound, at most h2.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'h1 for the state 1 2 0 3 4 5 6 7 8 with goal 0 1 2 3 4 5 6 7 8.', '2', 'Compare each tile.',
       ['Square 0 holds 1 (goal 0, so tile 1 is out). Square 1 holds 2 (out).', 'Squares 3 to 8 match.', eq('h1 = 2')], check=2)
K.calc('e', 'h2 for the same state 1 2 0 3 4 5 6 7 8.', '2', 'Tile 1 is 1 column from home, tile 2 is 1 column from home.',
       ['Tile 1 at square 0, goal square 1: distance 1.', 'Tile 2 at square 1, goal square 2: distance 1.', eq('h2 = 2')], check=2)
K.calc('e', 'Size of a pattern database for 4 tiles plus the blank on 9 squares: 9 × 8 × 7 × 6 × 5.', '15120', 'Multiply.',
       ['9 × 8 = 72, × 7 = 504.', '504 × 6 = 3,024.', eq('3,024 × 5 = 15,120')], check=15120)
K.calc('m', 'Effective branching factor when N = 6 at depth d = 2. Solve 7 = 1 + b + b².', '2', 'b² + b − 6 = 0.',
       ['(b + 3)(b − 2) = 0.', 'b must be positive.', eq('b* = 2')], check=2)
K.calc('m', 'Effective branching factor for N = 52 at d = 5 (2 decimals).', '1.92', 'Bisection.',
       ['b = 1.9 gives 51.2, too low.', 'b = 1.92 gives 53.4, close to 53.', eq('b* ≈ 1.92')], check=1.92, tol=0.01)
K.calc('m', 'From our table at d = 20: how many times fewer nodes does A*(h2) generate than A*(h1)? 5,508 against 725, one decimal.', '7.6', 'Divide.',
       ['5,508 ⁄ 725.', '= 7.597.', eq('≈ 7.6')], check=5508 / 725, tol=0.05)
K.calc('m', 'Manhattan distance of a tile at square 8 (bottom right) whose goal is square 0 (top left).', '4', '2 rows and 2 columns.',
       ['Row 2 to row 0: 2.', 'Column 2 to column 0: 2.', eq('4')], check=4)
K.calc('h', 'b* = 1.29 at d = 20. Estimate (1.29)²⁰, the size of the last level, to the nearest whole number.', '163', 'Use powers.',
       ['1.29² = 1.664. 1.29⁴ = 2.769. 1.29⁵ = 3.572.', '1.29¹⁰ = 3.572² = 12.76.', eq('1.29²⁰ = 12.76² ≈ 163')], check=1.29 ** 20, tol=1)
K.calc('h', 'Start state 7 2 4 5 0 6 8 3 1: what is h2 − h1?', '10', '18 − 8.',
       ['h1 = 8.', 'h2 = 18.', eq('10')], check=10)
K.calc('x', 'In the style of an Oxford exam: the 15 puzzle has 16! ⁄ 2 reachable states. How many is that, in billions to 1 decimal?', '10461.4', '16! = 20,922,789,888,000.',
       ['16! = 20,922,789,888,000.', 'Half: 10,461,394,944,000.', eq('≈ 10,461.4 billion (about 10¹³)')], check=10461394944000 / 1e9, tol=0.1)

# ---------------------------------------------------------------- assignments
K.assign('h12', 'e', 'Misplaced tiles and Manhattan distance',
         '<p>Write <code>heuristics(state, goal)</code> for the 8 puzzle. Both are lists of 9 numbers (0 is the blank). Return [h1, h2]: misplaced tiles and Manhattan distance. Never count the blank.</p>',
         '''
def heuristics(state, goal):
    # your code here
    pass
''', [("heuristics([7, 2, 4, 5, 0, 6, 8, 3, 1], [0, 1, 2, 3, 4, 5, 6, 7, 8])", [8, 18]),
      ("heuristics([1, 0, 2, 3, 4, 5, 6, 7, 8], [0, 1, 2, 3, 4, 5, 6, 7, 8])", [1, 1]),
      ("heuristics([1, 2, 3, 4, 5, 6, 7, 8, 0], [1, 2, 3, 4, 5, 6, 7, 8, 0])", [0, 0])],
         '''
def heuristics(state, goal):
    h1 = 0
    h2 = 0
    for i in range(9):
        tile = state[i]
        if tile != 0:
            j = goal.index(tile)
            if i != j:
                h1 = h1 + 1
            h2 = h2 + abs(i // 3 - j // 3) + abs(i % 3 - j % 3)
    return [h1, h2]
''', 'Square i is at row i // 3 and column i % 3.', '<p>The first test is the textbook start: 8 and 18.</p>')
K.assign('ebf', 'm', 'Effective branching factor',
         '<p>Write <code>effective_b(N, d)</code> that returns b* rounded to 2 decimals, where 1 + b* + ... + (b*)<sup>d</sup> = N + 1. Use bisection between 1 and N + 1.</p>',
         '''
def effective_b(N, d):
    # your code here
    pass
''', [("effective_b(6, 2)", 2.0), ("effective_b(52, 5)", 1.92), ("effective_b(14, 3)", 2.0), ("effective_b(57, 12)", 1.23)],
         '''
def effective_b(N, d):
    low = 1.0
    high = N + 1.0
    for step in range(60):
        mid = (low + high) / 2
        total = 0
        for i in range(d + 1):
            total = total + mid ** i
        if total < N + 1:
            low = mid
        else:
            high = mid
    return round((low + high) / 2, 2)
''', 'The left side grows with b. If it is too small, move the low end up, else move the high end down.', '<p>57 nodes at depth 12 gives b* ≈ 1.23, the value of A*(h2) in our table.</p>')

K.must('8 puzzle heuristics', 'h1 misplaced tiles, h2 Manhattan distance. Textbook start: h1 = 8, h2 = 18, true cost 26.')
K.must('Relaxed problem', 'Remove rules. The exact relaxed cost is admissible and consistent.')
K.must('Dominance', 'h2 ≥ h1 and both admissible: A* with h2 expands no more nodes.')
K.must('Combining', 'max of admissible heuristics is admissible and dominates each one.')
K.must('Effective branching factor', 'N + 1 = 1 + b* + ... + (b*)<sup>d</sup>. Close to 1 is good.')
K.must('Pattern database', 'Exact costs of a sub problem, looked up during search. Disjoint PDBs can be added.')

T = K.topic(
    slug='heuristic-design', topic='heuristic-design', step=(3, 'Informed search', 'cai-informed', 'Search with a hint of where the goal is: greedy best first, A*, heuristic design, memory bounded and AND OR search.', 'College'),
    title='Designing and comparing heuristics', short='Heuristic design', badge='3.2', minutes=45,
    lead='Where good heuristics come from, how to tell which of two heuristics is better, and how to measure one. The 8 puzzle, relaxed problems, dominance, pattern databases and the effective branching factor.',
    desc='Misplaced tiles and Manhattan distance, relaxed problems, Gaschnig, dominance and its proof, the max of heuristics, pattern databases, learned heuristics, the effective branching factor and our own measured table.',
    summary='8 puzzle heuristics, relaxed problems, dominance, max, pattern databases and the effective branching factor.',
    keywords=['heuristic design', '8 puzzle', 'Manhattan distance', 'relaxed problem', 'dominance', 'pattern database', 'effective branching factor'],
    recap='<p>Relax the rules to get admissible heuristics, prefer the dominant one, and measure with b*.</p>',
    nb={'h12': 'Misplaced tiles and Manhattan distance on the 8 puzzle', 'bstar': 'Finding the effective branching factor'})
