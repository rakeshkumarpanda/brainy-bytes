# Chapter 11.2: exam revision for Core AI. One place to revise the whole section, organised by the kind of exam:
# school and first year questions, university semester and IIT course exams, GATE and NPTEL style papers, and proofs in
# the style of MIT, Berkeley, Stanford, CMU and IISc. Every question is an original practice question written in the
# style of that tier, not a copy of a past paper. Every number was checked with Python before it was written down.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import src

K = Kit()
STEP11 = (11, 'Challenge and revision', 'cai-review', 'Bring it all together: the hardest exam style problems across Core AI, then a revision guide from school level to top universities.', 'All levels')

K.code('drill', r'''
# Exam drill: Bayes rule for a test result. Type the prior, the hit rate and the false alarm rate.
prior, hit, false_alarm = [float(x) for x in input("prior, P(+ | ill), P(+ | healthy): ").split()]
p_pos = hit * prior + false_alarm * (1 - prior)          # total probability
print("P(+)          =", round(p_pos, 4))
print("P(ill | +)    =", round(hit * prior / p_pos, 4))
p_neg = 1 - p_pos
print("P(ill | -)    =", round((1 - hit) * prior / p_neg, 4))
''', stdin='0.01 0.9 0.1\n')

K.code('ucsastar', r'''
# Exam drill: uniform cost search and A* by hand on one small graph. The frontier is printed before each expansion.
import heapq
edges = {'S': [('A', 1), ('B', 5)], 'A': [('B', 2), ('G', 6)], 'B': [('G', 1)], 'G': []}
h = {'S': 3, 'A': 3, 'B': 1, 'G': 0}

def search(use_h):
    frontier = [(h['S'] if use_h else 0, 0, 'S', 'S')]
    done = set()
    while frontier:
        print("  frontier:", sorted((f, n) for f, g, n, p in frontier))
        f, g, node, path = heapq.heappop(frontier)
        if node in done:
            continue
        if node == 'G':
            return path, g
        done.add(node)
        for nxt, cost in edges[node]:
            if nxt not in done:
                heapq.heappush(frontier, (g + cost + (h[nxt] if use_h else 0), g + cost, nxt, path + nxt))

print("UCS:", search(False))
print("A*: ", search(True))
''')

K.lesson('map', 'How Core AI is examined', f'''
<h3>The week before</h3>
<p>It is Monday, the exam is on Friday. On the desk there are 32 chapters. There are two ways of spending this week. One can begin at the front and read everything once more. By Wednesday one is at chapter 9, and everything feels familiar. Or one can take a question, put the book away and try to answer it. This feels terrible. And it works much better.</p>
<p>The difference is that recognising and being able to do something are not the same. You recognise the face of your neighbour&rsquo;s cousin at once. But could you draw it? Exams do not ask whether you recognise something. They ask you to draw it.</p>
{src('Original practice questions written in the style of each exam tier. None is copied from a real past paper. The topics follow AIMA 3rd ed. chapters 3 to 21, the uploaded slides on search, CSPs and games, and the AI part of the GATE Data Science and AI syllabus (search, logic, and reasoning under uncertainty with conditional independence, variable elimination and sampling). Every number was checked with Python.')}
<p>This chapter teaches nothing new. It shows the four forms that questions take, from school to research universities, with worked answers. Always cover the answer and try it first.</p>
{table(['Tier', 'Typical format', 'What earns the marks', 'Where to practise'], [
    ['School and first year', 'Short answers, small trees, simple chances', 'A clear definition with an example, careful counting', 'Lesson 2'],
    ['University semester and IIT course exams', 'Run an algorithm by hand on a small graph, net or MDP', 'The frontier or table after every step, the answer stated with its meaning', 'Lesson 3'],
    ['GATE and NPTEL style papers', 'Multiple choice, multiple select and numerical answer type', 'Speed, quick checks that rule out options, exact rounding', 'Lesson 4'],
    ['MIT, Berkeley, Stanford, CMU and IISc style', 'Proofs, derivations and critique of a method', 'Conditions named, a complete argument, when it breaks', 'Lesson 5']])}
<p>Look for the row that fits your exam, and do that lesson first. After that do the one above it. The one above always contains the basics of your own.</p>
<h3>The fifteen ideas examined most often</h3>
<p>Go through the list and be honest. Next to each line write one of three signs: I could explain it to somebody now. I would have to look it up. I have no idea. Then begin with the middle group. That is where an hour of work brings in the most.</p>
<ul><li>What an agent is and the types of environment, known as PEAS (chapter 1.1)</li><li>The five parts of a search problem, and the four questions one asks of every search (chapter 1.2)</li><li>BFS, UCS, DFS and IDS: do they find something, do they find the best, how much time, how much memory (chapters 2.1 and 2.2)</li><li>A* with admissible and consistent estimates, dominance and relaxed problems (chapters 3.1 and 3.2)</li><li>Hill climbing, simulated annealing and genetic algorithms (chapters 4.1 and 4.2)</li><li>Setting up a CSP, AC-3, backtracking with MRV, degree and LCV, forward checking (chapters 5.1 and 5.2)</li><li>Minimax, alpha-beta with its best case, expectimax (chapters 6.1 to 6.3)</li><li>Entailment, truth tables, CNF and resolution (chapters 7.1 and 7.2)</li><li>From English to first order logic, unification, forward and backward chaining (chapters 7.3 and 7.4)</li><li>STRIPS actions, planning forwards and backwards, partial orders and threats (chapters 8.1 to 8.3)</li><li>Bayes&rsquo; rule, leaving things out, bringing them to 1 (chapter 9.1)</li><li>Bayesian networks, counting their numbers, and d-separation (chapter 9.2)</li><li>Enumeration, variable elimination and sampling (chapter 9.3)</li><li>MDPs, the Bellman equation, value and policy iteration (chapter 10.1)</li><li>TD, Q-learning, SARSA and exploration (chapters 10.2 to 10.4)</li></ul>
''', kw=['exam pattern', 'revision', 'school', 'university exam', 'IIT', 'NPTEL', 'GATE', 'GATE DA', 'MIT', 'Berkeley', 'Stanford'])

K.lesson('school', 'Tier 1: school and first year', f'''
<h3>Tier 1: school and first year</h3>
<p>Here one wants to see whether you can describe something in clear words and count carefully. Nobody expects long formulas. The most common mistake is to write too little: a definition without an example, a number without the way to it.</p>
{fxs(
    fx('Rows of a truth table', '2ⁿ', 'n symbols, each true or false.', key=True),
    fx('Nodes at depth d', 'bᵈ', 'Each node has b children.', key=True),
    fx('Chance of an event', 'P(A) = favourable cases ÷ all equally likely cases', 'Only when every case is equally likely.'))}
<p>Three small formulas are enough for this tier. Doubling with each symbol, multiplying with each level, counting the favourable cases.</p>
<h3>Question 1: describe a robot vacuum cleaner with PEAS</h3>
<p>Go through the four letters like a form. What is counted, where does it take place, what can it do with, what does it notice with.</p>
{steps('Question 1. Give the PEAS description of a robot vacuum cleaner.', [
    'Performance measure: how clean the floor is, the time taken and the power used.',
    'Environment: the rooms, the dirt, the furniture and the people.',
    'Actuators: wheels, brushes and the suction motor. Sensors: a dirt sensor, bump sensors and a camera.',
    'The environment is partially observable, stochastic and dynamic (chapter 1.1).'])}
<p>The last line is what separates a good answer from a sufficient one. After the form say what kind of environment it is, and why.</p>
<h3>Question 2: in which order</h3>
<p>A is at the top, below it B and C. B has the children D and E, C has the child F. In which order do breadth-first and depth-first search visit them, left child first?</p>
{steps('Question 2. A tree has root A with children B and C. B has children D and E. C has child F. List the order in which BFS and DFS visit the nodes (left child first).', [
    'BFS goes level by level: A, then B and C, then D, E and F.',
    'DFS goes as deep as it can first: A, B, D, then back up to E, then C and F.',
    'BFS: A B C D E F. DFS: A B D E C F.'])}
<p>Imagine water and a mouse. Water fills a house floor by floor, that is BFS. The mouse runs into one hole until it does not go any further, then back to the last branch, that is DFS.</p>
<h3>Question 3: two dice, sum 7</h3>
{steps('Question 3. Two fair dice are thrown. What is the chance the total is 7?', [
    'There are 6 × 6 = 36 equally likely pairs.',
    'The pairs that give 7 are (1, 6), (2, 5), (3, 4), (4, 3), (5, 2) and (6, 1). That is 6 pairs.',
    eq('P = 6 ÷ 36 = 1 ÷ 6 ≈ 0.167')])}
<p>(1, 6) and (6, 1) are two pairs. If you think of a red and a blue one, it is clear. Whoever counts only three loses the whole question because of it.</p>
<h3>Question 4: which move</h3>
<p>MAX begins. After move 1 MIN may choose between 3 and 5. After move 2 between 2 and 9.</p>
{steps('Question 4. MAX moves first. Move 1 lets MIN choose 3 or 5. Move 2 lets MIN choose 2 or 9. Which move should MAX play?', [
    'MIN picks the smaller value: move 1 is worth min(3, 5) = 3, move 2 is worth min(2, 9) = 2.',
    'MAX picks the larger: max(3, 2) = 3.',
    'MAX plays move 1. The 9 looks tempting, but MIN would never allow it.'])}
<p>The 9 is there to tempt you. Write next to each move what MIN will take, and only then look for the biggest one.</p>
{viz('gametree', mode='minimax', pat='mm2', b=2, leaves='3 5 2 9')}
<h3>Question 5: rows of a truth table for P, Q, R and S</h3>
{steps('Question 5. How many rows does a truth table for P, Q, R and S need?', [
    'Each symbol can be true or false.',
    '2 × 2 × 2 × 2.',
    eq('2⁴ = 16 rows')])}
''', kw=['PEAS', 'BFS order', 'DFS order', 'dice probability', 'minimax by hand', 'truth table rows', 'short answer'])

K.lesson('semester', 'Tier 2: university semester and IIT course exams', f'''
<h3>Tier 2: university semester and IIT course exams</h3>
<p>Here somebody gives you a small map, a tree, a network, and you have to be the machine. The marks are not given for the end but for the lines in between. After each step write down what is on the list now. If you make a mistake in the third step and the rest is right, you still get most of the marks, but only if one can see it.</p>
<h3>Question 6: UCS and A* on the same map</h3>
<p>S to A costs 1, S to B costs 5, A to B costs 2, A to G costs 6, B to G costs 1. The estimates are h(S) = 3, h(A) = 3, h(B) = 1, h(G) = 0. Run both and give way and cost.</p>
{steps('Model answer', [
    'UCS frontier (g values): S 0. Expand S: A 1, B 5. Expand A: B 3 (a cheaper way in), G 7. Expand B (3): G 4.',
    'UCS takes G out with cost 4. Path S, A, B, G.',
    'A* frontier (f = g + h): S 3. Expand S: A 4, B 6. Expand A: B 3 + 1 = 4, G 7. Expand B: G 4 + 0 = 4.',
    'A* also finds S, A, B, G with cost 4. Here h is consistent, so A* graph search is safe.',
    eq('both return S, A, B, G with cost 4')])}
{code('ucsastar')}
<p>Compare your paper with the output, line by line. In the second line G is already on the list, with 7. One is not finished then. One is finished when G is at the very front and is taken out. That is the most frequent mistake in this kind of question: to cheer as soon as one sees the goal.</p>
<h3>Question 7: alpha-beta</h3>
<p>The leaves are 2 3 5 9 0 1 7 5, at the top MAX, below MIN, below MAX. What is the value, and what is cut off?</p>
{steps('Leaves 2 3 5 9 0 1 7 5 under MAX, MIN, MAX. Find the root value and the pruned parts.', [
    'The first MAX node is max(2, 3) = 3, so the MIN node above it has β = 3.',
    'The next MAX node reads 5, which is at least β = 3. MIN will never let play reach it, so the 9 is pruned.',
    'The left MIN node is 3, so the root has α = 3. On the right, the first MAX node is max(0, 1) = 1, so that MIN node is at most 1.',
    'That is below α = 3, so the whole last MAX node (7 and 5) is pruned.',
    eq('root = 3, the same as plain minimax')])}
<p>Write α and β next to each node, and cross them out when they change. Do not erase anything. The examiner wants to see how they got there.</p>
{viz('gametree', mode='ab', pat='mm3', b=2, leaves='2 3 5 9 0 1 7 5')}
<h3>Question 8: Bayes with a sum at the bottom</h3>
<p>It rains on 20 per cent of the days. After rain the grass is wet in 90 per cent of the cases, without rain in 10. The grass is wet. How probable is it that it rained?</p>
{steps('It rains on 20 percent of days. The grass is wet on 90 percent of rainy days and on 10 percent of dry days. The grass is wet. P(rain | wet)?', [
    'P(wet) = 0.9 × 0.2 + 0.1 × 0.8 = 0.18 + 0.08 = 0.26.',
    'P(rain | wet) = P(wet | rain) P(rain) ÷ P(wet) = 0.18 ÷ 0.26.',
    eq('≈ 0.692')])}
<p>First calculate the lower part of the fraction, that is all the ways in which grass gets wet. Then the upper part is one of these ways, and you have it already.</p>
{code('drill')}
<p>With this program you can check your own answers. Type in three numbers. It also gives you the case with a negative test, which is often asked for as part b.</p>
<h3>Question 9: one round of value iteration</h3>
<p>The racing car from chapter 10.1, discount 0.9, everything begins at 0. What do the values look like after the first round?</p>
{steps('The racing car MDP of chapter 10.1, γ = 0.9, starting from V = 0. Find V₁(cool) and V₁(warm).', [
    'Cool: slow gives 1. Fast gives 0.5 × 2 + 0.5 × 2 = 2. So V₁(cool) = 2.',
    'Warm: slow gives 1. Fast gives −10. So V₁(warm) = 1.',
    'The next sweep gives V₂(cool) = 3.35 and V₂(warm) = 2.35, and the values reach 15.5 and 14.5.',
    eq('V₁ = (2, 1)')])}
<p>In the first round the old values are 0, so only the immediate reward counts. That makes it easy. If the second round is asked for, take care that you use the old values for both states, not the one that you have just calculated.</p>
{viz('gridmdp', alg='vi')}
<p>The animation does the same thing on the board with the robot, round by round.</p>
<h3>Question 10: bring A ⇔ (B ∨ C) into CNF</h3>
{steps('Convert A ⇔ (B ∨ C) to conjunctive normal form.', [
    'Replace ⇔ by two implications: (A ⇒ B ∨ C) ∧ (B ∨ C ⇒ A).',
    'Replace each ⇒: (¬A ∨ B ∨ C) ∧ (¬(B ∨ C) ∨ A).',
    'Push ¬ inwards with De Morgan: ¬(B ∨ C) is ¬B ∧ ¬C. Then distribute ∨ over ∧.',
    eq('(¬A ∨ B ∨ C) ∧ (¬B ∨ A) ∧ (¬C ∨ A)')])}
<p>Always the same four moves: double arrow, single arrow, push the &ldquo;not&rdquo; inside, multiply out. At the end there are three clauses. You can check it with a trick: in each world in which A is true and both B and C are false, one clause has to be broken. It is the first.</p>
''', kw=['UCS by hand', 'A* by hand', 'frontier table', 'alpha beta by hand', 'Bayes rule', 'value iteration sweep', 'CNF conversion'])

K.lesson('mcq', 'Tier 3: GATE and NPTEL style papers', f'''
<h3>Tier 3: GATE and NPTEL style papers</h3>
<p>Here there are no marks for the way, and a wrong cross often costs something. So the way of working is different. Do not begin to calculate straight away. First try to rule out options.</p>
{table(['Quick check', 'Use it to'], [
    ['BFS and IDS are optimal only when every step costs the same', 'Reject "BFS is optimal" for unequal costs'],
    ['DFS is not complete on infinite or cyclic spaces without a check', 'Reject "DFS always finds a solution"'],
    ['The max of admissible heuristics is admissible, the sum usually is not', 'Settle multiple select questions on heuristics'],
    ['Alpha beta never changes the root value', 'Reject options where pruning gives a new answer'],
    ['A node is independent of its non descendants given its parents', 'Read independence straight off a net'],
    ['P(A ∨ B) = P(A) + P(B) − P(A ∧ B)', 'Avoid adding overlapping cases twice'],
    ['Rejection sampling keeps about N × P(e) samples', 'Spot why it fails for rare evidence'],
    ['Q-learning is off policy, SARSA is on policy', 'Answer the cliff walking question in one line']])}
<p>Each line in this table is a sentence with which one can throw out an option in five seconds. &ldquo;BFS always finds the cheapest way.&rdquo; Only if all the steps cost the same. Out. &ldquo;DFS always finds a solution.&rdquo; Not if there is a circle. Out. Often only two are left after that, and then calculating is worth it.</p>
<h3>Question 11: how many nodes</h3>
<p>BFS with two children each, the goal at depth 3. How many nodes are generated, without the root?</p>
{steps('Question 11 (numerical answer). BFS with b = 2 and the goal at depth 3. How many nodes are generated, not counting the root?', [
    'Depth 1 has 2, depth 2 has 4, depth 3 has 8.',
    '2 + 4 + 8.',
    eq('14')])}
<p>Read whether the root counts. &ldquo;Without the root&rdquo; 14, with it 15. It is one of the most annoying ways of losing a mark.</p>
<h3>Question 12: which estimates are admissible (several can be right)</h3>
<p>For the sliding puzzle: (a) the number of tiles in the wrong place, (b) the Manhattan distance, (c) the bigger of the two, (d) the sum of the two.</p>
{steps('Question 12 (multiple select). For the 8 puzzle, which are admissible? (a) misplaced tiles h₁ (b) Manhattan distance h₂ (c) max(h₁, h₂) (d) h₁ + h₂', [
    'h₁ and h₂ are both exact costs of relaxed problems, so they never overestimate. (a) and (b) are true.',
    'The max of two admissible values is still below the true cost. (c) is true.',
    'The sum can overestimate: one tile one step away counts 1 in each, giving 2 when the true cost is 1. (d) is false.',
    eq('answer: a, b, c')])}
<p>If two people both guess too low, the higher of the two guesses is also too low or right. But if you add them together, you may end up above it.</p>
<h3>Question 13: A or B</h3>
<p>P(A) = 0.5, P(B) = 0.4, both together 0.2. How probable is at least one?</p>
{steps('Question 13 (numerical answer). P(A) = 0.5, P(B) = 0.4, P(A ∧ B) = 0.2. P(A ∨ B)?', [
    'P(A ∨ B) = P(A) + P(B) − P(A ∧ B).',
    '0.5 + 0.4 − 0.2.',
    eq('0.7')])}
<h3>Question 14: how many samples are left</h3>
<p>What has been observed has the probability 0.01. How many of 1,000 rejection samples does one keep?</p>
{steps('Question 14 (numerical answer). The evidence has probability 0.01. About how many of 1,000 rejection samples are kept?', [
    'Each sample agrees with the evidence with chance 0.01.',
    '1,000 × 0.01.',
    eq('about 10. Likelihood weighting keeps all 1,000 and weights them instead')])}
<h3>Question 15: does &ldquo;for all&rdquo; lead to &ldquo;there is&rdquo;</h3>
{steps('Question 15 (multiple choice). In standard first order logic, is ∀x P(x) ⇒ ∃x P(x) valid?', [
    'Standard semantics needs at least one object in every model.',
    'If P holds for every object, it holds for that object, so some x has P(x).',
    eq('valid. It would fail only if empty domains were allowed')])}
<p>This is a question about something small print. In a world without any things &ldquo;all unicorns are pink&rdquo; is true and &ldquo;there is a pink unicorn&rdquo; is false. Standard logic forbids empty worlds, and that is the reason why the answer is yes.</p>
{note('Round only at the very end. A numerical answer type key often has a narrow range such as 0.69 to 0.70.', 'exam')}
''', kw=['MCQ', 'MSQ', 'numerical answer type', 'GATE', 'GATE DA', 'NPTEL', 'quick checks', 'admissible heuristics', 'rejection sampling'])

K.lesson('derive', 'Tier 4: proofs, derivations and critique', f'''
<h3>Tier 4: proofs, derivations and critique</h3>
<p>In exams at MIT, Berkeley, Stanford, CMU or IISc a clean argument counts for more than a number. State the conditions, prove the claim, and say when it breaks. Chapter 11.1 has five more proofs of this kind.</p>
<h3>Question 16: the bigger of two consistent estimates is consistent</h3>
{steps('Model answer', [
    'Take an edge from n to n′ with cost c. For each i, hᵢ(n) ≤ c + hᵢ(n′) ≤ c + h(n′), since h(n′) is at least hᵢ(n′).',
    'So both h₁(n) and h₂(n) are at most c + h(n′). Their max, h(n), is too.',
    'At the goal both are 0, so h(goal) = 0. So h is consistent, and it dominates each hᵢ, so A* expands no more nodes with it.'])}
<p>The trick is to replace the right side by something bigger. If something holds for each of the two, it also holds for the bigger one.</p>
<h3>Question 17: two causes without a common trace are independent</h3>
<p>Show that the two parents of a collider are independent if one has observed nothing.</p>
{steps('Model answer', [
    'In the net B, E, A with A having parents B and E: P(b, e) = Σ over a of P(b) P(e) P(a | b, e).',
    'P(b) P(e) does not depend on a, so it comes out of the sum: P(b) P(e) Σ over a of P(a | b, e).',
    'The sum of a conditional distribution over its values is 1.',
    eq('P(b, e) = P(b) P(e), so B ⫫ E')])}
<p>The whole proof hangs on a single small observation: that the sum over all the values of a thing is 1, whatever the parents are doing. As soon as one knows A, one may no longer sum over it, and the proof collapses. This is explaining away, seen from the other side.</p>
<h3>Question 18: the value of a fixed policy in one line</h3>
{steps('Model answer', [
    'For a fixed policy π, the Bellman equation is linear: V(s) = R(s) + γ Σ P(s′ | s, π(s)) V(s′).',
    'In matrix form V = R + γ P_π V, so (I − γ P_π) V = R.',
    'For γ &lt; 1 the matrix I − γ P_π can be inverted, because every eigenvalue of P_π has size at most 1.',
    eq('V^π = (I − γ P_π)⁻¹ R, which policy iteration uses for exact evaluation')])}
<p>If the arrows are fixed, there is no &ldquo;best of all&rdquo; in the equation any more. Then it is an ordinary system of equations, and those can be solved in one go.</p>
<h3>Question 19: UCS finds the cheapest way</h3>
<p>Every step costs at least some ε greater than 0. Show that UCS is optimal.</p>
{steps('Model answer', [
    'UCS takes nodes out in order of g. Every step adds at least ε, so g grows along any path, and only finitely many nodes have g below any bound.',
    'When the goal is taken out with cost C, every node with g &lt; C has already been taken out.',
    'Any cheaper path to the goal would have a node with g &lt; C on the frontier, which would come out first. So no cheaper path exists.',
    'With zero cost steps, UCS can loop forever on a zero cost cycle. That is why the ε condition is needed for completeness.'])}
<p>And what is ε needed for? Without it there could be infinitely many steps that cost nothing or less and less. Then UCS would run along such a path for ever. Examiners like to ask this afterwards.</p>
<h3>Critique questions</h3>
<p>Here there is a claim, and you are to say what is wrong with it. &ldquo;Take greedy search, it&rsquo;s faster than A*.&rdquo; The answer has two parts. What is true about it: it often does find something quickly. What is missing: it forgets what it has already paid, so the way can be bad, and without a list of visited nodes it can run in a circle.</p>
<p>A second favourite: &ldquo;An arrow in a Bayesian network means that something is a cause.&rdquo; The network only says who becomes independent of whom. Often several different drawings say the same thing. Only if somebody has drawn it as a causal network may one read the arrow as a cause, as in chapter 9.4.</p>
<p>A good critique always has this shape: this is right, this is missing, and here is a small example in which it goes wrong.</p>
{note('In proofs, name each condition when you use it: consistency, positive step costs, definite clauses, a finite domain, γ &lt; 1. Examiners often ask what breaks when one fails.', 'exam')}
{ladder(
    '<p>At school you describe agents, follow BFS and DFS on a tree, count rows and cases, and pick a move by minimax.</p>',
    '<p>At university you run UCS, A*, alpha beta, AC-3, enumeration and value iteration by hand, writing the frontier or table after each step.</p>',
    '<p>In GATE and NPTEL papers you recognise the right fact fast, use quick checks to drop options and round only at the end.</p>',
    '<p>At research universities you prove optimality, consistency and independence results, derive closed forms such as V = (I − γP)⁻¹R, and critique methods by their conditions.</p>')}
<h3>A second example: the mountain guide&rsquo;s exam in Shimla</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Devika wants to become a mountain guide, and in Shimla there is an oral exam with three old guides behind a table. She has learned four hundred cards by heart. Rope diameters, cloud types, the weight of a tent. Her friend Arjun has only made forty cards. In return he has gone out every Saturday and got lost.</p>
<p>In the week before it they ask each other questions. &ldquo;At what gradient do avalanches start?&rdquo; &ldquo;From about thirty degrees,&rdquo; says Devika at once. &ldquo;And why don&rsquo;t they start at seventy?&rdquo; She opens her mouth and closes it again. It is not on the card. &ldquo;Because the snow doesn&rsquo;t stay lying there,&rdquo; says Arjun. &ldquo;It slides down all the time, there&rsquo;s never enough together.&rdquo; Devika writes it on the back of the card. By the evening she has put aside the four hundred cards and has begun to turn round forty of them: on the front the rule, on the back &ldquo;when not&rdquo;.</p>
<p>On the day of the exam the first guide asks: &ldquo;Fog, two clients, one has twisted an ankle. What do you do?&rdquo; Devika knows eleven cards for this. She says: &ldquo;First I&rsquo;d like to know what time it is and where we are.&rdquo; The guide looks up. &ldquo;Three o&rsquo;clock. An hour below the pass.&rdquo; &ldquo;Then we go down,&rdquo; she says, &ldquo;not back.&rdquo; &ldquo;In the book it says: in fog go back the way you came.&rdquo; &ldquo;Yes. If one can get back before dark. We can&rsquo;t.&rdquo;</p>
<p>The second guide asks her to work out how much water is needed for five people for two days. She does it aloud, step by step, and makes a mistake when multiplying. &ldquo;Go on,&rdquo; he says. The result is wrong. At the end he gives her nearly all the marks for it. &ldquo;I heard where you went wrong,&rdquo; he says. &ldquo;With the one before you I only heard a number.&rdquo;</p>
<p>The third has not said anything yet. He pushes a map across to her. &ldquo;This route was suggested to me by a young colleague. It&rsquo;s the shortest. What do you say?&rdquo; It is a trap, that is plain to see. But which one? Devika is silent for a long time. &ldquo;It is the shortest,&rdquo; she says. &ldquo;If the stream has little water. In June it hasn&rsquo;t.&rdquo; The man folds up the map.</p>
<p>Arjun passes as well. In the evening they sit on the wall by the station. &ldquo;How many of the four hundred did you need?&rdquo; he asks. Devika counts. &ldquo;Six,&rdquo; she says. &ldquo;But I didn&rsquo;t know which.&rdquo;</p>
<h3>A wrong belief: once one has read everything and nodded, one is prepared</h3>
<p>Nodding is easy, because the text does the work. Whoever puts the book away and writes down the frontier of UCS by themselves notices after two lines what is missing. This is unpleasant, and it is exactly the unpleasant part that sticks. Better forty questions answered without a book, twenty of them wrong, than four hundred read and understood.</p>
''', kw=['proof', 'max of heuristics', 'collider independence', 'policy evaluation closed form', 'UCS optimality', 'critique', 'MIT', 'Berkeley', 'Stanford', 'CMU', 'IISc'])

K.lesson('sheet', 'Formula sheet and last minute checks', f'''
<h3>The formula sheet and the last evening</h3>
{table(['Topic', 'Formula or fact'], [
    ['BFS nodes, IDS nodes', 'b + b² + … + bᵈ, &nbsp; Σ (d + 1 − i) bⁱ'],
    ['Search memory', 'BFS O(bᵈ), DFS O(bm), IDS O(bd)'],
    ['A*', 'f(n) = g(n) + h(n), optimal with admissible h (tree) or consistent h (graph)'],
    ['Consistency', 'h(n) ≤ c(n, n′) + h(n′) and h(goal) = 0'],
    ['Effective branching factor', 'N + 1 = 1 + b* + (b*)² + … + (b*)ᵈ'],
    ['Simulated annealing', 'accept a worse move with probability e^(ΔE ÷ T)'],
    ['Tree CSP', 'O(n d²)'],
    ['Alpha beta best case', 'b^⌈d ÷ 2⌉ + b^⌊d ÷ 2⌋ − 1 leaves'],
    ['Resolution', 'from A ∨ ℓ and B ∨ ¬ℓ infer A ∨ B, prove KB ⊨ α by refuting KB ∧ ¬α'],
    ['STRIPS regression', 'new goal = (goal minus add list) plus preconditions'],
    ['Bayes rule', 'P(h | e) = P(e | h) P(h) ÷ P(e), &nbsp; P(e) = Σ P(e | h) P(h)'],
    ['Bayesian network', 'P(x₁, …, xₙ) = Π P(xᵢ | parents(Xᵢ))'],
    ['Adjustment for a cause', 'P(y | do(x)) = Σ over z of P(y | x, z) P(z)'],
    ['Bellman optimality', 'V(s) = max over a of Σ P(s′ | s, a) (R + γ V(s′))'],
    ['TD and Q-learning', 'V ← V + α (r + γ V(s′) − V), &nbsp; Q ← Q + α (r + γ max Q(s′, ·) − Q)'],
    ['REINFORCE', 'θ ← θ + α (G − b) ∇ log π(a | s)']])}
<p>On the last evening do not learn anything new. Go through the sheet with a pencil, and next to every line say one sentence about when it holds. If you cannot think of a sentence for one, that is your last piece of homework.</p>
<h3>Ten mistakes that cost marks</h3>
<p>Each of these mistakes has been made by people who had understood the subject. They were in a hurry. Read them slowly, and for each imagine how it happens.</p>
<ul><li>One tests for the goal when it is put on the list in UCS or A*. Then one may return a way that is too expensive. Test when taking it out.</li><li>One calls an admissible estimate safe for graph search. It has to be consistent, or closed nodes have to be allowed to be opened again.</li><li>One adds two admissible estimates and calls the sum admissible. The bigger of the two is, the sum usually is not.</li><li>In AC-3 one forgets to put the neighbours back on the list after something has been crossed out.</li><li>One confuses α and β. α is what MAX is already sure of, β is what MIN is already sure of. One cuts only when the two meet.</li><li>One uses forward chaining although there is a real &ldquo;or&rdquo; in the sentences.</li><li>One makes x equal to F(x). That is not possible, x would have to contain itself.</li><li>One forgets in Bayes&rsquo; rule how frequent the thing is at all.</li><li>One calls a collider open although nothing is known, or closed although one of its descendants is known.</li><li>One uses &ldquo;the biggest&rdquo; in SARSA, or in Q-learning the action that is really taken next. It is the other way round.</li></ul>
<p>Then close the book and go to bed. That is not a phrase. Somebody who has slept finds the 9 that is there to tempt them suspicious. Somebody who is tired takes it.</p>
''', kw=['formula sheet', 'common mistakes', 'last minute revision', 'A*', 'Bayes rule', 'Bellman', 'Q-learning'])

# ---------------------------------------------------------------- mock quiz
K.quiz('e', 'In PEAS, the S stands for', ['Search', 'Sensors', 'States', 'Strategy'], 1,
       'What the agent perceives with.', 'Performance, Environment, Actuators, Sensors.')
K.quiz('e', 'Which search uses a queue in first in, first out order?', ['DFS', 'BFS', 'A*', 'Hill climbing'], 1,
       'Level by level.', 'BFS takes the oldest node first.')
K.quiz('e', 'Two fair dice: the chance the total is 7 is', ['1/12', '1/6', '1/36', '7/36'], 1,
       'Count pairs.', '6 of 36 pairs.')
K.quiz('m', 'A* graph search is optimal if the heuristic is', ['admissible only', 'consistent', 'zero at the start', 'larger than the true cost'], 1,
       'Graph search closes nodes.', 'Consistency makes f non decreasing, so a node is closed with its best g.')
K.quiz('m', 'The sum of two admissible heuristics is', ['always admissible', 'not admissible in general', 'always consistent', 'always 0'], 1,
       'Question 12.', 'The max is admissible, the sum can overestimate.')
K.quiz('m', 'P(A) = 0.5, P(B) = 0.4, P(A ∧ B) = 0.2. P(A ∨ B) is', ['0.9', '0.7', '0.2', '0.5'], 1,
       'Subtract the overlap.', '0.5 + 0.4 − 0.2 = 0.7.')
K.quiz('m', 'A ⇔ B in CNF is', ['(A ∨ B) ∧ (¬A ∨ ¬B)', '(¬A ∨ B) ∧ (¬B ∨ A)', 'A ∧ B', '¬A ∨ ¬B'], 1,
       'Two implications.', 'A ⇒ B and B ⇒ A.')
K.quiz('h', 'Which update uses the action actually taken in the next state?', ['Q-learning', 'SARSA', 'value iteration', 'REINFORCE'], 1,
       'On policy.', 'SARSA uses Q(s′, a′) for the a′ it really takes.')
K.quiz('h', 'Rejection sampling with evidence of probability 0.001 keeps about how many of 10,000 samples?', ['1', '10', '100', '1,000'], 1,
       'N × P(e).', '10,000 × 0.001 = 10.')
K.quiz('h', 'UCS can fail to be complete when', ['all costs are 1', 'there are zero cost cycles', 'the graph is a tree', 'h = 0'], 1,
       'Question 19.', 'It can loop forever along a zero cost cycle.')
K.quiz('x', 'For a fixed policy with γ &lt; 1, the exact values are', ['V = R', 'V = (I − γ P_π)⁻¹ R', 'V = γ P_π R', 'V = max R'], 1,
       'Question 18.', 'The Bellman equation for a fixed policy is linear.')
K.quiz('x', 'If h₁ and h₂ are consistent, then max(h₁, h₂) is', ['admissible but not consistent', 'consistent and dominates both', 'neither', 'equal to h₁ + h₂'], 1,
       'Question 16.', 'Each hᵢ(n) ≤ c + h(n′), so the max is too.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Rows in a truth table for 4 symbols?', '16', '2ⁿ.',
       ['Each symbol has 2 values.', '2 × 2 × 2 × 2.', eq('16')], check=16)
K.calc('e', 'Chance two fair dice total 7? Three decimals.', '0.167', '6 ÷ 36.',
       ['36 pairs.', '6 give 7.', eq('≈ 0.167')], check=6 / 36, tol=0.0005)
K.calc('e', 'Minimax value: MIN choices (3, 5) under move 1 and (2, 9) under move 2?', '3', 'max of mins.',
       ['min(3, 5) = 3.', 'min(2, 9) = 2.', eq('max(3, 2) = 3')], check=3)
K.calc('m', 'UCS cost to G in question 6?', '4', 'S, A, B, G.',
       ['S to A: 1.', 'A to B: 2, total 3.', eq('B to G: 1, total 4')], check=4)
K.calc('m', 'P(rain | wet) with P(rain) = 0.2, P(wet | rain) = 0.9, P(wet | dry) = 0.1? Three decimals.', '0.692', '0.18 ÷ 0.26.',
       ['P(wet) = 0.18 + 0.08 = 0.26.', '0.18 ÷ 0.26.', eq('≈ 0.692')], check=0.18 / 0.26, tol=0.0005)
K.calc('m', 'Racing car MDP, γ = 0.9: V₁(cool) after one sweep from 0?', '2', 'Best one step reward.',
       ['Slow gives 1.', 'Fast gives 2.', eq('V₁(cool) = 2')], check=2)
K.calc('m', 'BFS nodes generated with b = 2, goal depth 3, root not counted?', '14', '2 + 4 + 8.',
       ['Depth 1: 2.', 'Depth 2: 4, depth 3: 8.', eq('14')], check=14)
K.calc('m', 'P(A ∨ B) with P(A) = 0.5, P(B) = 0.4, P(A ∧ B) = 0.2?', '0.7', 'Inclusion and exclusion.',
       ['0.5 + 0.4 = 0.9.', 'Minus the overlap 0.2.', eq('0.7')], check=0.7, tol=0.0005)
K.calc('h', 'Rejection samples kept from 1,000 when P(e) = 0.01?', '10', 'N × P(e).',
       ['Each kept with chance 0.01.', '1,000 × 0.01.', eq('10')], check=10)
K.calc('h', 'Clauses in the CNF of A ⇔ (B ∨ C)?', '3', 'Question 10.',
       ['¬A ∨ B ∨ C.', '¬B ∨ A and ¬C ∨ A.', eq('3 clauses')], check=3)
K.calc('x', 'One state, reward 1 every step, γ = 0.9: V = (1 − γ)⁻¹ R?', '10', '1 ÷ 0.1.',
       ['I − γP = 1 − 0.9 = 0.1.', 'Its inverse is 10.', eq('V = 10')], check=1 / (1 - 0.9), tol=0.0005)
K.calc('x', 'P(ill | negative) with prior 0.01, sensitivity 0.9, false positive rate 0.1? Four decimals.', '0.0011', '(1 − 0.9) × 0.01 ÷ P(negative).',
       ['P(negative) = 1 − 0.108 = 0.892.', '0.1 × 0.01 = 0.001.', eq('0.001 ÷ 0.892 ≈ 0.0011')], check=0.001 / 0.892, tol=0.00005)

T = K.topic(
    slug='core-revision', topic='core-revision', kind='revision', step=STEP11,
    title='Exam revision: from school to research universities', short='Exam revision', badge='11.2', minutes=60,
    lead='Practise the question shapes of every level with worked answers: agents, search orders and simple chances, algorithms run by hand, quick checks for GATE and NPTEL papers, and proofs with their conditions.',
    desc='Exam patterns by tier for Core AI, worked questions on PEAS, BFS and DFS order, dice, minimax, UCS and A* by hand, alpha beta, Bayes rule, value iteration and CNF, quick checks for multiple choice and numerical answer papers, proofs on heuristics, colliders, policy evaluation and UCS optimality, a formula sheet and common mistakes.',
    summary='Core AI exam questions from school level to research universities, with worked answers, a formula sheet and a mock quiz.',
    keywords=['exam', 'revision', 'formula sheet', 'mock quiz', 'numericals', 'proofs', 'IIT', 'NPTEL', 'GATE', 'MIT', 'Berkeley'],
    recap='')
