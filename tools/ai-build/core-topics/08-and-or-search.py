# Chapter 3.4: search with non deterministic actions, AND OR trees and AO*. Source: slide Set 2, slides 88 to 93
# (AND nodes and OR nodes, the and-or tree only specifies the search space, the AO* worked example and food for
# thought VII on its complexity and data structures) and the classes of 1 and 7 February 2026 (the television
# example: steal it, or earn money AND buy it, and the AO* example worked on the board). The erratic and slippery
# vacuum worlds, conditional and cyclic plans follow Russell and Norvig, AIMA 4th ed., section 4.3.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('andor', r'''
# AND OR search in the erratic vacuum world. A state is (where, A_dirty, B_dirty).
# Erratic Suck: on a dirty square it cleans it, and sometimes the other square too.
#               On a clean square it sometimes drops dirt.
def results(state, action):
    where, a, b = state
    if action == "Right":
        return [("B", a, b)]
    if action == "Left":
        return [("A", a, b)]
    if where == "A":
        if a == 1:
            return sorted(set([("A", 0, b), ("A", 0, 0)]))
        return [("A", 0, b), ("A", 1, b)]
    if b == 1:
        return sorted(set([("B", a, 0), ("B", 0, 0)]))
    return [("B", a, 0), ("B", a, 1)]

def is_goal(state):
    return state[1] == 0 and state[2] == 0

def or_search(state, path):
    if is_goal(state):
        return []
    if state in path:
        return None                       # a loop: give up on this branch
    for action in ["Suck", "Right", "Left"]:
        plan = and_search(results(state, action), [state] + path)
        if plan is not None:
            return [action, plan]
    return None

def and_search(states, path):
    plans = {}
    for s in states:                      # EVERY outcome needs a plan
        plan = or_search(s, path)
        if plan is None:
            return None
        plans[s] = plan
    return plans

print(or_search(("A", 1, 1), []))
''')

K.code('aostar', r'''
# AO* style bottom up costs on the AND OR graph of the slides. Every edge costs 1.
# A node has a list of connectors. A connector is a list of children that must ALL be solved.
graph = {"A": [["B"], ["C", "D"]], "B": [["E"], ["F"]], "C": [["G"], ["H", "I"]], "D": [["J"]]}
h = {"E": 7, "F": 9, "G": 3, "H": 0, "I": 0, "J": 0}   # the leaves: their exact cost

def cost(node):
    if node not in graph:
        return h[node]
    best = None
    for connector in graph[node]:
        total = 0
        for child in connector:
            total = total + 1 + cost(child)          # edge cost 1 plus the child's cost
        print(node, "via", "+".join(connector), "costs", total)
        if best is None or total < best:
            best = total
    return best

print("cost of A:", cost("A"))
''')

K.lesson('idea', 'When actions do not always do the same thing', f'''
<h3>The picnic and the clouds</h3>
<p>You are planning a picnic for Sunday. You are not writing one plan. You are writing two on the same slip of paper: &ldquo;If it is dry, we go to the lake. If it rains, we lay the blanket in the living room, and there are the same sandwiches.&rdquo; You do not know on Saturday which half you will need. But you know that nobody will go hungry.</p>
<p>All the plans in the previous chapters were lists: first left, then straight on, then right. A list is only of use if the world always does what one expects. As soon as an action can turn out in several ways, a list is not enough. One needs a plan with if in it.</p>
{src('slide Set 2, slide 88, and the classes of 1 and 7 February 2026.')}
{wwh('An AND OR search tree has two kinds of nodes. At an OR node the agent chooses one action (at least one child must work). At an AND node nature chooses the outcome, so every child must be solved.',
     'With non deterministic actions a single sequence of actions is not enough. The agent needs a <b>contingency plan</b> (a conditional plan) that says what to do for each outcome: "Suck, and if the other square is still dirty then go Right and Suck".',
     'Search the AND OR tree depth first. At an OR node, try actions until one gives a plan. At an AND node, find a plan for every outcome, and fail if any one fails. Stop a branch when it reaches a state already on its path.')}
<p>Two kinds of questions alternate here. &ldquo;Shall we go to the lake or into the wood?&rdquo; You may choose that yourself. It is enough if one of the possibilities is good. That is called an OR node. &ldquo;Will it rain or not?&rdquo; You may not choose that. You have to have an answer for every possibility. That is an AND node, because you need an answer for rain and an answer for sunshine.</p>
{table(['', 'OR node', 'AND node'], [
    ['Who chooses', 'The agent', 'Nature (the environment)'],
    ['Solved when', 'At least one child is solved', 'Every child is solved'],
    ['Cost', 'The cheapest child (plus the edge)', 'The sum over all children (plus the edges)'],
    ['Drawn as', 'Separate branches', 'Branches joined by an arc']])}
<p>Learn the first row by asking &ldquo;who chooses?&rdquo;. If I do, one good way out is enough for me. If the world does, I have to be prepared for all of them.</p>
{scene('getting a television, from the class', '<p>You need a television. One way is to steal it. The other way is to earn money AND buy it. "Get a TV" is an OR node with two choices. "Earn money and buy" is an AND node: you must do both parts. An AND OR tree like this describes a problem broken into sub problems, also called <b>problem reduction</b>. The tree only describes the search space. You can search it depth first, breadth first or best first.</p>')}
<p>In the scene the same picture is used for something else. There nothing is uncertain. A task is made up of parts, and all the parts have to be done. Earning money and going to the shop. It fits the same drawing: for &ldquo;and&rdquo; everything has to succeed, for &ldquo;or&rdquo; one thing.</p>
''', kw=['non deterministic actions', 'contingency plan', 'conditional plan', 'AND OR tree', 'AND node', 'OR node', 'problem reduction'])

K.lesson('vacuum', 'The erratic vacuum world and AND OR search', f'''
<h3>The vacuum cleaner with moods</h3>
<p>You remember the vacuum cleaner with two squares. Now it has got old. If it sucks in a dirty place, the place gets clean, and sometimes, because the suction is so strong, the one next to it as well. If it sucks where it is already clean, it sometimes drops a bit of dirt from its bag. You cannot influence which of the two happens. But after each action you can look.</p>
<p>There are 8 states: it is on the left or the right, the left is dirty or clean, the right is dirty or clean, 2 × 2 × 2. In states 7 and 8 everything is clean.</p>
{viz('andor', world='erratic', s=1)}
<p>Before you press Play, take a sheet of paper and draw it yourself, for one learns more from the first wrong drawing than from the tenth right one. At the top one box, state 1. Under it two lines, for &ldquo;suck&rdquo; and &ldquo;right&rdquo;. Under &ldquo;suck&rdquo; two boxes with an arc between the lines, for the old machine decides that itself. Whoever forgets the arc has drawn a plan that relies on luck.</p>
<p>Start with state 1 and the erratic world. It is on the left, both are dirty. If it sucks, there are two possible results: only the left one is clean (state 5), or both (state 7). For 7 there is nothing left to do. For 5 it has to think. If it sucks there, it could drop dirt, and then it would be back at 1. That is a circle, so it is no use. If it goes right, it is standing on the dirty square, and there sucking helps in any case.</p>
{code('andor')}
<p>The two functions <code>or_search</code> and <code>and_search</code> call each other in turn. In <code>or_search</code> a single action that works is enough, so there is a <code>return</code> as soon as one has been found. In <code>and_search</code> one single failure is enough, and the whole thing is worth nothing, so there is a <code>return None</code> as soon as one is missing. Compare these two lines. That is the whole difference between &ldquo;I choose&rdquo; and &ldquo;the world chooses&rdquo;.</p>
<p>The output is a plan with branches. First suck. If the result is (A, 0, 0), everything is clean, and the rest of the plan is empty. If it is (A, 0, 1), go right and suck, and there both possible results are the same.</p>
<p>Follow the call once by hand. <code>or_search</code> with (A, 1, 1) tries &ldquo;Suck&rdquo; first. There are two results. For (A, 0, 0) the answer is an empty list, because everything is clean. For (A, 0, 1) it begins again: &ldquo;Suck&rdquo; there leads to (A, 0, 1) itself or to (A, 1, 1), and both are already on the way, so <code>None</code>. Next &ldquo;Right&rdquo;: that leads to (B, 0, 1), and there sucking helps. So this branch has an answer, both branches have one, and the plan is complete.</p>
{algo('AND-OR-SEARCH (AIMA figure 4.11)', [
    'function OR-SEARCH(state, path):',
    '    if GOAL-TEST(state): return the empty plan',
    '    if state is on path: return failure',
    '    for each action:',
    '        plan = AND-SEARCH(RESULTS(state, action), [state] + path)',
    '        if plan is not failure: return [action] + plan',
    '    return failure',
    '',
    'function AND-SEARCH(states, path):',
    '    for each s_i in states:',
    '        plan_i = OR-SEARCH(s_i, path)',
    '        if plan_i is failure: return failure',
    '    return [if s_1 then plan_1 else if s_2 then plan_2 ... else plan_n]'])}
{note('Failing on a state already on the path does not miss solutions: if a plan exists from a repeated state, it also exists from its first occurrence. That keeps AND OR search complete on finite state spaces.', 'tip')}
<p>Why may one simply give up when a state turns up that is already on one&rsquo;s own way? Imagine that there was a way out from the second visit. Then the same way out would have been there at the first visit too, because it is the same state. So one loses nothing by not going round in a circle first.</p>
''', kw=['erratic vacuum world', 'AND OR search', 'conditional plan', 'Suck', 'state 5', 'state 7'])

K.lesson('cyclic', 'Slippery worlds and cyclic plans', f'''
<h3>The key that sticks</h3>
<p>The lock on the garden shed is old. Usually the key turns, sometimes it does not. What is the plan? &ldquo;Turn the key. If it is open, go in. If it is not, turn it again.&rdquo; Nobody thinks that this is a bad plan. And yet there is a circle in it, and the method from the last section would throw it out. It would say: &ldquo;After turning I could be in exactly the same situation as before. So there is no solution.&rdquo;</p>
{viz('andor', world='slippery', s=1)}
<p>Switch the animation to the slippery world. Now going right sometimes fails, and the vacuum cleaner stays where it is. The search finds nothing. Not because there is nothing, but because it is not allowed to go in circles.</p>
<p>So one allows circles, but with a label. &ldquo;L1: go right. If you are still on the left, back to L1. Otherwise suck.&rdquo;</p>
{fxs(
    fx('A cyclic plan', '[Suck, L1: Right, if State = 5 then L1 else Suck]', 'L1 is a label. "if State = 5 then L1" means go back to the label and try Right again. In code it is a while loop: while State = 5: Right.', key=True),
    fx('When a cyclic plan is a solution', 'every leaf is a goal, and a goal can be reached from every point of the plan', 'Each try must succeed with some chance. If the floor is so slippery that Right never works, no plan helps.'))}
<p>The second formula says when such a circle is acceptable. From each point of the plan there must be a way to the goal that can happen. The circle must have an exit, and there must be a chance each time of getting through it.</p>
<p>How long does one have to turn the key? If it works in half of all cases, then after one attempt the chance of still standing outside is 1 in 2, after two 1 in 4, after ten 1 in 1,024. On average it takes two attempts. It is not certain that it will work the next time. But it is as good as certain that it will work at some point.</p>
<p>There is a simple test for a circle in a plan. Put your finger on any point and ask: is there a chain of possible results from here that ends at the goal? If the answer is yes for every point, the circle is harmless. If there is one single point from which there is no way out any more, the plan is a trap, no matter how good the rest is.</p>
{note('A cyclic plan only works under a <b>fairness</b> assumption: an action that can succeed will succeed if you try it often enough. If the failure has a hidden cause (the wheel is broken), trying again is useless and the agent must learn the cause instead.', 'warn')}
<p>The note describes the difference between a bad lock and the wrong key. With a bad lock patience helps. With the wrong key you can stand there until midnight. From the outside the two look exactly the same: it does not turn. So a good plan has a counter. After the tenth time it says no longer &ldquo;again&rdquo;, but &ldquo;something is wrong here that I do not know about&rdquo;.</p>
''', kw=['slippery vacuum world', 'cyclic plan', 'while loop', 'label', 'fairness'])

K.lesson('aostar', 'AO*: best first search on AND OR graphs', f'''
<h3>The cheapest way to a garden wall</h3>
<p>A garden wall needs doing. Either you have a company do it, one price, finished. Or you do it yourself, and then you need stones and cement and a free weekend. For the comparison it is not enough to look at the stones. You have to add up all three. And each of these estimates can change when you look into it more closely.</p>
<p>That is the task of AO*. It is what A* is for ordinary ways: the cheapest solution, with the help of estimates, without looking at everything.</p>
{src('slide Set 2, slides 89 to 92, worked in the class of 7 February 2026.')}
{wwh('AO* is the AND OR version of A*. It keeps a best partial solution graph, expands one of its unexpanded nodes, and revises the costs back up to the root.',
     'AND OR search finds some plan. When the parts of a plan have costs, we want the cheapest solution graph, and AO* uses heuristic estimates to find it without expanding everything.',
     'Cost of an OR choice: the cheapest connector. Cost of an AND connector: the sum of its edges and children. After each expansion, propagate the new cost to the ancestors, mark the best connector at each node, and mark a node solved when every child on its best connector is solved. Stop when the root is solved.')}
<p>The rules for adding up are simple. With OR take the cheapest child. With AND take the sum of all the children. And each line that you go along costs something too, here always 1.</p>
{steps('The slide example (every edge costs 1)', [
    'Expand A. Through B: 1 + h(B) = 1 + 5 = 6. Through C AND D: 1 + 2 + 1 + 4 = 8. The best is B (6).',
    'Expand B. B → E costs 1 + 7 = 8 and B → F costs 1 + 9 = 10. So h(B) becomes 8.',
    'Revise A. Through B: 1 + 8 = 9. Through C AND D: still 8. Now C AND D is better, so A switches.',
    'Expand C. C → G costs 1 + 3 = 4 and C → H AND I costs 1 + 0 + 1 + 0 = 2. h(C) = 2 and C is solved (H and I are goals).',
    'Expand D. D → J costs 1 + 0 = 1. h(D) = 1 and D is solved.',
    eq('revise A: through C AND D = 1 + 2 + 1 + 1 = 5. A is solved with cost 5: A → C + D, C → H + I, D → J')])}
<p>Follow it with your finger. At first the company looks good: 6 against 8. So one looks into B. There it turns out that B does not cost 5 but at least 8. This news has to go upwards. At A it now says 9 for B, and doing it yourself with 8 is suddenly better. So AO* changes its mind. It looks into C, which gets cheaper, then D, and in the end it is 5.</p>
<p>This passing upwards is the heart of the method. A* only ever looks at the end of its ways. AO* has to check after each discovery whether what it had decided further up is still right.</p>
{viz('aostar', hs='B 5, C 2, D 4, E 7, F 9, G 3, H 0, I 0, J 0', ec=1)}
<p>In the animation you can type in the estimates yourself. Take the first tip and watch the arrow at A switch from one side to the other. Then set the cost of each line to 3. The side with &ldquo;and&rdquo; has more lines, so it suffers more.</p>
<p>Go through it once with your own example, the garden wall. The company says 900. Doing it yourself: stones 400, cement 100, the weekend you put at 150, together 650. So yourself. Then you ring up about the stones and hear that delivery costs another 300. Now it is 950, and the company is ahead again. You have not made a mistake. You have learned something, and what you learned had an effect right at the top. Whoever clings to the first decision, because it has already been made, is not doing AO*.</p>
{note('Look closely at the slide numbers: h(D) = 4 but D really costs only 1 (D → J). So this h overestimates and is not admissible. Here AO* still ends at the best answer 5, but try the second tip (h(H) = 6): AO* stops at 9 while the true best is 7. Like A*, AO* is only guaranteed optimal when h never overestimates.', 'warn')}
<p>Read this note twice. The estimate for D was 4, but D costs only 1. It was too high. With the numbers on the slide it turned out well by luck. With slightly different numbers AO* stops too early and never finds out that it was wrong. It is the same rule as with A*: never too high.</p>
{code('aostar')}
<p>The program goes about it more simply. It calculates from the bottom upwards and looks at everything. B costs 8 via E and 10 via F. C costs 4 via G and 2 via H and I together. D costs 1. So A costs 1 + 8 = 9 via B and 1 + 2 + 1 + 1 = 5 via C and D. This is slow with big problems, but it is a good way of checking AO*: both have to get 5.</p>
{algo('AO* (outline)', [
    'G = graph with only the start node, marked unsolved',
    'loop until start is solved or its cost is ∞:',
    '    follow the marked best connectors from the start and pick an unexpanded tip n',
    '    expand n: add its successors, estimate each new node with h',
    '    S = { n }',
    '    while S is not empty:',
    '        take a node m from S that has no descendant in S',
    '        cost(m) = min over connectors of ∑ (edge cost + cost(child))',
    '        mark that connector. m is solved if all its children on it are solved',
    '        if cost(m) changed or m became solved: add the parents of m to S'])}
''', kw=['AO*', 'AO star', 'best partial solution graph', 'connector', 'revise costs', 'solved'])

K.lesson('maths', 'The maths: cost of a solution graph and complexity', f'''
<h3>The shopping list with sub-lists</h3>
<p>A cake costs the sum of its ingredients. But for the cream there are two shops, and you take the cheaper one. In this sentence there are already both formulas.</p>
{fxs(
    fx('Cost at an OR node', 'cost(n) = min<sub>connectors k</sub> cost(n, k)', 'The agent picks the cheapest way.'),
    fx('Cost of an AND connector', 'cost(n, k) = ∑<sub>children c of k</sub> (C(n, c) + cost(c))', 'All parts must be done, so their costs add.', key=True),
    fx('Admissibility for AO*', 'h(n) ≤ the true cost of the best solution graph below n', 'With such an h, AO* returns an optimal solution graph (on graphs without cycles).'))}
<p>&ldquo;min&rdquo; stands where I choose. &ldquo;Sum&rdquo; stands where everything has to be there. If you have a drawing with arcs in front of you, go from the bottom up and write one number at each node, sum for the arcs, the smallest for the rest. That is the whole calculation, and it can be done with a pencil.</p>
{steps('Worked example: food for thought VII, the complexity of AO*', [
    'Like A*, AO* may need to expand every node in the worst case, so time and memory are exponential in the depth: O(b<sup>d</sup>).',
    'Each revision walks up to the root through the ancestors, which costs O(d) per expansion on a tree, more on a graph with shared nodes.',
    'Data structures: a dictionary from node to its list of connectors, its cost, its marked connector and a solved flag, plus a parent list for each node to propagate costs upward.',
    eq('time and space O(b<sup>d</sup>), with an O(d) revision after each expansion on a tree')])}
<p>The second example is about how thick a plan can become.</p>
{steps('Worked example: the size of a conditional plan', [
    'Each AND node with k outcomes multiplies the number of branches by k.',
    'A plan of 3 actions, each with 2 possible outcomes, may need 2³ = 8 branches.',
    eq('conditional plans can be exponentially larger than plain action sequences')])}
<p>Three actions, each with two possible results: 8 different endings. With ten actions it would be 1,024. That is why nobody plans a whole life in this way. People plan the next two or three steps, act, look at what has happened, and plan again. A robot does it just the same.</p>
''', kw=['cost of solution graph', 'AO* complexity', 'data structures'])

K.lesson('compare', 'AND OR search against ordinary search', f'''
<h3>A route and a rule book</h3>
{versus('Plain search, AND OR search and AO*', ['', 'A* or BFS', 'AND OR search (DFS)', 'AO*'], [
    ['Actions', 'Deterministic', 'Non deterministic, or problems split into parts', 'Same as AND OR, with costs'],
    ['Solution', 'A path (a list of actions)', 'A tree: a conditional plan', 'The cheapest solution graph'],
    ['Uses h', 'A*: yes', 'No', 'Yes'],
    ['Handles loops', 'Explored set', 'Fails on a repeated state, cyclic plans need labels', 'Classic AO* assumes no cycles (LAO* handles them)'],
    ['Example', 'Romania route', 'Erratic vacuum plan', 'Slide graph, cost 5']],
    'use plain search when actions are certain, AND OR search when you need any plan that works for every outcome, and AO* when the parts have costs and you want the cheapest plan.')}
<p>If the road always leads where the sign says, a list is enough. If it does not, you need the tree. If prices are added, AO*.</p>
{versus('Contingency planning against probabilistic planning', ['', 'AND OR (contingency)', 'Markov decision process (chapter 10.1)'], [
    ['Outcomes', 'A set of possible states', 'States with probabilities'],
    ['Goal', 'Reach a goal in every outcome', 'Maximise expected reward'],
    ['Result', 'Conditional plan', 'Policy for every state']],
    'when you know the chances of each outcome, an MDP can trade a small risk for a big gain, which an AND OR plan cannot.')}
<p>This second comparison opens a door to later chapters. Here we only know what can happen: rain or no rain. We do not know how often. So the plan has to be prepared for everything, even for something that happens once in a hundred years. If one knows that it rains on two days out of ten, one can say: &ldquo;I&rsquo;ll take the risk, but not for the wedding.&rdquo; Chapter 10.1 is about that.</p>
''', kw=['comparison', 'LAO*', 'MDP', 'contingency planning'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Picnic, plan, proof</h3>
{ladder(
    '<p>Sometimes you cannot be sure what happens after you act. So you plan for every case: "if it rains, take the bus, otherwise walk". An AND OR tree writes down all those cases.</p>',
    '<p>OR nodes are the agent\'s choices, AND nodes are nature\'s outcomes. AND OR search returns a conditional plan, failing a branch that repeats a state on its path. Slippery worlds need cyclic plans. AO* finds the cheapest solution graph by expanding the best partial graph and revising costs upward.</p>',
    '<p>AO* is optimal with an admissible h on acyclic graphs. Plans can grow exponentially with the number of uncertain steps. For partially observable worlds the same search runs over belief states (sets of possible states), and sensing actions split a belief state into AND branches.</p>',
    '<p>LAO* extends AO* to cyclic graphs and is a bridge to MDP solvers. Fully observable non deterministic (FOND) planners such as PRP find strong cyclic plans for large planning benchmarks, and AND OR search is used in game solving and in proof search for theorem provers.</p>')}
{deep('belief states', '<p>If the agent cannot see the state, it tracks the set of states it might be in, its belief state. With 8 vacuum states there are 2⁸ = 256 belief states. A sensorless agent can still solve the vacuum world: [Right, Suck, Left, Suck] cleans both squares from any start, moving the belief state from all 8 states to {7}.</p>')}
<h3>A second example: the open-air cinema in Trogir</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every August Ante and his sister Petra organise an open-air cinema in Trogir for the neighbourhood, with a sheet between two pine trees. Last year everything went wrong. They had one list: chairs, projector, film, start at nine. At half past eight the power failed, and forty people sat in the dark and ate their popcorn.</p>
<p>This year Petra says: &ldquo;We won&rsquo;t write a list. We&rsquo;ll write down what can happen.&rdquo; They sit down on the wall with a sheet of paper. On the left are the things that they decide themselves. Generator or a cable from the house. Projector from the school or the old one from their uncle. &ldquo;It&rsquo;s enough if one of them works,&rdquo; says Petra, and draws ordinary lines.</p>
<p>On the right are the things that they do not decide. The wind. If it blows, the sheet flaps. &ldquo;Do we need an answer for that?&rdquo; asks Ante. &ldquo;For wind and for no wind,&rdquo; says Petra, and draws an arc across the two lines. No wind: nothing to do. Wind: attach the sheet at the bottom too, for which they need tent pegs and a rope. Not &ldquo;or&rdquo;, both. Another arc.</p>
<p>With the power it gets interesting. If they take the cable from the house, the fuse may blow. Then switch it back in and try again. &ldquo;And if it blows again?&rdquo; &ldquo;Then again,&rdquo; says Ante. Petra looks at him. &ldquo;And the tenth time?&rdquo; He thinks. &ldquo;Then it isn&rsquo;t bad luck. Then the popcorn machine is on the same circuit.&rdquo; So they write: after the second time, unplug the popcorn machine.</p>
<p>Then they calculate. Generator: rent 40, petrol 10, someone has to fetch it, they put that at 15. All together, because everything has to be there: 65. Cable: 0, plus the fuse. At first Ante thinks: 5 for the trouble. Petra looks into it more closely. The cable is too short, they would have to buy an extension for 30, and somebody has to stand at the fuse box for the whole evening, 20. So 55. She crosses out the 5, writes 55, and compares again further up. The cable is still better, but only just.</p>
<p>On the evening the wind blows. The pegs are there. At ten past nine the fuse blows, and at twelve past nine again. Ante walks over to the popcorn machine without a word and pulls out the plug. Forty people clap. &ldquo;How did you know that?&rdquo; asks a neighbour. &ldquo;It&rsquo;s on the sheet,&rdquo; he says.</p>
<p>Afterwards, while they are folding the chairs, they look at the sheet again. Of the eleven branches that they had drawn they needed three. &ldquo;So eight were for nothing,&rdquo; says Ante. Petra shakes her head. &ldquo;Tell me beforehand which three, and I&rsquo;ll only draw those.&rdquo; He laughs. Then he takes the pencil and adds one more thing for next year, a line that nobody had thought of: the mosquitoes. No arc, because candles are enough on their own.</p>
<h3>A wrong belief: a good plan foresees everything</h3>
<p>The more branches, the better, one would think. But each additional branch doubles the plan, and most of them are never needed. In the end one has a book that nobody can read at half past eight in the dark. A good plan has an answer for what can really happen and what would be bad. For everything else it has a point at which one stops, looks, and plans again.</p>
''', kw=['belief state', 'FOND planning', 'LAO*', 'sensorless'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>If an action can turn out in several ways, you need a plan with &ldquo;if&rdquo; in it. Where I choose, one good way is enough, and I take the cheapest. Where the world chooses, I need an answer for everything, and the costs add up. A circle in the plan is allowed if there is a real chance of getting out of it each time, and if one asks at some point whether perhaps it is the wrong key. And with AO* every new piece of news has to be passed upwards, because it may change what was decided at the top.</p>
{recap([
    'With <b>non deterministic</b> actions, the agent needs a contingency (conditional) plan, not a single sequence.',
    'In an AND OR tree, OR nodes are the agent\'s choices (one child must work) and AND nodes are nature\'s outcomes (every child must work).',
    '<b>AND OR search</b> is a depth first search that fails a branch when a state repeats on its path. Erratic vacuum from state 1: [Suck, if State = 5 then [Right, Suck] else []].',
    'In a slippery world no plan without loops exists. A <b>cyclic plan</b> such as [Suck, L1: Right, if State = 5 then L1 else Suck] works if each try can succeed.',
    '<b>AO*</b>: expand the best partial solution graph, add costs at AND connectors, take the min at OR nodes, and revise upward. The slide example ends at 5 via C AND D.'],
    'chapter 4.1 drops paths entirely: local search keeps only the current state and improves it step by step.')}
<p>Something for today: take something that you have planned for the weekend, and draw it. A simple line where you choose, an arc where somebody or something else does. Look for an arc under which one branch is still empty.</p>
{nbcard('and-or-search', 'Run AND OR search on the erratic vacuum world and the AO* costs of the slide graph, then write cost propagation and a plan checker yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'At an AND node of an AND OR tree,', ['One child must be solved', 'Every child must be solved', 'No child matters', 'The agent chooses'], 1,
       'All parts.', 'Nature picks the outcome, so each outcome needs a plan.')
K.quiz('e', 'At an OR node,', ['The agent chooses one action', 'Every child must be solved', 'Nature chooses', 'The cost is a sum'], 0,
       'A choice.', 'At least one child must work.')
K.quiz('e', 'In the class example, "earn money and buy a television" is', ['An OR node', 'An AND node', 'A goal', 'A heuristic'], 1,
       'Both parts.', 'You must earn the money AND buy the TV.')
K.quiz('e', 'A plan for non deterministic actions is called', ['A path', 'A contingency or conditional plan', 'A heuristic', 'A policy gradient'], 1,
       'It has if then branches.', 'It says what to do for each possible outcome.')
K.quiz('m', 'In the erratic vacuum world, Suck in state 1 can lead to', ['Only 5', '5 or 7', '1 or 5', '7 or 8'], 1,
       'Cleans A, maybe B too.', 'State 5 (A clean, B dirty) or state 7 (both clean).')
K.quiz('m', 'Why does AND OR search fail a branch when a state is already on its path?', ['To save time only', 'A plan from the repeat would also work from the first occurrence, so nothing is lost', 'Loops are always solutions', 'It is a bug'], 1,
       'Completeness is kept.', 'Any non cyclic plan can avoid repeating a state.')
K.quiz('m', 'In the slide AO* example, after B is expanded, the cost of A through B becomes', ['6', '8', '9', '5'], 2,
       '1 + h(B), h(B) is now 8.', '1 + 8 = 9, more than C AND D at 8, so A switches.')
K.quiz('m', 'The cost of an AND connector is', ['The min over its children', 'The sum of edge costs and children costs', 'The max of its children', 'Always 1'], 1,
       'All parts are paid for.', 'Every child must be done, so the costs add.')
K.quiz('h', 'A cyclic plan is a valid solution only if', ['It has no labels', 'Every action that can succeed eventually does (fairness)', 'The world is deterministic', 'h is admissible'], 1,
       'Keep trying.', 'If a failure is permanent, looping never ends.')
K.quiz('h', 'Classic AO* can be wrong on graphs with', ['Cycles', 'AND nodes', 'Edge costs of 1', 'Zero heuristics'], 0,
       'Revisions loop.', 'Cost revision assumes no cycles. LAO* handles cyclic graphs.')
K.quiz('x', 'In the style of an IIT Kharagpur exam: in the slide graph, set h(H) = 6 and run AO*. It returns 9 via B. The true cheapest solution costs 7. Why?', ['AO* is never optimal', 'h(D) = 4 overestimates the true cost of D, which is 1, so h is not admissible', 'The graph has a cycle', 'Edge costs are 1'], 1,
       'Compare h(D) with the real cost below D.', 'D → J costs only 1. With h(D) = 4, C AND D looks like 10, so AO* never expands D and stops at B with 9. With an admissible h it would find A → C + D = 7.')
K.quiz('x', 'In the style of a Berkeley CS188 question: a sensorless vacuum agent does not know its start state. Which plan cleans both squares from every start?', ['[Suck]', '[Right, Suck]', '[Right, Suck, Left, Suck]', 'No plan exists'], 2,
       'Visit both squares and suck in each.', 'After Right the robot is surely in B. Suck cleans B. Left puts it in A, Suck cleans A.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'AO* slide example: cost of A through B at the start, with edge cost 1 and h(B) = 5.', '6', 'Edge plus h.',
       ['Edge A to B: 1.', 'h(B) = 5.', eq('1 + 5 = 6')], check=6)
K.calc('e', 'Cost of A through C AND D at the start: edges 1 each, h(C) = 2, h(D) = 4.', '8', 'Add both parts.',
       ['C part: 1 + 2 = 3.', 'D part: 1 + 4 = 5.', eq('3 + 5 = 8')], check=8)
K.calc('e', 'Cost of C → H AND I with h(H) = h(I) = 0 and edges 1.', '2', 'Two edges.',
       ['1 + 0.', '1 + 0.', eq('2')], check=2)
K.calc('m', 'Final cost of A through C AND D, with cost(C) = 2 and cost(D) = 1.', '5', 'Edges plus children.',
       ['1 + 2 = 3.', '1 + 1 = 2.', eq('3 + 2 = 5')], check=5)
K.calc('m', 'How many states does the two square vacuum world have?', '8', '2 locations × 2 × 2.',
       ['Robot in A or B: 2.', 'Each square dirty or clean: 2 × 2.', eq('2 × 2 × 2 = 8')], check=8)
K.calc('m', 'How many belief states (sets of states) exist for the 8 vacuum states, counting the empty set?', '256', '2⁸.',
       ['Each state is in the set or not.', '2 choices for each of 8 states.', eq('2⁸ = 256')], check=256)
K.calc('m', 'A plan has 4 steps and each step has 2 possible outcomes. How many leaves can the conditional plan have?', '16', '2⁴.',
       ['Each AND node doubles the branches.', 'Four of them.', eq('2⁴ = 16')], check=16)
K.calc('h', 'In the slide graph set h(H) = 6. What is the cost of C → H AND I now?', '8', '1 + 6 + 1 + 0.',
       ['H part: 1 + 6 = 7.', 'I part: 1 + 0 = 1.', eq('8, so C prefers G with 4')], check=8)
K.calc('h', 'With h(H) = 6, what is the cost of A through C AND D, using cost(C) = 4 and h(D) = 4?', '10', 'Add.',
       ['1 + 4 = 5.', '1 + 4 = 5.', eq('10, so A → B with 9 wins')], check=10)
K.calc('x', 'In the style of a CMU exam: an action succeeds with probability 0.25 and otherwise leaves the state unchanged. How many tries does a cyclic plan need on average? (Mean of a geometric distribution, 1 ⁄ p.)', '4', '1 ⁄ 0.25.',
       ['Each try is independent and succeeds with p = 0.25.', 'The expected number of tries is 1 ⁄ p.', eq('1 ⁄ 0.25 = 4 tries')], check=4)

# ---------------------------------------------------------------- assignments
GR = "{'A': [['B'], ['C', 'D']], 'B': [['E'], ['F']], 'C': [['G'], ['H', 'I']], 'D': [['J']]}"
K.assign('aocost', 'm', 'Cost of the best solution graph',
         '<p>Write <code>best_cost(graph, leaf, node)</code>. graph maps a node to a list of connectors (lists of children). leaf maps each leaf to its exact cost. Every edge costs 1. Return the cost of the cheapest solution graph below node: the min over connectors of the sum of (1 + cost of each child).</p>',
         '''
def best_cost(graph, leaf, node):
    # your code here
    pass
''', [(f"best_cost({GR}, {{'E': 7, 'F': 9, 'G': 3, 'H': 0, 'I': 0, 'J': 0}}, 'A')", 5),
      (f"best_cost({GR}, {{'E': 7, 'F': 9, 'G': 3, 'H': 6, 'I': 0, 'J': 0}}, 'A')", 7),
      (f"best_cost({GR}, {{'E': 7, 'F': 9, 'G': 3, 'H': 0, 'I': 0, 'J': 0}}, 'B')", 8),
      ("best_cost({}, {'X': 4}, 'X')", 4)],
         '''
def best_cost(graph, leaf, node):
    if node not in graph:
        return leaf[node]
    best = None
    for connector in graph[node]:
        total = 0
        for child in connector:
            total = total + 1 + best_cost(graph, leaf, child)
        if best is None or total < best:
            best = total
    return best
''', 'A leaf returns its own cost. Otherwise add up each connector and keep the smallest total.', '<p>This is the true optimum. AO* reaches it while expanding only part of the graph, but only if h never overestimates. With h(H) = 6 the true best is 7 (A → C + D, C → G, D → J), while AO* with the slide estimate h(D) = 4 stops at 9.</p>')
K.assign('plancheck', 'h', 'Does a conditional plan always reach the goal?',
         '<p>The erratic vacuum world is given by <code>results(state, action)</code> below. A plan is [] (done) or [action, {state: plan, ...}] with a sub plan for every outcome. Write <code>works(state, plan)</code> that returns True if following the plan from state always ends in a state with both squares clean, else False.</p>',
         '''
def results(state, action):
    where, a, b = state
    if action == "Right":
        return [("B", a, b)]
    if action == "Left":
        return [("A", a, b)]
    if where == "A":
        if a == 1:
            return sorted(set([("A", 0, b), ("A", 0, 0)]))
        return [("A", 0, b), ("A", 1, b)]
    if b == 1:
        return sorted(set([("B", a, 0), ("B", 0, 0)]))
    return [("B", a, 0), ("B", a, 1)]

def works(state, plan):
    # your code here
    pass
''', [("works(('A', 1, 1), ['Suck', {('A', 0, 0): [], ('A', 0, 1): ['Right', {('B', 0, 1): ['Suck', {('B', 0, 0): []}]}]}])", True),
      ("works(('A', 1, 1), ['Suck', {('A', 0, 0): []}])", False),
      ("works(('A', 0, 0), [])", True),
      ("works(('A', 1, 0), [])", False)],
         '''
def results(state, action):
    where, a, b = state
    if action == "Right":
        return [("B", a, b)]
    if action == "Left":
        return [("A", a, b)]
    if where == "A":
        if a == 1:
            return sorted(set([("A", 0, b), ("A", 0, 0)]))
        return [("A", 0, b), ("A", 1, b)]
    if b == 1:
        return sorted(set([("B", a, 0), ("B", 0, 0)]))
    return [("B", a, 0), ("B", a, 1)]

def works(state, plan):
    if len(plan) == 0:
        return state[1] == 0 and state[2] == 0
    action = plan[0]
    branches = plan[1]
    for s in results(state, action):
        if s not in branches:
            return False
        if not works(s, branches[s]):
            return False
    return True
''', 'For an action, every outcome must appear in the dict and its sub plan must work.', '<p>The second test fails because the plan has no branch for state (A, 0, 1).</p>')

K.must('AND and OR nodes', 'OR: the agent chooses, one child must work. AND: nature chooses, every child must work.')
K.must('Contingency plan', 'Erratic vacuum from state 1: [Suck, if State = 5 then [Right, Suck] else []].')
K.must('AND OR search', 'DFS that fails a branch on a state already on its path. Complete on finite spaces.')
K.must('Cyclic plan', 'Slippery world: [Suck, L1: Right, if State = 5 then L1 else Suck]. Needs fairness.')
K.must('AO*', 'Expand the best partial graph, AND = sum, OR = min, revise upward. Slide example: 6, then 9 against 8, ends at 5. Optimal only with admissible h.')

T = K.topic(
    slug='and-or-search', topic='and-or-search', step=(3, 'Informed search', 'cai-informed', 'Search with a hint of where the goal is: greedy best first, A*, heuristic design, memory bounded and AND OR search.', 'College'),
    title='AND OR search and AO*', short='AND OR and AO*', badge='3.4', minutes=50,
    lead='When an action can end in several states, a list of actions is not enough. AND OR trees describe the agent\'s choices and nature\'s outcomes, AND OR search builds a plan with if then branches, and AO* finds the cheapest one.',
    desc='Non deterministic actions, AND and OR nodes, the television example, the erratic vacuum world, AND OR search and conditional plans, slippery worlds and cyclic plans, AO* on the slide graph, its complexity, and a comparison with plain search and MDPs.',
    summary='AND OR trees, conditional and cyclic plans, AND OR search on the erratic vacuum world, and AO* on the slide example.',
    keywords=['AND OR search', 'AO*', 'conditional plan', 'contingency plan', 'erratic vacuum world', 'cyclic plan', 'non deterministic'],
    recap='<p>OR nodes choose, AND nodes cover every outcome. AND OR search returns a conditional plan, AO* the cheapest one.</p>',
    nb={'andor': 'AND OR search in the erratic vacuum world', 'aostar': 'Cost of the best solution graph on the slide example'})
