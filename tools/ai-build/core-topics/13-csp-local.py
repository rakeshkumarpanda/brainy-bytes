# Chapter 5.3: local search for CSPs and the structure of problems. Source: the syllabus item "local search for CSPs"
# with slide Set 2, slides 78 and 79 (local search philosophy) and slide Set 4 (CSP formulation), and the class of
# 8 February 2026. Min-conflicts, its results on the million queens problem and the Hubble telescope, tree
# structured CSPs, cutset conditioning and tree decomposition follow Russell and Norvig, AIMA 4th ed., sections 6.4
# and 6.5. The min-conflicts run below is our own, with a fixed random seed.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('minconf', r'''
# Min-conflicts for 4 queens. board[c] is the row of the queen in column c.
import random
random.seed(2)
n = 4
board = [random.randrange(n) for c in range(n)]   # a random complete assignment

def conflicts(col, row):
    count = 0
    for c in range(n):
        if c != col and (board[c] == row or abs(board[c] - row) == abs(c - col)):
            count = count + 1
    return count

print("start:", board)
for step in range(10):
    attacked = [c for c in range(n) if conflicts(c, board[c]) > 0]
    if len(attacked) == 0:
        print("solved:", board)
        break
    col = random.choice(attacked)                 # a variable in conflict, picked at random
    counts = [conflicts(col, r) for r in range(n)]
    best = min(counts)
    board[col] = random.choice([r for r in range(n) if counts[r] == best])
    print("column", col, "attacks per row", counts, "-> move to row", board[col])
''')

K.code('tree', r'''
# Solving a tree shaped CSP with one pass backward and one pass forward.
# The tree: A is the root, B and C are children of A, D is a child of B. Every edge says "different colours".
order = ["A", "B", "C", "D"]                       # parents always come before children
parent = {"B": "A", "C": "A", "D": "B"}
domains = {"A": ["red", "green"], "B": ["red"], "C": ["red", "green"], "D": ["green", "red"]}

# backward pass: make each arc (parent, child) consistent, from the last child to the first
for child in reversed(order[1:]):
    p = parent[child]
    for v in domains[p][:]:
        partner = False
        for w in domains[child]:
            if w != v:
                partner = True
        if not partner:
            domains[p].remove(v)
            print("remove", v, "from", p, "because", child, "would have no colour left")
print("after the backward pass:", domains)

# forward pass: give each variable any value that fits its parent. No backtracking is ever needed.
value = {}
for x in order:
    for v in domains[x]:
        if x not in parent or v != value[parent[x]]:
            value[x] = v
            break
print("solution:", value)
''')

K.lesson('idea', 'Local search for CSPs: min-conflicts', f'''
<h3>The broken timetable</h3>
<p>It is half past six in the morning, and the bus company has a timetable for today. Every driver, every bus, every route is on it. Then two drivers ring up, both with a fever. Nobody at the company would throw away the plan and start again with an empty sheet. The plan is nearly right. There are two holes in it. One takes a driver who has a break at this time, and pushes him into the first hole. That makes a smaller hole somewhere else, which one fills too. After ten minutes the plan is right again, and 58 of 60 drivers have not noticed anything.</p>
<p>The last chapter built plans from nothing, piece by piece. This one starts with a complete plan that breaks a few rules, and repairs it.</p>
{src('slide Set 2, slides 78 and 79, and slide Set 4.')}
{wwh('Min-conflicts starts with a complete assignment, maybe breaking many constraints, and repeatedly picks a variable that is in conflict and gives it the value that breaks the fewest constraints.',
     'Backtracking builds a solution one variable at a time and can get lost deep in a huge tree. For many large CSPs, solutions are spread densely all over the space, so starting from a full guess and repairing it is much faster.',
     'Assign every variable at random. Loop: if no constraint is broken, stop. Otherwise choose a conflicted variable at random, count the conflicts for each of its values, and move it to a value with the fewest conflicts (ties at random).')}
<p>The method is called min-conflicts, and its name says everything: always do what leaves the fewest conflicts. One chooses somebody who is in trouble at the moment, and moves them to where they cause the least trouble. Not where there is none at all, for often there is no such place. Where there is the least.</p>
{algo('MIN-CONFLICTS (AIMA figure 6.8)', [
    'function MIN-CONFLICTS(csp, max_steps):',
    '    current = a complete assignment (random, or greedy)',
    '    for i = 1 to max_steps:',
    '        if current is a solution: return current',
    '        var = a randomly chosen conflicted variable',
    '        value = the value v of var that minimises CONFLICTS(var, v, current)',
    '        set var = value in current',
    '    return failure'])}
<p>Two words in these lines are important. &ldquo;Randomly chosen&rdquo; means: not always the first one in the list. Otherwise one quickly goes round in a circle, driver A for driver B and then the other way round. And &ldquo;conflicted&rdquo; means: nobody who is satisfied is touched.</p>
{viz('minconflicts', n=6, seed=48)}
<p>In the animation there is a queen in every column from the start, even if they attack each other. In each step one of those under attack is chosen. In her column you see the numbers: this is how many would attack her in each row. She goes to the smallest one. With six queens a handful of moves is enough. Set it to ten and watch how little changes in the number of moves.</p>
{code('minconf')}
<p>The program does it with four. The start is [0, 0, 0, 2]: three queens in the same row, a small disaster. Column 1 counts: in row 0 she would be attacked by three, in row 1 by two, in row 2 by one, in row 3 by nobody. So row 3. Then column 2, then column 0, and after three moves the board is right: [1, 3, 0, 2].</p>
<p>It is worth pausing over how surprising that is. With a million queens it takes about 50 moves after a good start, not a million. The reason is that there are very many solutions for the big board. Wherever one is standing, there is one nearby. That is not so with every task. A sudoku has exactly one solution, and there the method often runs about lost, because being nearly right does not tell it where the one right one is.</p>
''', kw=['min-conflicts', 'local search for CSP', 'complete assignment', 'repair', 'million queens', 'Hubble'])

K.lesson('landscape', 'Plateaux, tabu search and constraint weighting', f'''
<h3>The two people in the corridor</h3>
<p>You meet somebody in a narrow corridor. You step to the left, and so does the other person. Both of you laugh, both step to the right. And again. Each of you is doing the sensible thing, namely going where there is room. And that is precisely why neither gets past.</p>
<p>Min-conflicts gets into this situation too. It is the climber from chapter 4.1, only that here it is the number of broken rules that is to go down. So it also has his weaknesses: places where every move makes it worse, and wide plains where every move changes nothing.</p>
{viz('minconflicts', n=6, seed=9, max=40)}
<p>Take the tip with seed 9 in the animation. There one pair of queens is left, and for a while each move only swaps this pair for another. Nothing goes wrong, but nothing moves forward either, until at some point it happens to work out.</p>
{table(['Fix', 'Idea'], [
    ['Sideways moves', 'Allow moves to a value with the same number of conflicts, so the search can cross a plateau'],
    ['Tabu search', 'Keep a short list of recently visited states (or recently changed variables) and do not go back to them, so the search does not bounce between the same few states'],
    ['Constraint weighting', 'Give every constraint a weight, starting at 1. After each step, add 1 to the weight of every broken constraint. Minimise the total weight. Hard constraints that keep breaking become expensive, which changes the landscape and pushes the search out of local minima'],
    ['Random restarts and random walk', 'Start again, or sometimes make a random move instead of the best one'],
    ['Online repair', 'When the problem changes (a flight is cancelled), start min-conflicts from the old solution: only a few variables need to change']])}
<p>These are three ways of getting past each other in the corridor. Sideways moves: do something, even if it does not make things better right away. Tabu search: remember what you have just tried and do not do that again for a while. That is the person who says &ldquo;you go left, I&rsquo;ll stay where I am&rdquo;. The list is short, perhaps the last ten moves. It does not have to be complete, it only has to break the dance.</p>
<p>Constraint weighting is the cleverest. With each step all the rules that are still broken get a point added. A rule that has been broken for a long time gets heavier and heavier, until it is worth breaking three light ones for it. You know this from families. Somebody has been saying for weeks that the tap is dripping. At some point it is the most important thing in the world, and the shopping has to wait.</p>
<p>The nice thing about it is that the hill gets higher from underneath. One does not have to jump off it. The ground rises until it is no longer a valley.</p>
{note('Local search cannot prove that a CSP has no solution. It just fails to find one. Backtracking with propagation can prove it, for example that 2 colours are not enough for Australia.', 'warn')}
<p>Take the warning seriously. If this method has not found anything after an hour, that can mean two things: there is no solution, or it has had bad luck. It cannot tell the difference. If somebody wants to know from you whether it is possible, use backtracking.</p>
''', kw=['plateau', 'tabu search', 'constraint weighting', 'random walk', 'online repair'])

K.lesson('structure', 'Using the shape of the problem: independent parts and trees', f'''
<h3>Two halls that do not know each other</h3>
<p>A choir festival takes place in two villages. In the one there are 20 choirs, in the other as well. If one planned it all together, one would have 40 choirs to think about. But no choir from the one village has anything to do with one from the other. So one plans twice, 20 each time.</p>
<p>That sounds like half the work. It is unbelievably much less than half.</p>
{fxs(
    fx('Independent sub problems', 'connected components solved separately: O(d<sup>c</sup> · n ⁄ c) instead of O(d<sup>n</sup>)', 'Tasmania is not connected to the mainland, so colour it on its own. If n = 80 splits into 4 parts of 20 with d = 2: 4 × 2²⁰ ≈ 4 million against 2⁸⁰ ≈ 10²⁴.', key=True),
    fx('Tree structured CSP', 'solvable in O(n d²)', 'If the constraint graph is a tree (no loops), there is no need to backtrack at all.', key=True))}
<p>Take the numbers in the first box. 80 yes or no questions, all together: 2 to the power of 80, a number with 25 digits. No computer in the world gets through that. If the 80 fall into four groups of 20 that have nothing to do with one another, it is four times about a million. That takes a blink of an eye. So before you do anything else, look at whether your problem falls apart. It costs a minute.</p>
<h3>The family tree</h3>
<p>The second good shape is a tree. Imagine a family in which everybody only has something to discuss with their own mother and their own children. Nobody else. So there are no circles: Anna with Berta, Berta with Clara, but Clara not with Anna again.</p>
{steps('The tree algorithm', [
    'Pick any variable as the root and list the variables so that each parent comes before its children (a topological order).',
    'Backward pass: for j from n down to 2, make the arc (parent of X<sub>j</sub>, X<sub>j</sub>) arc consistent. This is called directional arc consistency.',
    'Forward pass: for j from 1 to n, give X<sub>j</sub> any value consistent with its parent\'s value.',
    eq('each arc is revised once at cost d², so the total is O(n d²), and the forward pass never gets stuck')])}
<p>This works as in a well-run company. First from the bottom to the top: each one tells the person above them what is impossible for them. &ldquo;If you take Friday, I have nothing left.&rdquo; The boss crosses out Friday. When the news has arrived at the very top, everybody has only things left that work for all those below them. Then from the top to the bottom: the boss chooses, tells the next ones, they choose, and so on. Nobody ever has to take anything back.</p>
{code('tree')}
<p>The output shows it on a small tree. B can only have red. So red has to go for A, otherwise nothing would be left for B. That is the only thing that is crossed out. Then it goes downwards: A green, B red, C red, D green. The last line of the first loop is the news on its way up, the second loop is the news on its way down.</p>
<p>Why does it not work with a circle? Because then the news comes back to somebody who has already decided. &ldquo;If you take Friday, then she takes Saturday, and then he takes Friday, and then you can&rsquo;t.&rdquo; With a tree nobody hears an echo of themselves.</p>
{viz('ac3', pre='custom', dom='A: 1 2 3 4\nB: 1 2 3 4\nC: 1 2 3 4\nD: 1 2 3 4', cons='A < B\nB < C\nC < D')}
<p>Here you see the animation from the chapter before last again. Choose &ldquo;My own problem&rdquo;, with A < B, B < C, C < D and the numbers 1 to 5. That is a chain, and a chain is a tree without branches. After the crossing out there are two values left for each, and from left to right one can simply take the smallest that fits.</p>
''', kw=['tree structured CSP', 'topological order', 'directional arc consistency', 'independent sub problems', 'O(n d squared)'])

K.lesson('cutset', 'Cutset conditioning and tree decomposition', f'''
<h3>If only it were not for Uncle Karl</h3>
<p>You are planning a family party. Nearly everything would be simple. The cousins get along, the neighbours too. But Uncle Karl knows everybody, has an opinion about everybody and has to be asked about everything. As soon as Uncle Karl&rsquo;s place has been decided, the rest falls into place by itself.</p>
<p>So begin with him. Put him in the first place and arrange the rest. If that does not work, put him in the second place and arrange the rest again. You do more work than with a tree, namely once for each of his possibilities. But you do far less than without this idea.</p>
{wwh('Cutset conditioning turns a graph with loops into a tree by assigning a few variables first. Tree decomposition groups variables into overlapping clusters that form a tree.',
     'Most real constraint graphs are not trees, but many are close to trees. Both methods use that closeness to get far below d<sup>n</sup>.',
     '<b>Cutset</b>: choose a set S of variables whose removal leaves a tree (a cycle cutset). For every consistent assignment of S, remove the values in the rest that clash with it, and solve the remaining tree in O((n − c) d²). <b>Tree decomposition</b>: solve each cluster as a mega variable whose values are the cluster\'s solutions, and join the clusters with the tree algorithm.')}
<p>Uncle Karl is called a cutset: a few variables which, if one takes them out, leave a tree behind. In Australia this is South Australia. It touches five regions. If it is gone, a chain is left along the coast.</p>
{steps('Worked example: Australia with the cutset {SA}', [
    'Assign SA one of 3 colours.',
    'Remove that colour from WA, NT, Q, NSW and V. They now form the chain WA, NT, Q, NSW, V, plus T on its own.',
    'Solve that tree in O((n − 1) d²) = 6 × 9 = 54 checks at most.',
    eq('total work at most 3 × 54 = 162 checks, against 3⁷ = 2,187 assignments')])}
<p>Three colours for South Australia, and for each of them a small tree with at most 54 checks. At most 162 altogether, instead of 2,187 possibilities. And it is guaranteed, not just a matter of luck.</p>
{fxs(
    fx('Cutset conditioning', 'O(d<sup>c</sup> · (n − c) d²)', 'c is the size of the cutset. Australia: removing SA leaves a tree (a chain plus T), so c = 1.', key=True),
    fx('Tree decomposition', 'O(n d<sup>w+1</sup>)', 'w is the tree width: the size of the largest cluster minus 1. CSPs with small tree width are easy.'))}
<p>Look at where the exponent is. In the first formula there is a c up there, no longer an n. So the effort does not explode with the number of guests but with the number of Uncle Karls. A party with a hundred guests and two Uncle Karls is easier than one with twelve where everybody has something against everybody.</p>
<p>The second method, tree decomposition, is for the case where there is not one such person but small groups. Then one treats each group as one person and builds the tree out of the groups. Neighbouring groups share a few members, and these have to give the same answer in both.</p>
''', kw=['cutset conditioning', 'cycle cutset', 'tree decomposition', 'tree width'])

K.lesson('maths', 'The maths of problem structure', f'''
<h3>Four prices for the same thing</h3>
{fxs(
    fx('Backtracking worst case', 'O(d<sup>n</sup>)', 'For any CSP.'),
    fx('Tree CSP', 'O(n d²)', 'Linear in n.'),
    fx('Cutset', 'O(d<sup>c</sup> (n − c) d²)', 'Exponential only in the cutset size c.'),
    fx('Tree decomposition', 'O(n d<sup>w+1</sup>)', 'Exponential only in the tree width w.'))}
<p>Read the four lines one under another, and only look at what is written at the top right. n, nothing, c, w. That is the whole message. Exponential is bad only if the number that is up there is large. One cannot get rid of it completely. But one can see to it that it is a small one.</p>
{steps('Worked example: how much a tree saves', [
    'n = 20 variables, d = 3 values, the graph is a tree.',
    'Backtracking worst case: 3²⁰ ≈ 3.5 × 10⁹.',
    'Tree algorithm: 20 × 3² = 180 checks.',
    eq('about 19 million times less work')])}
<p>20 variables, 3 values, a tree. 180 checks instead of three and a half thousand million. With 21 variables it is 189 instead of ten thousand million. One of them has become a little bigger, the other three times as big.</p>
{steps('Worked example: a cutset', [
    'A graph of n = 30 variables with d = 2 becomes a tree after removing c = 3 variables.',
    'd<sup>c</sup> = 2³ = 8 assignments of the cutset.',
    'Each leaves a tree of 27 variables: 27 × 2² = 108 checks.',
    eq('8 × 108 = 864 checks, against 2³⁰ ≈ 1.07 × 10⁹')])}
<p>And here with a cutset of three. Two values each, that is 8 ways of placing the three difficult ones. For each of them a tree with 27 variables. 864 instead of a thousand million.</p>
<p>It follows from this that it is worth taking a careful look at a problem before one begins to calculate. Draw it: a dot for each variable, a line for each rule between two. Are there pieces without a connection? Is there one dot with an especially large number of lines? What is left if you hold your thumb over it? This drawing is often more valuable than a week of programming.</p>
''', kw=['complexity of CSP methods', 'cutset example', 'tree example'])

K.lesson('compare', 'Backtracking against min-conflicts against structure', f'''
<h3>Building, repairing, looking first</h3>
<p>Three people get the same job: fix a garden fence. The first pulls everything down and builds a new one, board by board, until it is right. The second goes along it, looks where it wobbles, and hammers there. The third first stands in front of it for five minutes, notices that the fence hangs on three posts, and only looks after these.</p>
{versus('Three ways to solve a CSP', ['', 'Backtracking with propagation', 'Min-conflicts (local search)', 'Structure based (tree, cutset)'], [
    ['Starts from', 'An empty assignment', 'A complete random assignment', 'The shape of the constraint graph'],
    ['Complete (finds a solution if one exists)', 'Yes', 'No', 'Yes'],
    ['Can prove no solution', 'Yes', 'No', 'Yes'],
    ['Memory', 'O(n) for the path', 'O(n), one assignment', 'O(n d) for the domains'],
    ['Best on', 'Tight problems with few solutions', 'Large problems with many solutions spread out (N queens, scheduling)', 'Graphs that are trees or nearly trees'],
    ['N queens with a million queens', 'Very slow', 'About 50 steps (AIMA)', 'Not a tree']],
    'use min-conflicts when solutions are plentiful and the problem is big or keeps changing. Use backtracking with MRV and MAC when solutions are rare or you need a proof. Check the graph shape first: a tree is solved in linear time.')}
<p>The most important row is the one with the proof. Two of the three can say with certainty &ldquo;it does not work&rdquo;. The one with the hammer cannot. In return he is unbeatable when a fence is already standing.</p>
{scene('airline crew rescheduling', '<p>When a storm cancels flights, an airline must reassign crews quickly. Starting from scratch would move almost everyone. Min-conflicts style repair starts from yesterday\'s schedule, which is almost right, and changes only the crews involved in broken constraints. The new schedule is close to the old one, which crews and passengers prefer.</p>')}
<p>In the scene with the airline there is one more argument that one does not see in any formula. People have got used to the old plan. They have promised their children they will be home on Thursday. A new plan that is a little better but turns everything upside down is worse. Repairing changes little, and in real life that is a value of its own.</p>
''', kw=['comparison', 'crew rescheduling', 'complete', 'local search'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the corridor to the research</h3>
{ladder(
    '<p>Min-conflicts is fixing a messy seating plan: put everyone somewhere, then keep moving one unhappy person to the seat where the fewest neighbours bother them, until everyone is happy.</p>',
    '<p>Min-conflicts: random full assignment, then move a conflicted variable to its least conflicting value. Very fast on N queens, but incomplete. Tree CSPs: O(n d²) with a backward arc consistency pass and a forward assignment pass. Cutset conditioning: O(d<sup>c</sup>(n − c)d²). Tree decomposition: O(n d<sup>w+1</sup>).</p>',
    '<p>Min-conflicts works well when the ratio of constraints to variables is low, because solutions are dense. Near the phase transition, where random problems switch from mostly solvable to mostly unsolvable, all methods slow down. Finding a minimum cycle cutset or an optimal tree decomposition is itself NP hard, so heuristics are used.</p>',
    '<p>Modern local search solvers for SAT and CSP (WalkSAT, constraint weighting methods such as breakout) are competitive on random instances, and hybrid solvers run local search and systematic search together, sharing learned clauses. Tree width also explains why Bayesian network inference (chapter 9.3) is easy on some graphs and hard on others.</p>')}
<h3>A second example: the village fair in Colmar&rsquo;s hinterland</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every year a village not far from Colmar has a fair, and Mathilde assigns the helpers. Thirty people, thirty jobs, from chopping onions to directing the car park. On Friday evening the plan is hanging in the hall. It took her three evenings.</p>
<p>On Saturday at eight four messages come in one after the other. Two are ill, one has to go to a christening after all, and old Émile says he can no longer stand for more than an hour. Mathilde takes a deep breath and reaches for a new sheet of paper. Her daughter Lucie puts her hand on it. &ldquo;No. If you make a new one, thirty people will have to read it. Let&rsquo;s look at where it hurts.&rdquo;</p>
<p>They put a red dot on every job that nobody is doing, or where somebody has two at the same time. There are five dots. Lucie closes her eyes and puts her finger on one: the crêpe stall at three o&rsquo;clock. &ldquo;Who could do that so that it hurts the least?&rdquo; They go through the names. If it is Paul, there is one dot, because he is at the bar at this time. If it is Sophie, there are two. If it is René, none, he only starts at five. René. Four dots.</p>
<p>It goes on like that. After six moves one dot is left, and it will not go away. If they put Anne at the bar, nobody is at the raffle. If they put her at the raffle, nobody is at the bar. They have already swapped this three times. &ldquo;It&rsquo;s going round in a circle,&rdquo; says Lucie. &ldquo;From now on Anne isn&rsquo;t moved any more, for five moves.&rdquo; So they have to move somebody else, and this makes it worse for a moment, two dots. But from there it is only one step to none.</p>
<p>While she is copying it out, Mathilde notices something else. Of the thirty people only seven have a different job from yesterday. &ldquo;And I&rsquo;d have started all over again,&rdquo; she says.</p>
<p>In the evening, over the last glass, Lucie draws lines on a beer mat: who is dependent on whom. The car park is not dependent on anybody. The children&rsquo;s corner isn&rsquo;t either. And all the other lines go through one single point, the kitchen. &ldquo;Next year,&rdquo; she says, &ldquo;decide who&rsquo;s in the kitchen first. For each possibility, the rest is easy.&rdquo; Mathilde looks at the beer mat for a while. Then she puts it in her purse.</p>
<p>In the following year she really does take it out again. She writes down two names for the kitchen, and for each of them she makes a plan. The first comes to nothing after twenty minutes. The second is finished by dinner, on the very first evening, and when three people ring up on Saturday, she already has the red pencil in her hand.</p>
<h3>A wrong belief: whoever has not found a solution has shown that there is none</h3>
<p>After a hundred moves with the hammer the fence still wobbles, and one says: &ldquo;It can&rsquo;t be done.&rdquo; But a repairer only ever sees the place where he is standing. He has no list of what he has tried out. Perhaps the solution was one move away twice, and the dice did not want it. If it matters whether something is impossible, for example because a contract depends on it, take a method that goes through everything systematically. It is slower. But its &ldquo;no&rdquo; is worth something.</p>
''', kw=['phase transition', 'WalkSAT', 'breakout', 'tree width', 'hybrid solvers'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>If a plan is nearly right, repair it: pick somebody at random who is in trouble, and move them to where they cause the least. Against going round in circles a short list of forbidden moves helps, or weights that grow. If the task falls apart into independent pieces, solve them one by one. If it is a tree, send the news up once and down once. If it is nearly a tree, begin with the few who spoil it. And only a systematic search can say that something does not work.</p>
{recap([
    '<b>Min-conflicts</b>: start from a complete assignment, pick a conflicted variable at random, move it to the value with the fewest conflicts. AIMA reports about 50 steps for a million queens.',
    'It is hill climbing on the number of broken constraints: helped by sideways moves, tabu lists, constraint weighting and restarts. It cannot prove that no solution exists.',
    '<b>Independent sub problems</b> are solved separately. <b>Tree structured</b> CSPs take O(n d²): directional arc consistency backward, then assign forward with no backtracking.',
    '<b>Cutset conditioning</b>: assign a cycle cutset of size c, then solve the tree, O(d<sup>c</sup>(n − c)d²). Australia has the cutset {SA}.',
    '<b>Tree decomposition</b>: O(n d<sup>w+1</sup>) for tree width w.'],
    'chapter 6.1 moves to games, where an opponent works against you: minimax.')}
<p>Something for today: draw a dot for each person in your family or team and a line between two who have to come to an agreement with each other. Look for the dot which, if you cover it with your thumb, leaves no more circles. Next time ask this person first.</p>
{nbcard('csp-local', 'Run min-conflicts on 4 queens and the tree algorithm on a small map, then write min-conflicts for N queens and the tree solver yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Min-conflicts starts from', ['An empty assignment', 'A complete assignment', 'The goal', 'A single variable'], 1,
       'Repair, not build.', 'It assigns everything first, then repairs it.')
K.quiz('e', 'Which variable does min-conflicts change?', ['The first one', 'A randomly chosen variable that is in conflict', 'The one with the most values', 'All of them'], 1,
       'Only troubled ones.', 'A conflicted variable is chosen at random.')
K.quiz('e', 'A tree structured CSP can be solved in', ['O(d<sup>n</sup>)', 'O(n d²)', 'O(n!)', 'O(2<sup>n</sup>)'], 1,
       'Linear in n.', 'One arc consistency pass and one forward pass.')
K.quiz('e', 'Why can Tasmania be coloured on its own?', ['It is small', 'It shares no constraints with the mainland', 'It is red', 'It has degree 5'], 1,
       'Independent sub problem.', 'It is a separate connected component of the constraint graph.')
K.quiz('m', 'Min-conflicts is a form of', ['Breadth first search', 'Hill climbing on the number of broken constraints', 'A*', 'Minimax'], 1,
       'Local search.', 'It moves to a neighbour with the fewest conflicts.')
K.quiz('m', 'Which can min-conflicts NOT do?', ['Solve big N queens', 'Repair a schedule', 'Prove that no solution exists', 'Use random restarts'], 2,
       'Incomplete.', 'Failing to find a solution is not a proof that none exists.')
K.quiz('m', 'Removing which region turns the Australia graph into a tree?', ['WA', 'T', 'SA', 'V'], 2,
       'The hub.', 'SA touches all the other mainland regions. Without it they form a chain.')
K.quiz('m', 'Constraint weighting', ['Ignores hard constraints', 'Raises the weight of constraints that stay broken, changing the landscape', 'Removes constraints', 'Sorts variables'], 1,
       'Learning where it hurts.', 'Repeatedly broken constraints become expensive, which pushes the search out of local minima.')
K.quiz('h', 'The cost of cutset conditioning with a cutset of size c is', ['O(d<sup>n</sup>)', 'O(d<sup>c</sup> (n − c) d²)', 'O(c d)', 'O(n d<sup>c</sup>)'], 1,
       'Try every cutset assignment, then solve a tree.', 'd<sup>c</sup> assignments times a tree solve.')
K.quiz('h', 'In the tree algorithm, why is no backtracking needed in the forward pass?', ['Luck', 'The backward pass left only parent values that have a partner in every child', 'Domains are size 1', 'Trees have no constraints'], 1,
       'Directional arc consistency.', 'Every remaining value of a parent can be extended to each child, all the way down.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: a constraint graph has 10 variables, domain size 3, and a cycle cutset of size 2. What is the bound on the work, d<sup>c</sup> (n − c) d²?', ['648', '59,049', '90', '27'], 0,
       '3² × 8 × 9.', '9 × 8 × 9 = 648.')
K.quiz('x', 'In the style of a CMU 15-780 exam: why does min-conflicts get faster, not slower, per variable as N queens grows?', ['Larger boards have fewer solutions', 'Solutions become denser in the space, so a repair is almost always a few moves away', 'It uses more memory', 'It switches to backtracking'], 1,
       'Density of solutions.', 'For large N, a random placement is close to many solutions, so few repairs are needed.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Tree CSP with n = 10, d = 3: how many checks does n d² give?', '90', '10 × 9.',
       ['d² = 9.', 'n d² = 10 × 9.', eq('90')], check=90)
K.calc('e', 'Backtracking worst case for n = 10, d = 3: d<sup>n</sup>.', '59049', '3¹⁰.',
       ['3⁵ = 243.', '243².', eq('59,049')], check=3 ** 10)
K.calc('e', 'Pairs of queens among 4 queens (the most attacking pairs possible).', '6', '4 × 3 ⁄ 2.',
       ['4 × 3 = 12.', 'Each pair counted twice.', eq('6')], check=6)
K.calc('m', 'Cutset conditioning on Australia with c = 1, n = 7, d = 3: d<sup>c</sup> (n − c) d².', '162', '3 × 6 × 9.',
       ['d<sup>c</sup> = 3.', '(n − c) d² = 6 × 9 = 54.', eq('3 × 54 = 162')], check=162)
K.calc('m', 'Independent parts: n = 80 split into 4 parts of 20 with d = 2. Work 4 × 2²⁰?', '4194304', '2²⁰ = 1,048,576.',
       ['2²⁰ = 1,048,576.', '× 4.', eq('4,194,304')], check=4 * 2 ** 20)
K.calc('m', 'Tree decomposition with n = 50, d = 2 and tree width w = 3: n d<sup>w+1</sup>.', '800', '50 × 2⁴.',
       ['d<sup>w+1</sup> = 2⁴ = 16.', '50 × 16.', eq('800')], check=800)
K.calc('m', 'Cutset with n = 30, d = 2, c = 3: d<sup>c</sup> (n − c) d².', '864', '8 × 27 × 4.',
       ['2³ = 8.', '27 × 4 = 108.', eq('8 × 108 = 864')], check=864)
K.calc('h', 'Chain A &lt; B &lt; C &lt; D with domains {1, ..., 4}. How many solutions does it have?', '1', 'Strictly increasing from 4 values.',
       ['We need 4 different values in increasing order.', 'Only 1, 2, 3, 4.', eq('exactly 1 solution')], check=1)
K.calc('h', 'Same chain with domains {1, ..., 5}: number of solutions (choose 4 of 5 values in order).', '5', '5 choose 4.',
       ['Any 4 of the 5 values, sorted, give one solution.', '5 choose 4 = 5.', eq('5 solutions')], check=5)
K.calc('x', 'In the style of an IIT Madras exam: a min-conflicts step on 8 queens checks every row of the chosen column against all other queens. How many queen pair checks is that per step?', '56', '8 rows × 7 other queens.',
       ['8 rows to try.', 'Each row is checked against the 7 other queens.', eq('8 × 7 = 56 checks')], check=56)

# ---------------------------------------------------------------- assignments
K.assign('mcq', 'm', 'Min-conflicts for N queens',
         '<p>Write <code>min_conflicts(board, max_steps, seed)</code>. board[c] is the row of the queen in column c. Call random.seed(seed) first. Each step: list the attacked columns. If there are none, return the board. Otherwise pick one with random.choice, count its conflicts in every row, and move it to a row with the fewest conflicts (random.choice among ties). After max_steps return the board as it is. A helper count_attacks is given for the checks.</p>',
         '''
import random

def count_attacks(board):
    count = 0
    for c1 in range(len(board)):
        for c2 in range(c1 + 1, len(board)):
            if board[c1] == board[c2] or abs(board[c1] - board[c2]) == c2 - c1:
                count = count + 1
    return count

def min_conflicts(board, max_steps, seed):
    # your code here
    pass
''', [("count_attacks(min_conflicts([0, 0, 0, 0, 0, 0, 0, 0], 300, 1))", 0),
      ("count_attacks(min_conflicts([4, 5, 6, 3, 4, 5, 6, 5], 300, 3))", 0),
      ("count_attacks(min_conflicts([0] * 20, 300, 2))", 0),
      ("min_conflicts([1, 3, 0, 2], 10, 5)", [1, 3, 0, 2])],
         '''
import random

def count_attacks(board):
    count = 0
    for c1 in range(len(board)):
        for c2 in range(c1 + 1, len(board)):
            if board[c1] == board[c2] or abs(board[c1] - board[c2]) == c2 - c1:
                count = count + 1
    return count

def min_conflicts(board, max_steps, seed):
    random.seed(seed)
    board = board[:]
    n = len(board)

    def conflicts(col, row):
        count = 0
        for c in range(n):
            if c != col and (board[c] == row or abs(board[c] - row) == abs(c - col)):
                count = count + 1
        return count

    for step in range(max_steps):
        attacked = []
        for c in range(n):
            if conflicts(c, board[c]) > 0:
                attacked.append(c)
        if len(attacked) == 0:
            return board
        col = random.choice(attacked)
        counts = []
        for r in range(n):
            counts.append(conflicts(col, r))
        best = min(counts)
        rows = []
        for r in range(n):
            if counts[r] == best:
                rows.append(r)
        board[col] = random.choice(rows)
    return board
''', 'Write a helper conflicts(col, row) inside the function. Build the list of attacked columns and the list of best rows with plain loops.', '<p>With random choices the search almost never cycles. Try the same board with a different seed: the solution may differ, but it is found in a few dozen steps. If you always picked the first attacked column and the first best row instead, the search would often go round in circles.</p>')
K.assign('treecsp', 'h', 'Solve a tree CSP',
         '<p>Write <code>solve_tree(order, parent, domains)</code> for a tree CSP where every edge means "different values". order lists the variables with parents first. Do the backward pass (remove parent values with no different value left in the child), then the forward pass (first value in the domain that differs from the parent). Return the assignment dict, or None if a domain becomes empty.</p>',
         '''
def solve_tree(order, parent, domains):
    # your code here
    pass
''', [("solve_tree(['A', 'B', 'C', 'D'], {'B': 'A', 'C': 'A', 'D': 'B'}, {'A': ['red', 'green'], 'B': ['red'], 'C': ['red', 'green'], 'D': ['green', 'red']})", {'A': 'green', 'B': 'red', 'C': 'red', 'D': 'green'}),
      ("solve_tree(['A', 'B'], {'B': 'A'}, {'A': ['x'], 'B': ['x']})", None),
      ("solve_tree(['A'], {}, {'A': ['x', 'y']})", {'A': 'x'})],
         '''
def solve_tree(order, parent, domains):
    dom = {}
    for v in domains:
        dom[v] = list(domains[v])
    for child in reversed(order[1:]):
        p = parent[child]
        for v in dom[p][:]:
            partner = False
            for w in dom[child]:
                if w != v:
                    partner = True
            if not partner:
                dom[p].remove(v)
        if len(dom[p]) == 0:
            return None
    value = {}
    for x in order:
        chosen = None
        for v in dom[x]:
            if x not in parent or v != value[parent[x]]:
                chosen = v
                break
        if chosen is None:
            return None
        value[x] = chosen
    return value
''', 'Walk the order backwards for the first pass and forwards for the second. Copy the domains first.', '<p>B can only be red, so A loses red in the backward pass, exactly as in the lesson.</p>')

K.must('Min-conflicts', 'Complete random assignment, move a random conflicted variable to its least conflicting value. About 50 steps for a million queens (AIMA).')
K.must('Escaping traps', 'Sideways moves, tabu search, constraint weighting, restarts. Local search cannot prove no solution.')
K.must('Tree CSP', 'O(n d²): directional arc consistency backward, then assign forward, no backtracking.')
K.must('Cutset conditioning', 'O(d<sup>c</sup>(n − c)d²). Australia: cutset {SA}.')
K.must('Tree decomposition', 'O(n d<sup>w+1</sup>), w = tree width.')

T = K.topic(
    slug='csp-local', topic='csp-local', step=(5, 'Constraint satisfaction', 'cai-csp', 'Problems made of variables, domains and constraints: arc consistency, backtracking with smart ordering, and local search.', 'College'),
    title='Local search for CSPs and problem structure', short='Min-conflicts and structure', badge='5.3', minutes=45,
    lead='Repair a complete assignment instead of building one: min-conflicts solves huge N queens problems in a few steps. Then use the shape of the constraint graph: trees are solved in linear time, and cutsets turn near trees into trees.',
    desc='Min-conflicts and its results, plateaux, tabu search and constraint weighting, independent sub problems, tree structured CSPs in O(nd²), cutset conditioning, tree decomposition and a comparison with backtracking.',
    summary='Min-conflicts local search, tabu and weighting, tree CSPs, cutset conditioning and tree decomposition.',
    keywords=['min-conflicts', 'local search CSP', 'tree structured CSP', 'cutset conditioning', 'tree decomposition', 'tabu search'],
    recap='<p>Repair a full assignment with min-conflicts, or exploit tree shape to solve without backtracking.</p>',
    nb={'minconf': 'Min-conflicts on 4 queens', 'tree': 'Solving a tree shaped CSP'})
