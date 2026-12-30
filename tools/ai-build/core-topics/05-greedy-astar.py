# Chapter 3.1: greedy best first and A* search. Source: slide Set 2, slides 53 to 70 (heuristic search and the
# meaning of h(n), food for thought IV on necessary and sufficient conditions, straight line distance on Romania,
# greedy best first and the trap of slide 58, the Iasi to Fagaras loop, A* with f = g + h and its Romania trace,
# admissibility, consistency and the questions on optimality and complexity) and the class of 31 January 2026.
# The optimality proofs, optimal efficiency and weighted A* follow Russell and Norvig, AIMA 4th ed., section 3.5.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('astar', r'''
# A* search on the Romania map, with the straight line distance to Bucharest as h.
roads = [("Arad", "Zerind", 75), ("Arad", "Sibiu", 140), ("Arad", "Timisoara", 118), ("Zerind", "Oradea", 71),
         ("Oradea", "Sibiu", 151), ("Timisoara", "Lugoj", 111), ("Lugoj", "Mehadia", 70), ("Mehadia", "Drobeta", 75),
         ("Drobeta", "Craiova", 120), ("Craiova", "Rimnicu Vilcea", 146), ("Craiova", "Pitesti", 138),
         ("Sibiu", "Fagaras", 99), ("Sibiu", "Rimnicu Vilcea", 80), ("Rimnicu Vilcea", "Pitesti", 97),
         ("Fagaras", "Bucharest", 211), ("Pitesti", "Bucharest", 101)]
h = {"Arad": 366, "Zerind": 374, "Oradea": 380, "Sibiu": 253, "Timisoara": 329, "Lugoj": 244, "Mehadia": 241,
     "Drobeta": 242, "Craiova": 160, "Rimnicu Vilcea": 193, "Fagaras": 176, "Pitesti": 100, "Bucharest": 0}

def astar(start, goal):
    frontier = [(h[start], 0, [start])]          # (f, g, path)
    best_g = {start: 0}
    while len(frontier) > 0:
        frontier.sort()
        f, g, path = frontier.pop(0)
        city = path[-1]
        print("expand", city, " g =", g, " h =", h[city], " f =", f)
        if city == goal:
            return g, path
        for a, b, cost in roads:
            if city == a or city == b:
                nxt = b if city == a else a
                new_g = g + cost
                if nxt not in best_g or new_g < best_g[nxt]:
                    best_g[nxt] = new_g
                    frontier.append((new_g + h[nxt], new_g, path + [nxt]))
    return None

print(astar("Arad", "Bucharest"))
''')

K.code('inconsistent', r'''
# An admissible but INCONSISTENT heuristic breaks graph search A* that never reopens a closed state.
# Roads: S-A 1, A-B 1, S-B 4, B-G 3. The best path is S, A, B, G with cost 5.
roads = {"S": [("A", 1), ("B", 4)], "A": [("B", 1)], "B": [("G", 3)], "G": []}
h = {"S": 0, "A": 4, "B": 0, "G": 0}     # h(A) = 4 > cost(A, B) + h(B) = 1, so h is not consistent

frontier = [(h["S"], 0, ["S"])]
closed = []
while len(frontier) > 0:
    frontier.sort()
    f, g, path = frontier.pop(0)
    node = path[-1]
    if node in closed:
        continue
    print("expand", node, "with g =", g, "f =", f)
    if node == "G":
        print("returned cost", g, "but the best cost is 5")
        break
    closed.append(node)
    for nxt, cost in roads[node]:
        if nxt not in closed:
            frontier.append((g + cost + h[nxt], g + cost, path + [nxt]))
''')

K.lesson('idea', 'Heuristics: knowing roughly where the goal is', f'''
<h3>The church tower above the roofs</h3>
<p>You are in an old town that you do not know. The lanes are winding, and you have no map. But above the roofs you see the church tower, and right beside it is your hotel. At every corner you look up. Left leads more in the direction of the tower, right leads away from it. So left.</p>
<p>The tower does not tell you the way. Between you and it there might be a canal without a bridge. But it does tell you roughly how far it still is, and this rough knowledge saves you from half of all the wrong turnings.</p>
<p>The methods in the last two chapters did not have a tower. They only knew how far they had already walked. In this chapter they get one.</p>
{src('slide Set 2, slides 53 to 57, and the class of 31 January 2026.')}
<p>Such an estimate is called a heuristic, h for short. The word comes from Greek and is related to &ldquo;eureka&rdquo;, I have found it.</p>
{wwh('A heuristic function h(n) is an estimate of the cost of the cheapest path from the state of node n to a goal. It must be non negative and h(n) = 0 at every goal.',
     'It lets the search look ahead. If h(n1) &lt; h(n2), n1 is probably closer to the goal, so the search can try it first and skip much useless work.',
     'Design h from knowledge of the problem, often by solving a simpler version of it (chapter 3.2). Then use h to order the frontier: alone (greedy best first) or added to g (A*).')}
<p>For the map of Romania h is the distance as the crow flies to Bucharest. From Arad 366 kilometres, from Sibiu 253, from Pitesti 100, from Bucharest 0. These numbers are not on the roads. You measure them with a ruler on the map, once, and write them in a table.</p>
<p>Two things are asked of h. It must not be negative, because no way is shorter than nothing. And at the goal it must be 0, because there is nothing left to walk. Everything else is a question of quality: a good h is close to the truth, a bad one knows little.</p>
{note('Food for thought IV asks for necessary and sufficient conditions. For optimal A*: admissibility is sufficient for tree search, consistency is sufficient for graph search. Neither is necessary: a slightly overestimating h can still return the optimal path by luck, but then nothing is guaranteed.', 'exam')}
<p>A search that uses an estimate is called informed. The question is only what one does with the estimate. There are two answers to that. The first is obvious, and it is wrong.</p>
''', kw=['heuristic', 'informed search', 'h(n)', 'straight line distance', 'merit of a node'])

K.lesson('greedy', 'Greedy best first search', f'''
<h3>The hiker who only looks at the summit</h3>
<p>A hiker sees the summit and always goes in the direction that brings him closer to it. He makes good progress. After an hour he is standing in front of a cliff, two hundred metres below the top. As the crow flies he has never been so close. In order to get up, he has to go all the way back.</p>
<p>This is greedy best first search. It always takes the place that looks closest to the goal. How much it has already cost to get there does not interest it.</p>
{src('slide Set 2, slides 58 and 59.')}
{wwh('Greedy best first search always expands the node with the lowest h(n), the one that looks closest to the goal.',
     'It often reaches a goal very quickly, expanding few nodes, because it heads straight for the goal.',
     'Order the frontier by h(n) only. Ignore g(n), the cost already paid.')}
<p>From Arad it goes like this. Sibiu is 253 away from Bucharest, Timisoara 329, Zerind 374. So Sibiu. From there Fagaras looks best with 176. And from there a road leads straight to Bucharest. Three steps, not one detour, not one place looked at in vain. Only the way is 450 kilometres long, and there is one with 418.</p>
{viz('searchgraph', alg='greedy', gr='trap', start='S', goal='Goal')}
<p>Set the animation to greedy best first and look at how little grey there is. Then switch to uniform cost and compare. That is the temptation: greedy is fast, and usually it is not even bad.</p>
{steps('The trap of slide 58', [
    'From S there are two ways: S → n1 → n2 → Goal (10 + 10 + 10 = 30) and S → n3 → Goal (100 + 10 = 110).',
    'h(n1) = 20 and h(n3) = 10. Greedy takes n3 because it looks closer.',
    'From n3 the goal is one step away, so greedy returns S, n3, Goal with cost 110.',
    eq('greedy pays 110 while the best path costs 30, because it ignores the 100 it paid to reach n3')])}
<p>Here it is bad. Imagine two shops. One is right beside your goal, but the taxi there costs 100. The other is a bit further away, and the bus costs 10. Greedy says: &ldquo;Closer is better,&rdquo; and gets into the taxi. The 100 have been paid, they are gone, and it does not look back at them. In the end it has paid 110 instead of 30.</p>
<p>It can get even worse. From Iasi to Fagaras, Neamt looks like the right direction. But Neamt is a dead end. The only way out leads back to Iasi. There greedy looks around, sees that Neamt is closest, and goes back in. Without a list of the places already visited it does this for ever.</p>
{table(['Property', 'Greedy best first'], [
    ['Complete', 'No in tree search (Iasi, Neamt loop). Yes in graph search on a finite space.'],
    ['Optimal', 'No (450 against 418, 110 against 30)'],
    ['Time and space', 'O(b<sup>m</sup>) in the worst case, but often far less with a good h']])}
''', kw=['greedy best first search', 'greedy', 'trap', 'Iasi', 'Neamt', 'not optimal'])

K.lesson('astar', 'A* search: f(n) = g(n) + h(n)', f'''
<h3>The careful traveller&rsquo;s bill</h3>
<p>A woman is planning a trip and has several half-finished routes in front of her. Behind each one she writes two numbers. On the left: what I have already spent for it. On the right: what will probably still be added. Then she adds them up and continues with the route where the total is smallest.</p>
<p>This is all there is to the most famous search method of artificial intelligence. It is called A*, spoken &ldquo;A star&rdquo;, and it has been known since 1968.</p>
{src('slide Set 2, slides 60 to 66.')}
{wwh('A* expands the node with the lowest f(n) = g(n) + h(n): the cost paid so far plus the estimated cost still to go.',
     'Greedy ignores the past (g) and UCS ignores the future (h). A* adds them, so f(n) estimates the cost of the cheapest solution through n. With a good h it is both optimal and much faster than UCS.',
     'Keep the frontier as a priority queue on f. Take out the lowest f, test for the goal, and add the children with their f values. Replace a frontier entry if a cheaper g to the same state appears.')}
{fxs(fx('Evaluation function of A*', 'f(n) = g(n) + h(n)', 'g(n) is the cost of the path of node n, h(n) the estimate from n to a goal. With h = 0 A* is UCS. With g ignored it is greedy.', key=True))}
<p>g is the past. h is the guess about the future. f is what the whole journey will probably cost if one takes this route. If one leaves h out, UCS is left, which only looks back. If one leaves g out, greedy is left, which only looks ahead.</p>
{steps('A* from Arad to Bucharest, as in the slide figures', [
    'Expand Arad (f = 0 + 366 = 366). Add Sibiu 140 + 253 = 393, Timisoara 118 + 329 = 447, Zerind 75 + 374 = 449.',
    'Expand Sibiu (393). Add Rimnicu Vilcea 220 + 193 = 413, Fagaras 239 + 176 = 415, Oradea 291 + 380 = 671, and Arad again 280 + 366 = 646.',
    'Expand Rimnicu Vilcea (413). Add Pitesti 317 + 100 = 417, Craiova 366 + 160 = 526, Sibiu 300 + 253 = 553.',
    'Expand Fagaras (415). Add Bucharest 450 + 0 = 450 and Sibiu 338 + 253 = 591. A goal is on the frontier, but not with the lowest f.',
    'Expand Pitesti (417). Add Bucharest 418 + 0 = 418, Rimnicu Vilcea 607 and Craiova 615.',
    eq('take out Bucharest with f = 418: Arad, Sibiu, Rimnicu Vilcea, Pitesti, Bucharest, the optimal route')])}
{code('astar')}
<p>Read the output like a diary. Arad: spent nothing, still 366 to go, total 366. Then Sibiu: 140 spent, 253 to go, 393. Then Rimnicu Vilcea with 413 and Fagaras with 415. And here you see the difference from the greedy hiker. Fagaras is closer to Bucharest than Rimnicu Vilcea, 176 against 193. Nevertheless Rimnicu Vilcea comes first, because less has been spent for it.</p>
<p>From Fagaras Bucharest gets into the list, with 450. But Pitesti has 417 and has its turn first. From there Bucharest costs 418. That comes out first, and it is over.</p>
<p>Notice that the numbers for f never get smaller: 366, 393, 413, 415, 417, 418. The estimate starts optimistically and is corrected upwards, bit by bit, until it is the truth. That is no coincidence, and the next section explains what it depends on.</p>
{viz('searchgraph', alg='astar', gr='romania', start='Arad', goal='Bucharest')}
<p>Take A* in the animation, from Arad to Bucharest. Six places are taken out. With UCS there were thirteen, for exactly the same result. The whole west of the country remains white, because the crow flies in the other direction.</p>
''', kw=['A star', 'A*', 'f = g + h', 'evaluation function', 'Romania A* trace'])

K.lesson('conditions', 'Admissible and consistent heuristics', f'''
<h3>The craftsman who is never too expensive</h3>
<p>You are asking three craftsmen how much a new bathroom will cost. The first one always says too little. You learn that in the end it is a bit more, never less. The second one sometimes says too much. Whom do you ask if you want to be sure of finding the cheapest?</p>
<p>The first one, strangely enough. If he says &ldquo;at least 5,000&rdquo; and somebody else has already finished it for 4,800, then you can cross him off safely. With the second one you cannot. He says 6,000, you cross him off, and in reality he would have done it for 4,500. You will never find out.</p>
{src('slide Set 2, slides 67 to 69.')}
<p>An estimate that never says too much is called admissible. It may be too low. It may even be 0. It just must not frighten anybody away who would have been cheap.</p>
{fxs(
    fx('Admissible', 'h(n) ≤ h*(n) for every n', 'h*(n) is the true cost of an optimal path from n to a goal (∞ if there is none). An admissible h never overestimates: it is optimistic. Also h(goal) = 0.', key=True),
    fx('Consistent (monotone)', 'h(n1) ≤ C(n1, a, n2) + h(n2) for every action a from n1 to n2', 'A triangle inequality: the estimate cannot drop by more than the cost of a step. It must hold for every action between n1 and n2.', key=True),
    fx('Consistency implies admissibility', '(∀ n1, n2, a) h(n1) ≤ C(n1, a, n2) + h(n2)  ⇒  (∀ n) h(n) ≤ h*(n)', 'Proof by induction on the number of steps to the goal (below). The other direction is false.'))}
<p>The distance as the crow flies is admissible, because no road is shorter than a straight line. For that one does not have to check a single road.</p>
<p>The second word is consistent. It is a little stricter, and it is about two estimates fitting together. Suppose a signpost says &ldquo;to the sea at least 20 km&rdquo;. You walk 3 km, and the next one says &ldquo;to the sea at least 5 km&rdquo;. Then something is not right. If it were still at least 20 and you have walked 3, then it must still be at least 17. The estimate has fallen by more than you have walked. With a consistent h that does not happen.</p>
{steps('Proof that consistent implies admissible', [
    'Take an optimal path n = n0, n1, ..., nk = goal. Induction on k.',
    'k = 0: n is a goal, h(n) = 0 = h*(n).',
    'Step: by consistency h(n0) ≤ C(n0, n1) + h(n1). By induction h(n1) ≤ h*(n1).',
    eq('h(n0) ≤ C(n0, n1) + h*(n1) = h*(n0)')])}
<p>This proof says: whoever is consistent is automatically admissible too. It goes backwards from the goal. At the goal the estimate is 0, that is right. One step before it, it can be at most as big as this step. Two steps before it at most as big as the two, and so on.</p>
{steps('Why consistency makes f never decrease along a path', [
    'Let n2 be a child of n1 by action a. Then g(n2) = g(n1) + C(n1, a, n2).',
    'f(n2) = g(n1) + C(n1, a, n2) + h(n2).',
    'By consistency C(n1, a, n2) + h(n2) ≥ h(n1).',
    eq('f(n2) ≥ g(n1) + h(n1) = f(n1)')])}
<p>And the second one explains the numbers from the diary. If h falls by at most as much as g rises, the sum of the two cannot fall. So f only ever goes upwards. A* pushes a line across the map that keeps moving outwards, but not as a circle like UCS. It is an egg that points towards the goal.</p>
''', kw=['admissible', 'consistent', 'monotone', 'triangle inequality', 'h star', 'contours'])

K.lesson('optimal', 'Is A* optimal, and how fast is it', f'''
<h3>Why one can go home with a clear conscience</h3>
<p>You have an offer for 450 on the table, a fixed price, a finished route. Beside it lies a half-finished route: 317 spent, at least another 100 to come. Do you sign?</p>
<p>Not yet. &ldquo;At least 417&rdquo; could turn into something that is less than 450. You have to have a look first. But if all the half-finished routes have an estimate of 450 or more, and if this estimate never says too much, then you can sign. Not one of them can get cheaper.</p>
{steps('A* tree search with an admissible h is optimal', [
    'Let the optimal cost be C*. Suppose a suboptimal goal G2 with g(G2) &gt; C* is on the frontier.',
    'Some node n on an optimal path is also on the frontier (the start is, and its optimal child replaces it, and so on).',
    'Admissibility gives f(n) = g(n) + h(n) ≤ g(n) + h*(n) = C*.',
    'And f(G2) = g(G2) + 0 &gt; C*. So f(n) &lt; f(G2), and n is expanded before G2.',
    eq('every node on the optimal path is expanded before G2, so the first goal taken out costs C*')])}
<p>This is the whole proof, only with letters. The route that is too expensive has f = its own price, which is more than C*. Somewhere there is a piece of the best route in the list, and its f is at most C*. So the piece is taken first. The expensive one never gets its turn before the good one.</p>
<h3>When the signposts do not fit</h3>
{code('inconsistent')}
<p>This small example is worth going through with your finger. There are four places. From S to A it costs 1, from A to B again 1, so 2 to B. But there is also a direct road from S to B for 4. The estimate for A is 4, the one for B is 0. Both are admissible, for from A to G it really is 4. But they do not fit together: the step from A to B costs 1, and the estimate falls by 4.</p>
<p>What happens? B comes in with 4 + 0 = 4. A comes in with 1 + 4 = 5. So B is taken first, with the expensive price of 4, and is ticked off. Then A comes and says: &ldquo;I know a way to B for 2!&rdquo; But B has been ticked off. In the end it is 7 instead of 5.</p>
<p>There are two cures. Either you take a consistent estimate, then it cannot happen. Or you allow places that have been ticked off to be opened again if somebody brings a cheaper price. The program further up with the Romanian map does it the second way.</p>
{fxs(
    fx('What A* expands', 'surely every n with f(n) &lt; C*, maybe some with f(n) = C*, never any with f(n) &gt; C*', 'With a consistent h.'),
    fx('Optimally efficient', 'no other optimal algorithm using the same h expands fewer nodes (up to ties)', 'Any algorithm that skips a node with f(n) &lt; C* risks missing a cheaper solution.', key=True),
    fx('Effective branching factor', 'N + 1 = 1 + b* + (b*)² + ... + (b*)<sup>d</sup>', 'If A* generates N nodes for a solution at depth d, b* measures how well h focuses the search. b* close to 1 is ideal.'))}
<p>The middle box is the reason for A*&rsquo;s fame. With the same estimate no other method that guarantees the best way can get by with less work, apart from ties. Whoever leaves out a place with an f below the best price is taking a risk, for the best way could have gone through there.</p>
{note('The time of A* is still exponential in general, and the memory is its real weak point: it keeps every generated node. That is why chapter 3.3 builds IDA*, RBFS and SMA*.', 'warn')}
''', kw=['A* optimality', 'optimally efficient', 'reopening', 'effective branching factor', 'inconsistent heuristic'])

K.lesson('maths', 'The maths: weighted A* and the cost of a bad h', f'''
<h3>A bit of impatience</h3>
<p>A woman is looking for a flat. She knows that if she keeps on looking until she has the very best one, it will take until spring. So she says: &ldquo;If it is at most a tenth dearer than the best possible one, I&rsquo;ll take it.&rdquo; That is not laziness. It is an agreement with a number in it.</p>
<p>With A* one can agree on the same thing. One multiplies the estimate by a number w that is a little bigger than 1. Then the search takes the direction more seriously and the past less so.</p>
{fxs(
    fx('Weighted A*', 'f(n) = g(n) + w · h(n), w ≥ 1', 'w = 1 is A*. A larger w trusts h more, so the search is faster and greedier.'),
    fx('Bounded suboptimality', 'cost found ≤ w · C*', 'With an admissible h, weighted A* is at most w times worse than the optimum. w = 1.5 means at most 50 percent more cost.', key=True),
    fx('Error and work', 'if |h* − h| ≤ c for a constant c, the work is about b<sup>c</sup>, not b<sup>d</sup>', 'Constant absolute error still costs exponential in c. Relative error ε = (h* − h) ⁄ h* gives about b<sup>ε d</sup>.'))}
<p>And the nice thing is: one knows beforehand how much one can lose at most. With w = 1.5 the way found is never more than one and a half times as long as the best one. Usually it is much better than that.</p>
{steps('Worked example: weighted A* bound', [
    'An optimal route costs C* = 418. We run weighted A* with w = 1.2 and an admissible h.',
    'The guarantee is cost ≤ 1.2 × 418.',
    eq('cost ≤ 501.6, so the 450 route via Fagaras is allowed, and is in fact what a greedy enough search returns')])}
<p>With w = 1.2 it may be up to 501.6 instead of 418. The way through Fagaras with 450 would be allowed.</p>
{steps('Worked example: effective branching factor', [
    'A* finds a solution at depth d = 2 after generating N = 6 nodes.',
    'Solve 6 + 1 = 1 + b* + (b*)², so (b*)² + b* − 6 = 0.',
    '(b* + 3)(b* − 2) = 0.',
    eq('b* = 2')])}
<p>The second example answers the question &ldquo;how good is my estimate really?&rdquo; with one single number. A* has produced 6 slips and found something at depth 2. If one pretends that it was a completely regular tree, each node would have had 2 children. This is called the effective branching factor. A perfect estimate would have 1, because then one goes straight there. The next chapter uses this number to compare estimates.</p>
''', kw=['weighted A*', 'bounded suboptimal', 'heuristic error', 'effective branching factor'])

K.lesson('compare', 'Greedy against UCS against A*', f'''
<h3>Three ways of crossing the old town</h3>
<p>The first person walks and counts the steps. She will find the shortest way, but first she will also have been through all the lanes behind her. The second only looks at the tower. He is quickly there, or he is standing at the canal. The third counts the steps and looks at the tower.</p>
{versus('Three ways to order the frontier', ['', 'UCS', 'Greedy best first', 'A*'], [
    ['Order by', 'g(n)', 'h(n)', 'g(n) + h(n)'],
    ['Looks at', 'The past only', 'The future only', 'Both'],
    ['Optimal', 'Yes', 'No', 'Yes, with admissible h (tree) or consistent h (graph)'],
    ['Complete', 'Yes (costs ≥ ε)', 'Only in graph search on finite spaces', 'Yes (costs ≥ ε, finite b)'],
    ['Romania, Arad to Bucharest', '418, 13 cities taken out', '450, 4 cities', '418, 6 cities'],
    ['Slide 58 trap', '30', '110', '30']],
    'A* is the right default when you have an admissible heuristic. Greedy is useful only when any solution will do and speed matters most.')}
<p>The row with Romania sums everything up. 418 with thirteen places, 450 with hardly any work, 418 with six places.</p>
{scene('route planning in a game', '<p>Units in a strategy game move across a grid with walls and forests. Game engines use A* with the Manhattan or octile distance as h, because it is admissible on grids and gives the shortest path. When thousands of units move at once, they switch to weighted A* (w around 1.5) or precomputed paths, trading a little path quality for a large saving in time.</p>')}
<p>In a game nobody would notice if a soldier takes three steps too many. But everybody would notice if the picture stands still for a tenth of a second. That is why people there like to take a little impatience, with a w of around 1.5. With an ambulance one would decide differently.</p>
''', kw=['UCS against A*', 'greedy against A*', 'game pathfinding'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the tower to the theorem</h3>
{ladder(
    '<p>A* is like a hiker who adds the distance walked so far to a guess of the distance still to go, and always continues from the spot with the smallest total. If the guess is never too big, the hiker finds the shortest way.</p>',
    '<p>f = g + h. Admissible h ≤ h* makes A* tree search optimal. Consistent h(n1) ≤ C + h(n2) makes f non decreasing, so graph search is optimal without reopening. Consistent implies admissible. A* is optimally efficient but needs exponential memory.</p>',
    '<p>A* with a consistent h is UCS on reduced costs C − h(x) + h(y) ≥ 0. Weighted A* gives cost ≤ w C*. With inconsistent h, graph search must reopen closed states (or use pathmax), and the number of re expansions can be exponential in the worst case (Martelli 1977).</p>',
    '<p>Research directions include anytime A* variants (ARA*, which lowers w over time), real time search (LRTA*) for robots that must move before planning ends, multi agent path finding (CBS), and learned heuristics from neural networks that keep or relax admissibility guarantees.</p>')}
{deep('pathmax', '<p>If an admissible h is inconsistent, you can make f non decreasing by using f(n2) = max(f(n1), g(n2) + h(n2)) for a child n2 of n1. This keeps admissibility, because the true cost through n2 is at least f(n1), which is a lower bound on any solution through n1.</p>')}
<h3>A second example: the mountain rescuers of Brașov</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ioana and Radu are volunteers with a mountain rescue team near Brașov. On a Saturday in October a call comes in: a hiker has twisted her ankle at the old shepherd&rsquo;s hut. She has a signal, so they know exactly where she is. The two of them are standing at the car park with a map that shows which paths there are and how many minutes each piece takes.</p>
<p>Radu is new and strong. He looks through the binoculars. &ldquo;The hut is over there,&rdquo; he says. &ldquo;The path on the right leads straight to it.&rdquo; On the map the hut is 40 minutes away from the end of this path, measured as if one could walk in a straight line. Ioana shakes her head. &ldquo;How long does it take to get there?&rdquo; The path on the right climbs up through the gully. 95 minutes. &ldquo;95 and at least 40,&rdquo; she says, &ldquo;that makes 135.&rdquo;</p>
<p>The path on the left first leads away from the hut, round the forest. 30 minutes to the bridge, and from there it is at least 75 in a straight line. &ldquo;105,&rdquo; says Ioana. Radu pulls a face, because it looks like a detour. She writes both of them on the edge of the map: 135, 105. &ldquo;We&rsquo;ll look further where the smaller number is.&rdquo;</p>
<p>From the bridge there are two possibilities. Along the stream: 25 more minutes, and then at least 55. So 30 + 25 + 55 = 110. Up the forest road: 50 minutes, and then at least 26. So 30 + 50 + 26 = 106. &ldquo;The forest road,&rdquo; says Radu, who is getting the hang of it. From the end of the forest road there is only one path to the hut left, and it takes 28 minutes. 30 + 50 + 28 = 108.</p>
<p>&ldquo;So 108,&rdquo; says Radu, and is already putting on his rucksack. &ldquo;Wait,&rdquo; says Ioana. She points to the edge of the map. There is still the stream with 110 and the gully with 135. &ldquo;Both are at least as much. And my estimates never say too much, because nobody walks faster than in a straight line on the flat. So now we can go.&rdquo; It has taken them two minutes.</p>
<p>On the way Radu asks what would have happened if she had been wrong with her estimates. &ldquo;If I&rsquo;d guessed too low, we would have calculated a bit longer,&rdquo; says Ioana. &ldquo;If I&rsquo;d guessed too high, I might have crossed off the right path without knowing it. So when in doubt, too low.&rdquo;</p>
<p>After an hour and three quarters they are at the hut. The hiker has made tea on the shepherd&rsquo;s stove.</p>
<h3>A wrong belief: the more accurate the estimate, the safer</h3>
<p>Somebody replaces the distance as the crow flies with an estimate that is on average much closer to the truth, but is a little too high now and then. The search gets faster, and everybody is happy. Only the guarantee is gone. For finding the best way it is not important that h is accurate. It is important that it never says too much. An estimate that is too low costs time. One that is too high can cost the best solution, and nobody gets a message about it.</p>
''', kw=['hiker', 'pathmax', 'ARA*', 'LRTA*', 'learned heuristics'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A heuristic is a church tower above the roofs: it says roughly how far it still is. Whoever follows only the tower is fast and sometimes ends up at the canal. A* adds what has been spent to what is estimated, and takes the smallest total. If the estimate never says too much, the first goal that is taken out is the best one. If the signposts also fit together, one never has to open a place twice. And with a little impatience, that is w above 1, one buys speed for a loss that is known beforehand.</p>
{recap([
    'A heuristic h(n) estimates the cost from n to a goal. It is non negative and 0 at goals.',
    '<b>Greedy best first</b> orders by h only. Fast but not optimal (450 on Romania, 110 on the slide 58 trap) and can loop in tree search.',
    '<b>A*</b> orders by f = g + h. On Romania it takes out 6 cities and finds 418.',
    '<b>Admissible</b>: h ≤ h*. Enough for optimal tree search. <b>Consistent</b>: h(n1) ≤ C(n1, a, n2) + h(n2). Enough for optimal graph search, and it implies admissible.',
    'With consistent h, f never decreases along a path, and A* is optimally efficient. Its weak point is memory.',
    'Weighted A* with f = g + w h finds a cost at most w C*.'],
    'chapter 3.2 shows how to design good heuristics, compare them, and measure them with the effective branching factor.')}
<p>Something for today: on your next walk to somewhere you know, stop at each fork and say two numbers: how many minutes you have walked so far, and how many it will be at least. Add them up. If the total is ever smaller than at the last fork, one of your estimates did not fit together with the other.</p>
{nbcard('greedy-astar', 'Run A* on Romania, see an inconsistent heuristic fail, then write A* and a consistency checker yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A* orders the frontier by', ['g(n)', 'h(n)', 'g(n) + h(n)', 'g(n) × h(n)'], 2,
       'Past plus future.', 'f(n) = g(n) + h(n).')
K.quiz('e', 'Greedy best first search orders the frontier by', ['g(n)', 'h(n)', 'f(n)', 'depth'], 1,
       'Only the future.', 'It expands the node that looks closest to the goal.')
K.quiz('e', 'An admissible heuristic', ['Never underestimates', 'Never overestimates', 'Is always 0', 'Is always exact'], 1,
       'Optimistic.', 'h(n) ≤ h*(n) for every n.')
K.quiz('e', 'What value must h have at a goal?', ['1', '0', '∞', 'Any value'], 1,
       'Nothing left to pay.', 'h(goal) = 0 is required.')
K.quiz('m', 'On the slide 58 trap, what cost does greedy best first return?', ['30', '100', '110', '20'], 2,
       'It goes to n3.', 'S → n3 (100) → Goal (10) = 110.')
K.quiz('m', 'In the A* Romania trace, which city is expanded right after Rimnicu Vilcea (413)?', ['Pitesti (417)', 'Fagaras (415)', 'Bucharest (450)', 'Craiova (526)'], 1,
       'Lowest f.', 'Fagaras with 415 is lower than Pitesti with 417.')
K.quiz('m', 'Which statement is true?', ['Admissible implies consistent', 'Consistent implies admissible', 'They are the same', 'Neither implies the other'], 1,
       'Induction on the path.', 'Consistency gives admissibility, but an admissible h may be inconsistent.')
K.quiz('m', 'With a consistent heuristic, f along any path is', ['Decreasing', 'Non decreasing', 'Random', 'Constant'], 1,
       'f(n2) ≥ f(n1).', 'The step cost always covers the drop in h.')
K.quiz('h', 'A* with h(n) = 0 for every n behaves like', ['Greedy', 'BFS', 'Uniform cost search', 'DFS'], 2,
       'f = g.', 'Ordering by g alone is UCS.')
K.quiz('h', 'Weighted A* with w = 2 and an admissible h returns a cost at most', ['C*', '2 C*', 'C* + 2', 'C* ⁄ 2'], 1,
       'Bounded suboptimality.', 'cost ≤ w C*.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: h is admissible but not consistent. Graph search A* that never reopens closed states', ['Is always optimal', 'May return a suboptimal path', 'Never terminates', 'Becomes greedy'], 1,
       'The S, A, B, G example.', 'B is closed with g = 4 before the cheaper g = 2 path is found, and the result costs 7 instead of 5.')
K.quiz('x', 'In the style of a Stanford CS221 exam: h1 and h2 are both consistent. Which of these is guaranteed to be consistent?', ['h1 + h2', 'max(h1, h2)', '2 h1', 'h1 × h2'], 1,
       'Check the triangle inequality.', 'max keeps h(n1) ≤ C + h(n2) for both, so it holds for the max. Sums and multiples can overestimate.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A* on Romania: f(Sibiu) after expanding Arad. g = 140 and h = 253.', '393', 'f = g + h.',
       ['g = 140.', 'h = 253.', eq('f = 393')], check=393)
K.calc('e', 'f(Rimnicu Vilcea) with g = 140 + 80 and h = 193.', '413', 'Add.',
       ['g = 220.', '220 + 193.', eq('413')], check=413)
K.calc('e', 'f(Fagaras) with g = 140 + 99 and h = 176.', '415', 'Add.',
       ['g = 239.', '239 + 176.', eq('415')], check=415)
K.calc('m', 'f(Pitesti) when reached through Rimnicu Vilcea: g = 140 + 80 + 97 and h = 100.', '417', 'Add.',
       ['g = 317.', '317 + 100.', eq('417')], check=417)
K.calc('m', 'Is h(Sibiu) = 253 consistent with h(Rimnicu Vilcea) = 193 and road 80? Give the slack C + h(RV) − h(Sibiu).', '20', 'It must be ≥ 0.',
       ['C + h(RV) = 80 + 193 = 273.', '273 − 253 = 20.', eq('slack 20 ≥ 0, so this edge is consistent')], check=80 + 193 - 253)
K.calc('m', 'How much more does greedy pay than A* on the slide 58 trap?', '80', '110 − 30.',
       ['Greedy: 100 + 10 = 110.', 'A*: 10 + 10 + 10 = 30.', eq('80')], check=80)
K.calc('m', 'Weighted A* with w = 1.5 on a problem with C* = 200. Largest cost it may return?', '300', 'w × C*.',
       ['Bound: cost ≤ w C*.', '1.5 × 200.', eq('300')], check=300)
K.calc('h', 'A* generates N = 14 nodes for a solution at depth 3. Find b* from 15 = 1 + b* + b*² + b*³.', '2', 'Try whole numbers.',
       ['b* = 2: 1 + 2 + 4 + 8 = 15.', 'That matches N + 1 = 15.', eq('b* = 2')], check=2)
K.calc('h', 'In the inconsistent example (S-A 1, A-B 1, S-B 4, B-G 3), what cost does graph A* without reopening return?', '7', 'B is closed with g = 4.',
       ['B is expanded first with g = 4 (f = 4), before A (f = 5).', 'G gets g = 4 + 3 = 7.', eq('7, against the optimal 5')], check=7)
K.calc('x', 'In the style of an MIT 6.034 problem: a path visits n0, n1, n2 with h = 10, 8, 2 and step costs 3 (n0 to n1) and 5 (n1 to n2). With pathmax, f(child) = max(f(parent), g(child) + h(child)). What is f(n2)?', '11', 'Compute f one state at a time.',
       ['f(n0) = 0 + 10 = 10. g(n1) = 3, so f(n1) = max(10, 3 + 8) = 11.', 'g(n2) = 3 + 5 = 8, so g(n2) + h(n2) = 10.', eq('f(n2) = max(11, 10) = 11')], check=11)

# ---------------------------------------------------------------- assignments
K.assign('astar', 'm', 'Write A* search',
         '<p>Write <code>astar(edges, h, start, goal)</code>. edges is a list of [a, b, cost] roads that can be driven both ways, h a dict of heuristic values. Return [cost, path] for an optimal path, or None.</p>',
         '''
def astar(edges, h, start, goal):
    # your code here
    pass
''', [("astar([['S', 'A', 1], ['S', 'B', 4], ['A', 'B', 2], ['A', 'C', 5], ['B', 'C', 1], ['C', 'G', 3]], {'S': 6, 'A': 5, 'B': 3, 'C': 2, 'G': 0}, 'S', 'G')", [7, ['S', 'A', 'B', 'C', 'G']]),
      ("astar([['S', 'n1', 10], ['n1', 'n2', 10], ['n2', 'Goal', 10], ['S', 'n3', 100], ['n3', 'Goal', 10]], {'S': 30, 'n1': 20, 'n2': 10, 'n3': 10, 'Goal': 0}, 'S', 'Goal')", [30, ['S', 'n1', 'n2', 'Goal']]),
      ("astar([['A', 'B', 1]], {'A': 0, 'B': 0, 'C': 0}, 'A', 'C')", None)],
         '''
def astar(edges, h, start, goal):
    frontier = [(h[start], 0, [start])]
    best_g = {start: 0}
    while len(frontier) > 0:
        frontier.sort()
        f, g, path = frontier.pop(0)
        node = path[-1]
        if node == goal:
            return [g, path]
        for a, b, cost in edges:
            if node == a or node == b:
                nxt = b if node == a else a
                new_g = g + cost
                if nxt not in best_g or new_g < best_g[nxt]:
                    best_g[nxt] = new_g
                    frontier.append((new_g + h[nxt], new_g, path + [nxt]))
    return None
''', 'Keep (f, g, path) triples, sort them, and only add a child if its new g is lower than any g seen for it.', '<p>The second test is the slide 58 trap: A* pays 30, greedy would pay 110.</p>')
K.assign('consistent', 'e', 'Check a heuristic for consistency',
         '<p>Write <code>is_consistent(edges, h)</code>. edges is a list of [a, b, cost] two way roads. Return True if h(a) ≤ cost + h(b) and h(b) ≤ cost + h(a) for every road, else False.</p>',
         '''
def is_consistent(edges, h):
    # your code here
    pass
''', [("is_consistent([['S', 'A', 1], ['A', 'B', 1], ['S', 'B', 4], ['B', 'G', 3]], {'S': 0, 'A': 4, 'B': 0, 'G': 0})", False),
      ("is_consistent([['Sibiu', 'RV', 80], ['RV', 'Pitesti', 97], ['Pitesti', 'Bucharest', 101]], {'Sibiu': 253, 'RV': 193, 'Pitesti': 100, 'Bucharest': 0})", True),
      ("is_consistent([], {})", True)],
         '''
def is_consistent(edges, h):
    for a, b, cost in edges:
        if h[a] > cost + h[b]:
            return False
        if h[b] > cost + h[a]:
            return False
    return True
''', 'Test the triangle inequality in both directions for each road.', '<p>The first test is the inconsistent example of the lesson: h(A) = 4 &gt; 1 + h(B) = 1.</p>')

K.must('Greedy best first', 'Order by h. Not optimal (Romania 450, slide 58 trap 110). Can loop in tree search.')
K.must('A*', 'Order by f = g + h. Romania: Arad 366, Sibiu 393, RV 413, Fagaras 415, Pitesti 417, Bucharest 418.')
K.must('Admissible', 'h(n) ≤ h*(n). Makes A* tree search optimal.')
K.must('Consistent', 'h(n1) ≤ C(n1, a, n2) + h(n2). f never decreases, graph search optimal, implies admissible.')
K.must('Optimally efficient', 'A* expands every node with f &lt; C* and none with f &gt; C*. No optimal method with the same h does better.')
K.must('Weighted A*', 'f = g + w h, cost ≤ w C*.')

T = K.topic(
    slug='greedy-astar', topic='greedy-astar', step=(3, 'Informed search', 'cai-informed', 'Search with a hint of where the goal is: greedy best first, A*, heuristic design, memory bounded and AND OR search.', 'College'),
    title='Greedy best first and A* search', short='Greedy and A*', badge='3.1', minutes=55,
    lead='Use a heuristic h(n), a guess of the cost still to go, to point the search at the goal. Greedy best first trusts h alone and can be fooled. A* adds the cost already paid and finds the cheapest path when h never overestimates.',
    desc='Heuristic functions, greedy best first with the slide 58 trap and the Iasi loop, A* with f = g + h and its Romania trace, admissibility and consistency with proofs, optimality and optimal efficiency, inconsistent heuristics, weighted A* and the effective branching factor.',
    summary='Greedy best first, A*, admissible and consistent heuristics, why A* is optimal, and weighted A*.',
    keywords=['A*', 'A star', 'greedy best first', 'heuristic', 'admissible', 'consistent', 'weighted A*'],
    recap='<p>Greedy uses h and is fast but not optimal. A* uses g + h and is optimal with an admissible (tree) or consistent (graph) h.</p>',
    nb={'astar': 'A* on the Romania map', 'inconsistent': 'An inconsistent heuristic that breaks graph search A*'})
