# Chapter 1.2: problems as search. Source: slide Set 2, slides 1 to 24 (why search, the holiday from Edinburgh to
# London, the formalism: state space, actions, initial state and goal, heuristics, the Romania and water jug examples,
# the inputs and outputs of a search algorithm, successor functions annotated with actions, the node fields STATE,
# PARENT, ACTION and PATH-COST, the OPEN set, cycles, the selection rule, the four properties, food for thought I)
# and the class of 24 January 2026 (the class itself as a search problem: states, transitions, heuristics, constraints).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('jugs', r'''
# The water jug problem from the slides: a 3 gallon jug and a 4 gallon jug.
# A state is a pair (gal3, gal4). The successor function lists every state one action away.
def successors(state):
    gal3, gal4 = state
    result = []
    result.append(("Fill-3", (3, gal4)))
    result.append(("Fill-4", (gal3, 4)))
    result.append(("Empty-3", (0, gal4)))
    result.append(("Empty-4", (gal3, 0)))
    pour = min(gal3, 4 - gal4)
    result.append(("Pour-3-into-4", (gal3 - pour, gal4 + pour)))
    pour = min(gal4, 3 - gal3)
    result.append(("Pour-4-into-3", (gal3 + pour, gal4 - pour)))
    return result

for action, new_state in successors((0, 0)):
    print(action, "->", new_state)
''')

K.code('node', r'''
# A search node remembers its state, its parent node, the action that made it, and the path cost g.
class Node:
    def __init__(self, state, parent=None, action=None, cost=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.path_cost = cost

    def path(self):
        # follow the parent links back to the start, then reverse
        states = []
        node = self
        while node is not None:
            states.append(node.state)
            node = node.parent
        states.reverse()
        return states

start = Node("Arad")
n1 = Node("Sibiu", start, "go Sibiu", 140)
n2 = Node("Fagaras", n1, "go Fagaras", 140 + 99)
n3 = Node("Bucharest", n2, "go Bucharest", 140 + 99 + 211)
print("path:", n3.path())
print("cost:", n3.path_cost)
''')

K.lesson('idea', 'Why search, and what a search problem is', f'''
<h3>Eleven stops and a birthday cake</h3>
<p>You have to be at your sister&rsquo;s at four o&rsquo;clock, with a cake on your lap. You are sitting at the kitchen table, the bus timetable is in front of you, and you have not yet put on your shoes. &ldquo;If I take the 14:10, I am at the market at half past. From there the 7 goes, but only every forty minutes. If I miss it, I am standing there in the sun with the cream. So rather the 13:50 and walk the last bit.&rdquo;</p>
<p>You have just made three journeys without having left the kitchen. In your head you went off, saw where you would come out, did not like it, and went back. That did not cost you a ticket, and the cake is still in one piece.</p>
<p>This is search. The computer does the same thing. It tries out sequences of actions on paper until it has found one that leads from here to there. Only then does somebody get up from the chair.</p>
{src('slide Set 2 (Searching Techniques), slides 1 to 24, and the class of 24 January 2026.')}
{wwh('A general method that tries out sequences of actions, on paper, to find one that turns the start state into a goal state.',
     'Many problems have no special formula, but they can be written as states and actions. Search then solves them all with one method. It is the hidden engine inside route finders, puzzle solvers, game players and planners.',
     'Write the problem as a state space with actions, a start and a goal test. Keep a list of paths still to explore (the frontier, also called OPEN). Repeatedly take a path out, check if it ends at a goal, and if not, extend it by every action.')}
<p>The word is a little unfortunate, because it sounds like looking for something that is lying around, such as a key. But here nothing is lying around. The way is only created while you are putting it together. What is being searched for is a sequence: first this, then that, then that.</p>
<h3>What it can do, and what it cannot</h3>
{table(['Why search', 'Limits of search'], [
    ['Game playing programs based on search beat world champions.', 'Search does not tell you how to <b>formulate</b> the problem. Choosing the states and actions is up to you.'],
    ['Many problems have no special algorithm. Casting them as search is often the easiest way.', 'Search only solves a problem once it is correctly formulated.'],
    ['Local search gives good approximations for huge optimisation problems.', 'Without good knowledge (heuristics) it can be very slow.'],
    ['Problem specific heuristics let search use extra knowledge, and planning can be cast as search.', '']])}
<p>Pay attention to the first line on the right-hand side. A search method is like a very hard-working assistant without any imagination. If you tell her which places there are, how to get from one to the next, and when you are satisfied, she will work through it. She will not have the idea that you could also telephone your sister and ask her to pick you up. If that is not on the list, it does not exist for her. So the most important part of the work happens before the search, at your desk, with a pencil.</p>
{scene('a teacher in class', '<p>In class the professor described her own lecture as a search problem. The start state is "I have just said something and five of you look confused". The goal state is "everybody understands". Each transition is a new example or a new explanation. The heuristic is her sense of which example will help most, and a constraint is the time left in the class. Because students keep asking questions, the next state is never fully known in advance, so she keeps choosing again. That is a search through states, done live.</p>')}
<p>Take the professor in the scene apart in the same way. Where is she? At &ldquo;five confused faces&rdquo;. Where does she want to go? To &ldquo;everybody has understood&rdquo;. What can she do? Give an example, draw a picture, ask a question. And while she is trying something out, the faces change. So she has to look up again after each step and plan anew. With the bus timetable that is not necessary. It stays as it is.</p>
''', kw=['search', 'hypothetical reasoning', 'state', 'goal', 'why search', 'limits of search'])

K.lesson('formal', 'The formalism: states, actions, start, goal', f'''
<h3>The recipe for a problem</h3>
<p>A friend rings you up: &ldquo;I want to go on holiday. Help me!&rdquo; You cannot do anything with that. You have to ask four things. Where are you now? What are the possibilities of getting away? When is it a holiday for you? And what does it cost you? Only when you have the four answers can you begin.</p>
<p>With the computer it is exactly the same. Four things have to be written down.</p>
{table(['Part', 'Meaning', 'Romania trip', 'Water jugs'], [
    ['State space', 'All configurations the problem can be in, kept as computer data', 'The city you are in', 'Pairs (gal3, gal4), gallons in each jug'],
    ['Actions (transitions)', 'Moves from one state to another', 'Drive to a neighbouring city', 'Fill, empty, or pour one jug into the other'],
    ['Initial state and goal', 'Where you start and the condition you want', 'In Arad, goal: be in Bucharest', 'Start (0, 0), goal e.g. (0, 2) or (*, 3)'],
    ['Heuristics', 'Hints that guide the search', 'Straight line distance to Bucharest', 'How far each jug is from the target amount']])}
<p>A state is a snapshot: everything that you have to know in order to be able to carry on from here. Not more. On the road from Arad to Bucharest it is enough to know in which city you are. What music is on the radio does not matter, although it is true.</p>
<p>This leaving out is called abstraction, and it is an art. If you leave out too little, the assistant drowns in details. If you leave out too much, the plan is wrong. If your car has a small tank, then the city is no longer enough. Then the state is &ldquo;city, and litres in the tank&rdquo;, because from the same city you can get further with a full tank than with an empty one.</p>
{viz('searchgraph', alg='bfs', gr='jugs', ja=3, jb=4, jw=2)}
<p>This is the map of Romania that is used in almost every textbook about AI. Press Step and watch. Orange rings are the places that one could look at next. Violet is where one is looking right now. Grey is done. For the moment it does not matter in which order it happens, that is what the following chapters are about. Just look at how the places turn grey one after another and a path becomes green at the end. If you like, select &ldquo;My own graph&rdquo; and type in the paths of your own neighbourhood.</p>
<h3>Two jugs at the well</h3>
<p>The second example is a puzzle that is several hundred years old. You have a jug for 3 gallons and one for 4, neither with any marks, and a well. You need exactly 2 gallons. Do not think about the solution yet. Think about how one could write it down.</p>
<p>What is a snapshot? How much is in the small one and how much in the big one. Two numbers, for example (3, 0). What can one do? Fill, empty, pour. Where does one begin? At (0, 0). When is one finished? When there is a 2 somewhere.</p>
{code('jugs')}
<p>The function <code>successors</code> takes a state and returns everything that is one action away. From (0, 0) there are six actions. Look at the output. Two lead somewhere new, to (3, 0) and (0, 4). The other four end at (0, 0) again. Emptying an empty jug is allowed, but it is of no use.</p>
<p>The two lines with <code>min</code> are the only tricky ones. When pouring, either the first jug is empty, or the second one is full, whichever comes first. If there are 3 in the small one and 2 in the big one, then there is only room for 2 more there. So <code>min(3, 4 - 2)</code> gives 2, and 1 stays behind.</p>
<p>There are 4 × 5 = 20 pairs, because the small jug can hold 0 to 3 and the big one 0 to 4. But only 14 of them can be reached. (1, 2), for instance, never. The reason is easy to see: after each action at least one of the two jugs is completely full or completely empty. With (1, 2) neither is the case.</p>
{note('The goal can be a <b>condition</b>, not one state. "(*, 3)" means any state where the 4 gallon jug holds 3, whatever the 3 gallon jug holds. The goal test is a function that returns true or false.', 'tip')}
''', kw=['state space', 'actions', 'initial state', 'goal test', 'abstraction', 'water jugs', 'Romania'])

K.lesson('inout', 'Inputs, outputs and nodes of a search algorithm', f'''
<h3>The breadcrumbs and the notebook</h3>
<p>A girl is walking through a big old house with many rooms and wants to find the attic. In each room she writes a small slip of paper. On it there are four things: in which room she is, from which room she came, which door she took, and how many steps she has walked so far. She puts the slips on a pile.</p>
<p>When she is finally standing in the attic, she does not have to remember the way. She takes the last slip. &ldquo;Came from the ironing room.&rdquo; She looks for the slip for the ironing room. &ldquo;Came from the corridor.&rdquo; And so on, back to the front door. Then she reads the whole thing from the back to the front, and there is the way.</p>
<p>A slip like that is called a node. The pile of slips that have not yet been worked on is called the frontier.</p>
{code('node')}
<p>In the program <code>Node</code> has the same four fields. <code>state</code> is the room, <code>parent</code> the slip before, <code>action</code> the door, <code>path_cost</code> the steps so far. The method <code>path</code> follows the <code>parent</code> links back and then reverses the list. For Arad, Sibiu, Fagaras, Bucharest it gives 140 + 99 + 211 = 450.</p>
<p>Note the difference between a state and a node, because it causes trouble in many exams. The state is the room. The node is the slip. If you get into the kitchen in two different ways, there is one kitchen and two slips, with different numbers of steps.</p>
{fxs(
    fx('Successor function', 'S(x) = {⟨y, a⟩ : action a takes x to y}', 'All states one action away from x, each tagged with the action used. Two different actions may reach the same state.', key=True),
    fx('Action cost', 'C(x, a, y) ≥ ε &gt; 0', 'The cost of going from x to y with action a. C = ∞ if a does not lead from x to y. Every cost is at least a small positive ε.'),
    fx('Path cost', 'g(n) = ∑<sub>i</sub> C(s<sub>i</sub>, a<sub>i</sub>, s<sub>i+1</sub>)', 'Add the costs along the path from the start to node n.', key=True))}
<p>The small ε in the second formula looks like a technicality, but it has a reason. It says: no action is quite free, each costs at least a tiny bit. If there were free actions, one could go round in a circle for ever and the bill would not rise.</p>
<h3>The same framework for all of them</h3>
{algo('The search template (slide 18)', [
    'function TREE-SEARCH(problem):',
    '    frontier = { node(initial state) }',
    '    loop:',
    '        if frontier is empty: return failure',
    '        n = take a node out of the frontier      # the selection rule',
    '        if GOAL-TEST(n.STATE): return the path of n',
    '        add every child of n to the frontier',
    '',
    'function GRAPH-SEARCH(problem):',
    '    same, but keep an explored set:',
    '    add n.STATE to explored after taking n out,',
    '    and add a child only if its state is not in the frontier or explored'])}
<p>Read these lines slowly, for the next three chapters will use them again and again. There is a pile. If it is empty, there is no solution. Otherwise you take a slip off. Is that the goal? Then you are finished. If not, you write a slip for each door and put them on the pile. Then from the beginning.</p>
<p>The second version has an additional list: rooms in which one has already been. If the girl comes into the kitchen for the second time, she does not write any more slips.</p>
{note('Cycles can cause non termination. Arad → Sibiu → Arad → Sibiu ... is a valid path in tree search, so a search may never stop. Graph search fixes this by remembering explored states.', 'warn')}
<p>Without this list the girl can walk between the corridor and the kitchen until she is old. Each of these walks is a correct path. It just does not lead anywhere.</p>
''', kw=['successor function', 'action cost', 'path cost', 'node', 'parent', 'frontier', 'OPEN', 'tree search', 'graph search', 'explored set'])

K.lesson('props', 'The selection rule and the four properties', f'''
<h3>Which letter comes first</h3>
<p>On Monday morning there are thirty letters on the desk. Somebody has to decide which one is opened first. The oldest? The one on top, because it is nearest? The one with the red stamp? The work with each letter is the same. Only the order is different. And yet this order determines whether an urgent letter is answered today or on Friday.</p>
<p>It is the same with the pile of slips. All the search methods in this course are the framework from above. They differ in one single thing: which slip they take next. That is called the selection rule.</p>
{viz('searchgraph', alg='bfs', gr='romania', start='Arad', goal='Bucharest')}
<p>Here is the same animation again, but this time change the algorithm at the top and leave everything else as it is. Same map, same start, same goal. With breadth first search the grey patch grows evenly. With depth first search it runs off in one direction. With A* it goes almost straight there. You do not have to understand yet why. Only notice that the answer and the amount of grey change, although nothing has changed but the order.</p>
<p>If you want to compare methods, you need questions that you can put to each of them.</p>
{table(['Property', 'Question it answers'], [
    ['Completeness', 'If a solution exists, will the algorithm always find one?'],
    ['Optimality', 'Will it find the cheapest solution (when actions have costs)?'],
    ['Time complexity', 'How many nodes does it generate before it finds a solution?'],
    ['Space complexity', 'What is the largest number of nodes it must keep in memory?']])}
<p>Think of them as questions to somebody who is to find a flat for you. Complete: if there is a flat, will you definitely find it? Optimal: will it be the cheapest one? Time: how many flats will you have to look at? Space: how many of them do you have to keep in your head at the same time? The fourth question sounds unimportant. In the next chapter it turns out to be the strictest one.</p>
{fxs(
    fx('Branching factor and depth', 'b = most children of any node, d = depth of the shallowest goal, m = largest depth', 'These three numbers measure every algorithm.'),
    fx('Nodes in a full tree', '1 + b + b² + ... + b<sup>d</sup> = (b<sup>d+1</sup> − 1) ⁄ (b − 1) = O(b<sup>d</sup>)', 'The number of nodes up to depth d. It grows exponentially with d.', key=True))}
<p>b is how many doors a room has. d is how many rooms deep the goal lies. m is how deep the house is altogether. If each room has ten doors, there are 10 rooms after one step, 100 after two, 1,000 after three.</p>
{steps('Worked example: how big is a search tree?', [
    'Take b = 10 and d = 5.',
    eq('1 + 10 + 100 + 1,000 + 10,000 + 100,000 = 111,111 nodes'),
    'At 1 million nodes a second this takes about 0.1 seconds.',
    'With d = 10 it is about 1.1 × 10¹⁰ nodes, which takes about 3 hours. One more level multiplies the work by b.'])}
<p>This is the number that everything in this chapter leads up to. With depth 5 the computer is finished before you have taken your finger off the key. With depth 10 you can go to the cinema in the meantime. With depth 12 it is already almost two weeks. You have only gone two steps further. This is called exponential growth, and it is the reason why the following chapters exist. If the numbers grew nicely and evenly, one simple method would be enough, and the book would be over here.</p>
<h3>Three to practise on</h3>
<p>The lecture suggests writing everyday things as a search problem. Take making tea. A snapshot could consist of four yes or no answers: has the water boiled, is there tea in the cup, is there milk in it, is there sugar in it. That makes 2 × 2 × 2 × 2 = 16 states. The actions switch one of them from no to yes. And immediately you notice what is missing: one may only add the tea when the water has boiled. So not every action is allowed in every state. You would not have noticed that without writing it down.</p>
''', kw=['selection rule', 'completeness', 'optimality', 'time complexity', 'space complexity', 'branching factor', 'depth'])

K.lesson('maths', 'The maths behind search problems', f'''
<h3>Sixteen light switches</h3>
<p>In the cellar of an old theatre there is a board with 16 switches, each of them up or down. The caretaker says that some position or other turns on the light on the stage. How many positions are there? For one switch 2. For two 2 × 2 = 4. For sixteen it is 65,536. If one tries out one per second, that takes a good 18 hours without a break.</p>
<p>That is how one counts state spaces: how many values can each part have, and then multiply.</p>
{fxs(
    fx('Size of a state space', '|S| = product of the number of values of each part of the state', 'Jugs: 4 values for gal3 (0 to 3) × 5 for gal4 (0 to 4) = 20 states, of which 14 are reachable from (0, 0).'),
    fx('8 puzzle reachable states', '9! ⁄ 2 = 181,440', 'Nine tiles (with the blank) in 9! orders, but only half can be reached from a given start, because a move never changes the parity of the arrangement.', key=True),
    fx('Paths are much bigger than states', 'tree nodes up to depth d ≈ b<sup>d</sup> while states may be few', 'In a grid with 4 moves, a tree search to depth d makes 4<sup>d</sup> paths but only about 2d² distinct cells are within d steps. This is why graph search remembers explored states.', key=True))}
<p>The jugs are a tiny example, 4 × 5 = 20. The puzzle with the eight sliding tiles is a bigger one. Nine places, the gap counted as well, can be arranged in 9! = 362,880 ways. But only half of them can be reached by sliding, that is 181,440. If you take two tiles out of the frame and put them back swapped, you have a puzzle that nobody in the world can solve by sliding. Some people have spent a whole Sunday on that.</p>
{steps('Worked example: why repeated states matter in a grid', [
    'Robot on an open grid, 4 moves: up, down, left, right. b = 4.',
    'Tree search to depth 10: 1 + 4 + ... + 4¹⁰ = (4¹¹ − 1) ⁄ 3 = 1,398,101 nodes.',
    'Cells within 10 steps (a diamond): 2 × 10² + 2 × 10 + 1 = 221.',
    eq('Graph search touches at most 221 states, about 6,000 times fewer')])}
<p>The robot on the squared paper shows why the list with the rooms already visited is so valuable. It can go in four directions. After 10 steps there are 1,398,101 slips, if one writes one for each path. But there are only 221 squares that one can reach in 10 steps at all. So on average there are more than six thousand slips for each square, and they all say: &ldquo;You are here.&rdquo; Just that you came first up and then right, or first right and then up. For the robot that makes no difference.</p>
''', kw=['state space size', '8 puzzle', 'repeated states', 'geometric series', 'diamond'])

K.lesson('compare', 'How problem formulation choices compare', f'''
<h3>Two ways of tidying up</h3>
<p>You are looking for a certain photograph in the attic. Your brother opens a box, looks through it, puts it back and forgets that he has done so. An hour later he opens it again. You make a chalk mark on each box that you have been through. The chalk costs something, and you have to look for the mark each time. But you never open a box twice.</p>
{versus('Tree search against graph search', ['', 'Tree search', 'Graph search'], [
    ['Remembers explored states?', 'No', 'Yes (explored set)'],
    ['Can loop for ever on cycles?', 'Yes', 'No, on a finite state space'],
    ['Memory', 'Only the frontier', 'Frontier plus every explored state'],
    ['Best when', 'The space is a true tree, or memory is very tight', 'Many paths lead to the same state (maps, puzzles)']],
    'use graph search when states repeat, which is almost always. Use tree search with a path check when memory is the problem (as in depth first search, chapter 2.2).')}
<p>If every box can be reached in only one way, you do not need any chalk. That is a true tree. On maps and in puzzles there are almost always many paths to the same place, and there the chalk pays off.</p>
{versus('Good and bad formulations of 8 queens', ['Formulation', 'States', 'Comment'], [
    ['Add one queen at a time anywhere', '64 × 63 × ... × 57 ≈ 1.8 × 10¹⁴ sequences', 'Very wasteful'],
    ['Add one queen per column, in a row not attacked', '2,057 states', 'Same problem, tiny space'],
    ['Complete state: 8 queens, one per column, move a queen in its column', '8⁸ ≈ 16.8 million states', 'Used by local search (chapter 4.1, 5.3)']],
    'the same puzzle can be easy or hard depending on how you choose states and actions. Formulation is the most important step, and search cannot do it for you.')}
<p>This second table is perhaps the most instructive one in the chapter. The task is the same three times: put eight queens on a chessboard in such a way that none attacks another. If you simply put them anywhere, there are about 180,000,000,000,000 sequences. If you notice that there has to be exactly one in each column anyway, and only put them where nobody attacks them, there are 2,057 positions. Nobody has built a faster computer for that. Somebody thought about it for ten minutes.</p>
''', kw=['tree search', 'graph search', 'formulation', '8 queens'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the kitchen table to the exam</h3>
{ladder(
    '<p>Search is trying out moves in your head before you make them, like planning a train trip by checking which trains connect.</p>',
    '<p>A search problem has a state space, actions with costs, a start and a goal test. Nodes are paths with STATE, PARENT, ACTION and PATH-COST. Algorithms differ only in the selection rule, and are judged on completeness, optimality, time and space in terms of b, d and m.</p>',
    '<p>Graph search removes repeated states but needs memory for the explored set. The size of the reachable state space, not the tree, then bounds the work. Choosing the abstraction (what to keep in a state) can shrink a problem by many orders of magnitude.</p>',
    '<p>Automatically finding good abstractions and problem formulations is still open. Modern planners learn state representations and action models from data, and large language models are used to propose formulations that a classical search then solves exactly.</p>')}
{deep('why the 8 puzzle has exactly 9! ⁄ 2 reachable states', '<p>Read the tiles in row order, ignoring the blank, and count inversions (pairs in the wrong order). A sideways move does not change this order. An up or down move jumps a tile over two others, which changes the number of inversions by 0 or ±2. So the parity of the inversion count never changes. Half of the 9! arrangements have each parity, and every arrangement with the right parity can be reached, so exactly 9! ⁄ 2 = 181,440 states are reachable.</p>')}
{note('Exam questions often ask you to formulate a problem. Always list all four parts: states, actions (with costs), initial state, goal test. Say how big the state space is.', 'exam')}
<h3>A second example: the wedding hall in Puri</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Sanjukta runs a small company in Puri that decorates halls for weddings. On Friday there are three halls on the programme, and she has only one van. The van can carry the arch or the lamps, but not both, because the arch is so long. The flowers have to come out of the cold store last. And her cousin Bikash, who does the driving, has to be back at six.</p>
<p>On Wednesday evening she tries to work it out in her head and gets into a muddle. Her daughter Mitali, who is learning about search problems at college, takes a sheet of paper.</p>
<p>&ldquo;First, what is a snapshot?&rdquo; Mitali asks. Sanjukta begins to list things: where the van is, what is in it, who is helping, what colour the ribbons are, whether the hall manager is in a good mood. Mitali crosses out the ribbons and the manager. &ldquo;Does that change what we can do next?&rdquo; No. What is left: where the van is, what it is carrying, what has already been delivered to which hall, and what time it is. Those are four things, and they fit on one line.</p>
<p>&ldquo;What can we do?&rdquo; Load the arch, load the lamps, load flowers, drive to one of four places, unload. &ldquo;Not in every situation,&rdquo; says Sanjukta. &ldquo;If the arch is in, the lamps don&rsquo;t fit.&rdquo; So the actions get conditions.</p>
<p>&ldquo;When are we finished?&rdquo; Sanjukta says: &ldquo;When everything is hanging and Bikash is home.&rdquo; Mitali writes a goal test: in each hall arch, lamps and flowers, van at home, time not after six.</p>
<p>Then they start to draw. From the depot with an empty van there are three sensible possibilities. After each of them there are four or five more. After three steps the sheet is full. &ldquo;So that&rsquo;s exponential growth,&rdquo; says Mitali. Sanjukta sees something else. In two different places on the sheet there is the same line: van at the depot, empty, arch and lamps in hall 1, eleven o&rsquo;clock. Once they had taken the arch first, once the lamps. &ldquo;I don&rsquo;t have to continue both,&rdquo; she says. &ldquo;From there on it&rsquo;s the same.&rdquo; She makes a cross on one of them. That was the list of explored states, and nobody had explained it to her.</p>
<p>They find a plan that is finished at twenty past five. On Friday it takes until a quarter to six, because at the second hall somebody has locked the back entrance. A locked door was not in the plan. &ldquo;Next time it goes in,&rdquo; says Sanjukta.</p>
<h3>A wrong belief: a faster computer solves the problem</h3>
<p>It sounds logical. If the search takes three hours, one buys a computer that is ten times as fast. Now it takes 18 minutes. With b = 10 that buys you exactly one more level. If the goal lies one step deeper, you are back at three hours. For two steps you would need a computer a hundred times as fast. What really helps is on Sanjukta&rsquo;s sheet of paper: leaving out what does not matter, stating what is not allowed, and crossing out what is there twice.</p>
''', kw=['abstraction', 'formulation', 'inversions', 'parity'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Searching means trying out in your head before anybody gets up. For that you need a snapshot, the actions, a start, a goal and the costs. A node is a slip that says how one got here, and so there can be several nodes for one state. All methods share the same framework and differ only in which slip comes next. They are judged by four questions: does it find anything, is it the cheapest, how long does it take, how much does it have to remember. And with each level the work is multiplied.</p>
{recap([
    'Search is hypothetical reasoning: imagine sequences of actions and look for one that reaches the goal.',
    'A search problem has a <b>state space</b>, <b>actions</b> with costs C(x, a, y) ≥ ε &gt; 0, an <b>initial state</b> and a <b>goal test</b>. Heuristics are optional hints.',
    'A node is a path: STATE, PARENT, ACTION, PATH-COST g(n). The frontier (OPEN) holds paths waiting to be extended.',
    'Tree search can loop on cycles. Graph search keeps an explored set and never expands a state twice.',
    'Algorithms differ only in the <b>selection rule</b>. Judge them by completeness, optimality, time and space, using b, d and m. A full tree to depth d has (b<sup>d+1</sup> − 1) ⁄ (b − 1) nodes.'],
    'chapter 2.1 gives the first two selection rules: breadth first and uniform cost search.')}
<p>Something for today: take something that you do every morning, for example getting out of the house. Write down which four or five things make up the snapshot, which actions there are, and what is not allowed before what. Then look for a state that you can reach in two ways.</p>
{nbcard('search-problems', 'Generate water jug successors, rebuild paths from nodes, and code your own successor function and path cost.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which of these is NOT one of the parts of a search problem?', ['Initial state', 'Goal test', 'Actions', 'A neural network'], 3,
       'Four parts.', 'State space, actions, initial state and goal (plus optional heuristics).')
K.quiz('e', 'In the Romania problem, a state is', ['A road', 'The city you are in', 'The whole map', 'The fuel left'], 1,
       'Abstraction.', 'We keep only the current city and leave out every other detail.')
K.quiz('e', 'The frontier (OPEN set) holds', ['Explored states', 'Paths that are waiting to be extended', 'Goal states only', 'Action costs'], 1,
       'Waiting list.', 'It is the set of leaf nodes available for expansion.')
K.quiz('e', 'What makes one search algorithm different from another in the template?', ['The goal test', 'Which node is taken out of the frontier next', 'The programming language', 'The start state'], 1,
       'The selection rule.', 'The order of selection from OPEN decides everything else.')
K.quiz('m', 'Which state cannot be reached from (0, 0) in the 3 and 4 gallon jug problem?', ['(3, 1)', '(0, 2)', '(1, 2)', '(2, 4)'], 2,
       'The slides name one.', 'Only 14 of the 20 pairs are reachable, and (1, 2) is not one of them.')
K.quiz('m', 'Why can tree search fail to terminate on Romania?', ['Costs are negative', 'Cycles like Arad, Sibiu, Arad, ... are valid paths', 'The map is too big', 'There is no goal'], 1,
       'Going back and forth.', 'Without an explored set the same states repeat for ever.')
K.quiz('m', 'A node stores STATE, PARENT, ACTION and', ['DEPTH-LIMIT', 'PATH-COST', 'HEURISTIC', 'GOAL'], 1,
       'g(n).', 'PATH-COST, written g(n), is the cost from the start to this node.')
K.quiz('m', 'Completeness means', ['It finds the cheapest solution', 'It finds a solution whenever one exists', 'It uses little memory', 'It is fast'], 1,
       'Always finds one.', 'Optimality is the cheapest. Completeness is finding one at all.')
K.quiz('h', 'How many nodes does a full tree with b = 3 and d = 4 have?', ['81', '121', '243', '40'], 1,
       '(3⁵ − 1) ⁄ 2.', '1 + 3 + 9 + 27 + 81 = 121.')
K.quiz('h', 'How many states of the 8 puzzle are reachable from a given start?', ['9!', '9! ⁄ 2', '8!', '2⁹'], 1,
       'Parity.', 'Moves keep the parity of inversions, so exactly half of 9! = 181,440.')
K.quiz('x', 'In the style of an IIT entrance to AI course: in graph search, when is a child NOT added to the frontier?', ['When its cost is high', 'When its state is already in the frontier or the explored set', 'When it is a goal', 'Never'], 1,
       'The two sets.', 'Graph search skips states already seen. Uniform cost and A* may still replace a frontier entry with a cheaper path.')
K.quiz('x', 'In the style of a CMU 15-381 question: which change to a formulation can turn an exponential tree search into a polynomial graph search on a grid?', ['Adding more actions', 'Detecting repeated states', 'Using a deeper goal', 'Removing the goal test'], 1,
       'Paths against cells.', 'A grid has about 2d² cells within d steps but 4<sup>d</sup> paths, so remembering states removes the blow up.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Romania: what is the cost of Arad → Sibiu → Fagaras → Bucharest? Roads 140, 99, 211.', '450', 'Add the three roads.',
       ['140 + 99 = 239.', '239 + 211 = 450.', eq('g = 450')], check=140 + 99 + 211)
K.calc('e', 'Romania: what is the cost of Arad → Sibiu → Rimnicu Vilcea → Pitesti → Bucharest? Roads 140, 80, 97, 101.', '418', 'Add the four roads.',
       ['140 + 80 = 220.', '220 + 97 = 317.', eq('317 + 101 = 418')], check=140 + 80 + 97 + 101)
K.calc('e', 'Jugs of 3 and 4 gallons. How many pairs (gal3, gal4) exist in total?', '20', 'gal3 has 4 values, gal4 has 5.',
       ['gal3 can be 0, 1, 2 or 3: 4 values.', 'gal4 can be 0 to 4: 5 values.', eq('4 × 5 = 20')], check=20)
K.calc('m', 'Jugs: how many states are reachable from (0, 0)?', '14', 'Explore by breadth first.',
       ['Depth 0: (0,0). Depth 1: (3,0), (0,4). Depth 2: (3,4), (0,3), (3,1).', 'Depth 3: (3,3), (0,1). Depth 4: (2,4), (1,0). Depth 5: (2,0), (1,4). Depth 6: (0,2), (3,2).', eq('1 + 2 + 3 + 2 + 2 + 2 + 2 = 14')], check=14)
K.calc('m', 'Jugs: what is the fewest number of actions to get 2 gallons in the 4 gallon jug, starting from (0, 0)?', '6', 'The depth of (0, 2) or (3, 2).',
       ['(0,0) → (3,0) → (0,3) → (3,3) → (2,4) → (2,0) → (0,2).', 'That is 6 actions.', eq('depth of (0, 2) = 6')], check=6)
K.calc('m', 'Nodes in a full tree with b = 10 and d = 5?', '111111', 'Use (b<sup>d+1</sup> − 1) ⁄ (b − 1).',
       ['10⁶ − 1 = 999,999.', 'Divide by 9.', eq('111,111')], check=(10 ** 6 - 1) // 9)
K.calc('m', 'Tree search on an open grid with 4 moves to depth 10. How many nodes?', '1398101', '(4¹¹ − 1) ⁄ 3.',
       ['4¹¹ = 4,194,304.', 'Minus 1 is 4,194,303.', eq('÷ 3 = 1,398,101')], check=(4 ** 11 - 1) // 3)
K.calc('h', 'Cells within 10 moves of a start cell on an open grid (the diamond 2d² + 2d + 1)?', '221', 'd = 10.',
       ['2 × 100 = 200.', '2 × 10 = 20, plus 1.', eq('200 + 20 + 1 = 221')], check=2 * 100 + 20 + 1)
K.calc('h', 'How many states of the 8 puzzle are reachable from a given start?', '181440', '9! ⁄ 2.',
       ['9! = 362,880.', 'Half keep the right parity.', eq('362,880 ⁄ 2 = 181,440')], check=181440)
K.calc('x', 'In the style of a Stanford CS221 exam: at 1 million nodes a second, how many seconds does a full tree search with b = 10, d = 8 take? Use (b<sup>d+1</sup> − 1) ⁄ (b − 1). Round to 1 decimal.', '111.1', 'Count the nodes first.',
       ['(10⁹ − 1) ⁄ 9 = 111,111,111 nodes.', 'Divide by 1,000,000 a second.', eq('≈ 111.1 seconds')], check=111.111111, tol=0.06)

# ---------------------------------------------------------------- assignments
K.assign('succ', 'e', 'Successors of a water jug state',
         '<p>Write <code>jug_successors(gal3, gal4)</code> that returns the sorted list of distinct states (as [gal3, gal4] lists) one action away, for a 3 gallon and a 4 gallon jug. Leave out the state itself if an action does not change it.</p>',
         '''
def jug_successors(gal3, gal4):
    # your code here
    pass
''', [("jug_successors(0, 0)", [[0, 4], [3, 0]]), ("jug_successors(3, 0)", [[0, 0], [0, 3], [3, 4]]), ("jug_successors(2, 4)", [[0, 4], [2, 0], [3, 3], [3, 4]])],
         '''
def jug_successors(gal3, gal4):
    states = []
    states.append([3, gal4])
    states.append([gal3, 4])
    states.append([0, gal4])
    states.append([gal3, 0])
    pour = min(gal3, 4 - gal4)
    states.append([gal3 - pour, gal4 + pour])
    pour = min(gal4, 3 - gal3)
    states.append([gal3 + pour, gal4 - pour])
    result = []
    for s in states:
        if s != [gal3, gal4] and s not in result:
            result.append(s)
    result.sort()
    return result
''', 'List all six actions, then remove repeats and the unchanged state.', '<p>This is the successor function S(x) of the slides for the jug problem.</p>')
K.assign('pathcost', 'm', 'Cost of a path on the Romania map',
         '<p>Write <code>path_cost(path, roads)</code>. roads is a dict like {"Arad-Sibiu": 140, ...} with each road written once in any direction. Return the total cost, or -1 if some step has no road.</p>',
         '''
def path_cost(path, roads):
    # your code here
    pass
''', [("path_cost(['Arad', 'Sibiu', 'Fagaras', 'Bucharest'], {'Arad-Sibiu': 140, 'Sibiu-Fagaras': 99, 'Bucharest-Fagaras': 211})", 450),
      ("path_cost(['Arad', 'Bucharest'], {'Arad-Sibiu': 140})", -1), ("path_cost(['Arad'], {})", 0)],
         '''
def path_cost(path, roads):
    total = 0
    for i in range(len(path) - 1):
        a = path[i]
        b = path[i + 1]
        if a + "-" + b in roads:
            total = total + roads[a + "-" + b]
        elif b + "-" + a in roads:
            total = total + roads[b + "-" + a]
        else:
            return -1
    return total
''', 'Look up each pair in both directions.', '<p>This is g(n), the path cost of the slides.</p>')

K.must('Search problem', 'State space, actions with costs C(x, a, y) ≥ ε &gt; 0, initial state, goal test (a condition). Heuristics are optional.')
K.must('Node', 'STATE, PARENT, ACTION, PATH-COST g(n). Follow PARENT links to rebuild the path.')
K.must('Tree against graph search', 'Tree search can loop on cycles. Graph search keeps an explored set and skips seen states.')
K.must('Four properties', 'Completeness, optimality, time and space, measured with b, d and m. Full tree: (b<sup>d+1</sup> − 1) ⁄ (b − 1) nodes.')
K.must('Water jugs', '14 of 20 states reachable from (0, 0). (1, 2) unreachable. Getting 2 gallons in the 4 gallon jug takes 6 actions.')
K.must('Formulation', 'Search cannot choose the states for you. A good abstraction can shrink the space enormously (8 queens: 1.8 × 10¹⁴ to 2,057).')

T = K.topic(
    slug='search-problems', topic='search-problems', step=(1, 'Intelligence, agents and problems', 'cai-found', 'What AI is, how an agent senses and acts, and how a goal becomes a search problem.', 'School and college'),
    title='Problems as search', short='Problems as search', badge='1.2', minutes=45,
    lead='Turn a goal into a search problem: states, actions, a start and a goal test. Learn what a node, the frontier and the explored set are, and the four properties used to judge every search algorithm.',
    desc='Why search, the holiday example, the formalism with the Romania map and the water jugs, successor functions, nodes, the tree and graph search template, cycles, the selection rule and completeness, optimality, time and space.',
    summary='States, actions, start and goal, nodes and the frontier, tree against graph search, and the four properties of search.',
    keywords=['search problem', 'state space', 'successor function', 'node', 'frontier', 'graph search', 'water jugs', 'Romania'],
    recap='<p>Write a problem as states, actions, a start and a goal test. Every search algorithm keeps a frontier of paths and differs only in which path it extends next.</p>',
    nb={'jugs': 'The successor function of the water jug problem', 'node': 'Search nodes and rebuilding a path'})
