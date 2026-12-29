# Chapter 8.2: STRIPS planning, forward and backward state space search, planning heuristics and sub goals.
# The uploaded slides and transcripts do not cover planning, so this chapter follows Russell and Norvig, AIMA 3rd ed.
# chapter 10 and sections 11.1 to 11.2, Fikes and Nilsson (1971), Sussman (1973), Bonet and Geffner (2001) and
# Hoffmann and Nebel (2001). Every plan and count in it was checked by running the code of this chapter.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('bw', r'''
# Forward (progression) search in the blocks world. A state maps each block to what it sits on.
def moves(state):
    below = set(state.values())                 # blocks with something on top are not clear
    free = [b for b in sorted(state) if b not in below]
    out = []
    for b in free:
        if state[b] != "Table":
            out.append(("MoveToTable(" + b + ", " + state[b] + ")", b, "Table"))
        for y in free:
            if y != b:
                out.append(("Move(" + b + ", " + state[b] + ", " + y + ")", b, y))
    return out

start = {"A": "Table", "B": "Table", "C": "A"}      # the Sussman anomaly
queue = [(start, [])]
seen = [start]
while queue:
    state, plan = queue.pop(0)
    if state["A"] == "B" and state["B"] == "C":   # goal: On(A, B) and On(B, C)
        print("plan:", plan)
        print("states seen:", len(seen))
        break
    for name, b, to in moves(state):
        new = dict(state)
        new[b] = to
        if new not in seen:
            seen.append(new)
            queue.append((new, plan + [name]))
''')

K.code('regress', r'''
# Backward (regression) search, one step: which goal must hold before an action, so the goal holds after it?
def move(b, x, y):
    return {"name": "Move(" + b + ", " + x + ", " + y + ")",
            "pre": {"On(" + b + ", " + x + ")", "Clear(" + b + ")", "Clear(" + y + ")"},
            "add": {"On(" + b + ", " + y + ")"} | ({"Clear(" + x + ")"} if x != "Table" else set()),
            "del": {"On(" + b + ", " + x + ")", "Clear(" + y + ")"}}

def regress(goal, a):
    if not (a["add"] & goal):
        return None                     # not relevant: it achieves no part of the goal
    if a["del"] & goal:
        return None                     # not consistent: it would undo part of the goal
    return (goal - a["add"]) | a["pre"]

goal = {"On(A, B)", "On(B, C)"}
for a in [move("A", "Table", "B"), move("B", "Table", "C"), move("C", "A", "B")]:
    g = regress(goal, a)
    print(a["name"], "->", sorted(g) if g else "not usable")
''')


K.lesson('strips', 'STRIPS: actions with preconditions, add lists and delete lists', f'''
<h3>The recipe card</h3>
<p>A recipe has three parts, even if it does not say so. What you need: two eggs, a warm pan. What you have afterwards: a fried egg. And what you do not have any more: two eggs. No cookbook writes down the third, because everybody knows it. But whoever wants to plan whether there is enough for the cake as well has to know it.</p>
<p>This is how STRIPS describes every action in the world. Three lists. What has to be there beforehand is called the precondition. What is new afterwards is the add list. What is gone afterwards is the delete list.</p>
{src('Fikes and Nilsson, 1971, and Russell and Norvig, AIMA 3rd ed., section 10.1 (4th ed., section 11.1).')}
{wwh('STRIPS describes a state as a set of ground facts, such as On(C, A) and Clear(B). An action schema lists its preconditions (facts that must hold), its add list (facts it makes true) and its delete list (facts it makes false).',
     'Situation calculus needs a theorem prover and frame axioms. STRIPS is a small language where the frame problem disappears and states can be searched directly, which made fast planners possible.',
     'An action can run in state s when every precondition is in s. The new state is (s − delete list) ∪ add list. Any fact not mentioned stays as it was: this is the <b>STRIPS assumption</b>. Facts not listed in a state are false (closed world).')}
<p>And the state of the world is simply a slip of paper with facts on it. &ldquo;C is on A. A is on the table. The top of B is clear.&rdquo; An action crosses out a few lines and writes a few new ones. That is all. What is not on either of the two lists stays as it is. The big frame problem from the last chapter has been solved by an agreement.</p>
{fxs(fx('Applying an action', 'RESULT(s, a) = (s − DEL(a)) ∪ ADD(a), if PRE(a) ⊆ s', 'Delete first, then add.', key=True))}
<p>Delete first, then add. The order matters if the same fact is on both lists. Think of changing the water in a vase: first the old out, then the new in.</p>
<p>Go through the frying with this formula once. On the slip it says: two eggs, pan warm, bread on the table. &ldquo;Fry&rdquo; needs two eggs and a warm pan, both are there, so it is allowed. Now cross out &ldquo;two eggs&rdquo;. Add &ldquo;fried egg&rdquo;. What is left is: pan warm, bread on the table, fried egg. The bread was not mentioned, so it is still there. If you now want to bake a cake and the card for the cake says &ldquo;two eggs&rdquo;, the planner knows immediately that somebody has to go shopping first.</p>
{table(['Domain', 'Action schema (PDDL style)'], [
    ['Blocks world', 'Move(b, x, y): PRE On(b, x) ∧ Clear(b) ∧ Clear(y). ADD On(b, y) ∧ Clear(x). DEL On(b, x) ∧ Clear(y)'],
    ['Blocks world', 'MoveToTable(b, x): PRE On(b, x) ∧ Clear(b). ADD On(b, Table) ∧ Clear(x). DEL On(b, x)'],
    ['Air cargo', 'Fly(p, from, to): PRE At(p, from) ∧ Plane(p) ∧ Airport(from) ∧ Airport(to). ADD At(p, to). DEL At(p, from)'],
    ['Air cargo', 'Load(c, p, a): PRE At(c, a) ∧ At(p, a) ∧ Cargo(c) ∧ Plane(p) ∧ Airport(a). ADD In(c, p). DEL At(c, a)'],
    ['Spare tyre', 'PutOn(t, Axle): PRE Tire(t) ∧ At(t, Ground) ∧ ¬At(Flat, Axle). ADD At(t, Axle). DEL At(t, Ground)']])}
<p>The first two lines are the blocks world, building blocks on a table, moved by a hand that can only ever take one. Read the first as a recipe. &ldquo;Take b from x and put it on y.&rdquo; For that b has to be on x, nothing may be on b, and nothing may be on y. Afterwards b is on y, and x is free. What has gone: b is no longer on x, and y is no longer free.</p>
<p>The words with small letters are gaps. If one fills them in with real blocks, one gets a real action, called a ground action. Why there is a recipe of its own for the table is a small finesse: there is always room for one more on the table. If one treated it like a block, it would be &ldquo;not free&rdquo; after the first block, and nobody could ever put anything down on it again.</p>
{note('PDDL (Planning Domain Definition Language, 1998) is the modern form of STRIPS. It adds types, negative preconditions, equality and more, and is used in the International Planning Competition.', 'tip')}
''', kw=['STRIPS', 'PDDL', 'precondition', 'add list', 'delete list', 'STRIPS assumption', 'action schema', 'ground action'])

K.lesson('search', 'Searching forwards and backwards', f'''
<h3>From the front or from the back</h3>
<p>You are at home and want to be at your grandmother&rsquo;s in the mountains by this evening. You can think from the front: &ldquo;I could go to the bus stop. Or to the garage. Or to the neighbour&rsquo;s. Or have a bath.&rdquo; There are an awful lot of things one could do now, and most of them have nothing to do with Grandma.</p>
<p>Or you can think from the back: &ldquo;To be at Grandma&rsquo;s, I have to take the cable car. For the cable car I have to be at the valley station before six. For that I have to take the train at two.&rdquo; Having a bath does not come up at all.</p>
{src('AIMA 3rd ed., section 10.2.')}
{table(['', 'Forward (progression) search', 'Backward (regression) search'], [
    ['Starts from', 'the initial state', 'the goal'],
    ['A step', 'apply an action whose preconditions hold', 'regress the goal through a relevant action'],
    ['Branching', 'every applicable action, often many irrelevant ones', 'only actions that achieve part of the goal'],
    ['Search nodes', 'complete states', 'sets of goal facts (partial descriptions)'],
    ['Heuristics', 'easy to compute from a full state', 'harder, since nodes are sets of states']])}
<p>Both are search. Forwards one looks at whole worlds, and with each one asks what is possible. Backwards one looks at wishes, and with each one asks what could fulfil them.</p>
{fxs(fx('Regression', 'g′ = (g − ADD(a)) ∪ PRE(a)', 'a is <b>relevant</b> if it adds some fact of g, and <b>consistent</b> if it deletes none.', key=True))}
<p>The formula describes one step backwards. Take the wish list. Choose an action that fulfils at least one of the wishes and does not ruin any of the others. Cross out what it fulfils. Write down what it needs itself. That is the new wish list, the one for the moment before.</p>
{viz('strips', mode='bfs')}
<p>In the animation you see how the planner builds a tower. At the beginning C is on A, and B is standing next to it. The goal is A on B on C. Watch the slip of paper at each step: which lines disappear, which are added.</p>
{code('bw')}
<p>The program searches forwards, level by level, as with breadth-first search in chapter 2.1. In doing so it sees 13 different worlds. That is all there are with three blocks, so it has looked at each one. The plan has three moves: C onto the table, B onto C, A onto B.</p>
{code('regress')}
<p>And here is one step backwards for three possible actions. The first is good: before putting A on B, A has to be on the table, both must be free, and B must already be on C. That is a sensible wish list. With the third the answer is &ldquo;not usable&rdquo;, for it brings nothing that was wanted. The second is interesting.</p>
{note('Regressing On(A, B) ∧ On(B, C) through Move(B, Table, C) gives a goal with both On(A, B) and Clear(B), which no state can satisfy. Backward planners need extra rules (state constraints) to throw such goals away early.', 'warn')}
<p>&ldquo;On(A, B)&rdquo; and &ldquo;Clear(B)&rdquo; are both on the list. A is on B, and nothing is on B. No world can fulfil that. But the planner does not notice, it only sees two lines. One has to explain to it separately that they do not go together. This is the price of thinking in wishes: one can wish for things that do not exist.</p>
<p>That is why most successful planners today search forwards after all. A world is always possible. And against the huge number of actions there is a remedy.</p>
''', kw=['forward search', 'progression', 'backward search', 'regression', 'relevant action', 'consistent action'])

K.lesson('heur', 'Heuristics for planning', f'''
<h3>A lazier world</h3>
<p>The remedy is a good estimate, as with A*. But who makes it? With Romania somebody had measured the straight line. A planner that is to be able to handle every task cannot wait for anybody to measure something for it. It has to find its estimate itself, from the recipe cards.</p>
{src('AIMA 3rd ed., section 10.2.3, and Hoffmann and Nebel, 2001 (the FF planner).')}
{wwh('Planning heuristics are made automatically from the action schemas by relaxing the problem: removing some of its rules so that it becomes easy to solve. The cost of the relaxed plan estimates the real cost.',
     'Without a heuristic, forward search tries every applicable action. With a good one, planners like FF and Fast Downward solve problems with thousands of actions.',
     'Ignore preconditions: every action can always run, so count how many actions are needed to make each goal fact true. Ignore delete lists: actions never undo anything, so facts only grow, and a relaxed plan can be found fast. The length of that relaxed plan is the heuristic.')}
<p>You already know the trick from chapter 3.2: make the task easier by forgetting a rule, and solve the easy one. What one can forget here is easy to see. There are three lists on each card.</p>
{table(['Relaxation', 'Heuristic', 'Admissible'], [
    ['Ignore preconditions', 'number of unsatisfied goal facts (when each action adds one goal fact), or a set cover', 'Yes in its exact form, the set cover version is hard to compute exactly'],
    ['Ignore delete lists', 'h<sup>+</sup>, the cost of the best relaxed plan', 'Yes, but finding h<sup>+</sup> is NP-hard'],
    ['Ignore delete lists, greedy relaxed plan', 'h<sup>FF</sup> (FF planner)', 'No, but very informative'],
    ['Sub goal independence', 'sum (or max) of the costs of the goals solved one at a time', 'Max is admissible, sum is not']])}
<p>If one forgets the first, everything can be done immediately. Then one only has to count the wishes that are still open. That is quick, but it is a very rough estimate.</p>
<p>If one forgets the third, nothing ever gets used up. That is a wonderful world. You fry two eggs and still have two eggs. You lend out your bike and still have it. Everything one has ever reached stays. In this world one can never do anything wrong, one can only collect. And that is why planning is much easier there. How many steps it takes in the wonderful world is an astonishingly good estimate of how many it takes in the real one.</p>
<p>What does one do with such an estimate? The same as with A*. In every world the planner has several dozen actions to choose from. For each it calculates how far it would still be in the wonderful world, and it goes on with the one that promises the least. In this way it is led past thousands of useless actions without anybody having told it what is useful. It is the same idea as Manhattan distance with the sliding tiles, only that here the machine has invented the distance itself.</p>
{steps('Heuristics for the Sussman anomaly (true cost 3)', [
    'Unsatisfied goals: On(A, B) and On(B, C). Ignore preconditions: h = 2.',
    'Ignore delete lists: MoveToTable(C, A) gives Clear(A). Move(A, Table, B) gives On(A, B). Clear(B) is never deleted, so Move(B, Table, C) still runs and gives On(B, C).',
    'Relaxed plan length: 3.',
    eq('h = 2 with ignore preconditions, h<sup>+</sup> = 3 with ignore delete lists, true cost 3')])}
<p>Work it out for our three blocks. Without preconditions: two wishes are open, so 2. Without the third list: C has to get off A, that is one. A onto B, two. And B onto C, three. In the wonderful world B is still free, even though A is already on it. The estimate is 3, and 3 is right.</p>
''', kw=['planning heuristic', 'relaxation', 'ignore preconditions', 'ignore delete lists', 'h plus', 'FF', 'sub goal independence'])

K.lesson('subgoal', 'Sub goals and the Sussman anomaly', f'''
<h3>One thing after another, and why that goes wrong</h3>
<p>When a task is big, one splits it up. &ldquo;First the kitchen, then the bathroom.&rdquo; That works splendidly, as long as the parts leave each other alone. &ldquo;First hang up the curtains, then paint the ceiling&rdquo; does not work, although each half on its own is perfectly simple.</p>
{src('Sussman, 1975, and AIMA 3rd ed., section 10.4.4.')}
{wwh('A conjunctive goal such as On(A, B) ∧ On(B, C) has sub goals. A <b>linear</b> (non interleaved) planner solves the sub goals one at a time, in some order, and puts the plans one after the other. The original STRIPS planner worked this way with a goal stack.',
     'Splitting a goal into parts makes each part easy. If the parts do not interact (they are independent), this is fast and gives a good plan.',
     'Pick a sub goal, plan for it from the current state, run the plan, then move to the next sub goal. If a later plan undoes an earlier sub goal (clobbers it), go back and achieve it again.')}
<p>The first planner worked like this, one wish after another. And then somebody at the Massachusetts Institute of Technology found a problem with three blocks at which it fails. It is called the Sussman anomaly, and it is probably the smallest difficult problem in the history of the field.</p>
<p>Everyday life is full of it. You want to have a tidy desk and an empty in-tray. If you tidy the desk first, you will have it full of paper again as soon as you go through the in-tray. If you go through the in-tray first, you cannot find any room on the desk. So one clears half the desk, goes through the letters, and then tidies the rest. Nobody would describe this as an anomaly. One simply does it.</p>
{steps('The Sussman anomaly: start C on A, A and B on the table. Goal On(A, B) ∧ On(B, C)', [
    'Order 1, On(A, B) first: move C to the table, put A on B. Now B is under A. To get On(B, C), A must come off B, which undoes On(A, B).',
    'Order 2, On(B, C) first: put B on C. Now A is under C, which is under B. To get On(A, B), C must come off A, so B must come off C first, which undoes On(B, C).',
    'Either order undoes the first sub goal. A linear planner without going back gives a longer plan than needed (5 or 7 actions here).',
    'The best plan interleaves the two sub goals: MoveToTable(C, A) (for On(A, B)), Move(B, Table, C) (for On(B, C)), Move(A, Table, B) (for On(A, B)).',
    eq('sub goals interact, so plans for them must be interleaved: 3 actions')])}
<p>Do it with three books. The first lies on the table, on top of it the third, and beside it the second. You want: first on second, second on third. Two wishes.</p>
<p>Begin with &ldquo;first on second&rdquo;. Put the third aside, put the first on the second. Wish fulfilled. Now &ldquo;second on third&rdquo;. But the first is on top of the second. So take it down again. The first wish is broken.</p>
<p>Begin with &ldquo;second on third&rdquo;. Put it on, wish fulfilled. Now &ldquo;first on second&rdquo;. But the first is right at the bottom, under both. So take everything down. Broken as well.</p>
<p>The right plan begins with the first half of the first wish, then does the whole of the second, and then the second half of the first. One has to interleave them. Whoever says &ldquo;one thing after another, please&rdquo; cannot find it.</p>
{viz('strips', mode='sub')}
<p>Try both orders in the animation, tips two and three, and compare the number of moves with the first tip. Then the fourth: if all three are standing on the table from the start, then it works perfectly one after another, provided one builds from the bottom. The wishes themselves are the same. Whether they get in each other&rsquo;s way depends on the beginning.</p>
''', kw=['sub goal', 'linear planning', 'goal stack', 'Sussman anomaly', 'interleaving', 'clobbering', 'independent sub goals'])

K.lesson('maths', 'The maths: how big planning problems are', f'''
<h3>How many worlds there are with a few blocks</h3>
{fxs(
    fx('Ground actions in the blocks world with n blocks', 'n(n − 1) MoveToTable + n(n − 1) Move from the table + n(n − 1)(n − 2) Move between blocks', 'n = 3: 6 + 6 + 6 = 18. n = 4: 12 + 12 + 24 = 48.', key=True),
    fx('States of the blocks world', '1, 3, 13, 73, 501, ... for n = 1, 2, 3, 4, 5', 'The ways to arrange n named blocks into stacks. It grows faster than n!.'),
    fx('Complexity', 'PlanSAT (is there any plan?) is PSPACE-complete for STRIPS', 'Bylander, 1994. Bounded PlanSAT (is there a plan of length ≤ k?) is also PSPACE-complete in general, and NP-complete for many restricted forms.'))}
<p>With three blocks there are 18 possible moves on paper and 13 worlds. With five there are 501, with ten more than 50 million. And these are building blocks, nothing complicated. That is the second box, and it explains why nobody gets by without an estimate.</p>
<p>The third says it is PSPACE-complete. That is one class more difficult than the seating plans of step 5. The reason is that a plan can be very long. With seating plans one can at least check the answer quickly. With a plan it may be that the shortest one has more steps than one can ever write down.</p>
{steps('Worked example: regress On(A, B) through Move(A, Table, B)', [
    'ADD = {On(A, B)}, so the action is relevant. DEL = {On(A, Table), Clear(B)} does not touch the goal, so it is consistent.',
    'g − ADD = { }.',
    'Add PRE = {On(A, Table), Clear(A), Clear(B)}.',
    eq('g′ = On(A, Table) ∧ Clear(A) ∧ Clear(B)')])}
<p>One step backwards by hand. What does the action bring? A on B, exactly that was wanted. Does it destroy anything that is on the list? No, there is nothing else on it. So cross out the wish and write down the three preconditions.</p>
''', kw=['number of ground actions', 'blocks world states', 'PSPACE', 'Bylander', 'regression worked example'])

K.lesson('compare', 'Ways to plan with STRIPS actions', f'''
<h3>Five planners at one table</h3>
{versus('Planning algorithms', ['', 'Forward search + heuristic', 'Backward search', 'Linear sub goal planning', 'Partial order planning (8.3)', 'GraphPlan and SATPlan'], [
    ['Searches over', 'states', 'goal sets', 'sub goals, one at a time', 'partial plans', 'a planning graph, or a SAT formula'],
    ['Handles interacting sub goals', 'Yes', 'Yes', 'No (gives long plans or fails)', 'Yes', 'Yes'],
    ['Plan form', 'sequence', 'sequence', 'sequence', 'partial order: flexible', 'sequence of parallel steps'],
    ['Strength', 'Fastest today (FF, Fast Downward)', 'Few relevant actions', 'Simple', 'Least commitment, easy to explain', 'Good for plans with parallel actions'],
    ['Weakness', 'Many irrelevant actions without a heuristic', 'Goal sets can be impossible', 'Incomplete for interacting goals', 'Slower than heuristic state search', 'Large graphs or formulas']],
    'heuristic forward search is the usual choice today. Partial order planning still matters when a flexible plan is needed, for example when people or several robots carry out the steps.')}
<p>Whoever is not sure takes forward search with a good estimate. That has won most of the competitions in the last twenty years. Whoever wants to know what can happen at the same time takes the fourth, that is the next chapter. And the third is only for tasks whose parts leave one another in peace.</p>
{scene('Planning in practice', '<p>NASA\'s Remote Agent planned and controlled the Deep Space 1 spacecraft in 1999. The Mars rovers use planning tools to build each day\'s list of actions. Logistics companies, video games (the F.E.A.R. game used STRIPS style goal planning for its enemies) and cloud systems that set up servers all use STRIPS style planners.</p>')}
<p>The example with the computer game is worth a moment. In other games the enemies follow a fixed script. In this one they had about a dozen recipe cards: open the door, climb through the window, take cover, shoot. And a wish: the player should be gone. If the player held the door shut, they planned again and came through the window. Nobody had programmed that. Players thought that these opponents were talking to each other.</p>
''', kw=['comparison', 'FF', 'Fast Downward', 'GraphPlan', 'SATPlan', 'Remote Agent', 'goal oriented action planning'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the egg to the space probe</h3>
{ladder(
    '<p>Each action is a card: "you need these things", "you get these things", "you lose these things". A planner chains cards from where you are to what you want.</p>',
    '<p>STRIPS states are sets of facts. RESULT(s, a) = (s − DEL) ∪ ADD. Forward search uses full states, backward search regresses goals through relevant actions. Heuristics come from relaxations. Linear sub goal planning fails on the Sussman anomaly.</p>',
    '<p>Planning with STRIPS is PSPACE-complete. The planning graph (Blum and Furst, 1995) gives admissible heuristics with mutual exclusion links. Landmarks (facts every plan must make true) and abstraction heuristics such as pattern databases power modern optimal planners.</p>',
    '<p>Current research: learning heuristics and generalised policies with neural networks, planning with large language models checked by a classical planner, and temporal and numeric planning (PDDL 2.1) for real time and resources.</p>')}
<h3>A second example: the sweet-seller&rsquo;s van in Cuttack</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every morning Bikash drives a small van through Cuttack and delivers sweets to four tea stalls. The boxes are stacked one on top of another, for there is only a narrow space behind the driver. One stack against the wall, room for a second, and a folding table that he can put up outside. He can only ever lift one box.</p>
<p>On this morning the boxes are in the wrong order. At the bottom of the stack is the box for Station Road, on top of it the one for the river. The one for the market is standing by itself. He is going to Station Road first, then to the market, then to the river. So Station Road has to be at the top, below it the market, at the bottom the river.</p>
<p>&ldquo;Station Road on top of the market,&rdquo; he says to himself and begins. He puts the river to one side, takes Station Road and puts it on the market. Good, half done. &ldquo;And now the market on top of the river.&rdquo; He puts his hands on the market box and stops. Station Road is standing on it. He takes it down again.</p>
<p>&ldquo;Then the other way round.&rdquo; He puts everything back as it was, takes the market and puts it on the river. That was one move, wonderful. &ldquo;And now Station Road on top of the market.&rdquo; Station Road is right at the bottom. Under both. He takes everything apart again. The tea has long since been waiting at the first stall.</p>
<p>His wife Sabita has been watching from the door. &ldquo;You always want to finish something first,&rdquo; she says. &ldquo;But you are finished if you&rsquo;ve finished one thing.&rdquo; &ldquo;No,&rdquo; says Sabita. &ldquo;Then you&rsquo;ve finished one thing.&rdquo; She comes over. &ldquo;What has to be at the very bottom at the end?&rdquo; &ldquo;The river.&rdquo; &ldquo;Is it at the bottom?&rdquo; &ldquo;No, it&rsquo;s on top of Station Road.&rdquo; &ldquo;Then put it on its own. That&rsquo;s not a wish of yours, I know. Do it anyway.&rdquo; He puts the river box down. &ldquo;And what comes on top of that?&rdquo; &ldquo;The market.&rdquo; He puts it there. &ldquo;And then?&rdquo; Three moves.</p>
<p>On the way he thinks about it. None of the two wishes was fulfilled after the first move. After the second, one was. If somebody had asked him after the first how far he had got, he would have had to say: &ldquo;Not at all.&rdquo; And yet it was the most important one.</p>
<p>In the evening he sticks a sheet of paper on the inside of the van door. There are three columns for each action: what has to be the case beforehand, what is the case afterwards, what is no longer the case. In the third column next to &ldquo;put box on box&rdquo; it says: &ldquo;You can&rsquo;t get at the lower one any more.&rdquo; Sabita reads it. &ldquo;You knew that already.&rdquo; &ldquo;Yes,&rdquo; says Bikash. &ldquo;But not at seven in the morning.&rdquo;</p>
<h3>A wrong belief: a good plan gets a little closer to the goal with every step</h3>
<p>That would be nice. But often one has to take something apart that is already right, or do something that nobody wished for. Whoever only counts how many wishes have been fulfilled judges the first move of the best plan as useless. This is the climber from chapter 4.1, who does not want to go down. That is why the estimate without the third list is so much better than simply counting. It knows that C has to get out of the way, although nobody ever wished for that.</p>
''', kw=['planning graph', 'landmarks', 'pattern databases', 'generalised planning', 'LLM planning'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>An action has three lists: what must be there beforehand, what is new afterwards, what is gone afterwards. Everything else stays. One can search from the beginning or from the goal, and today most people search from the beginning with an estimate that the planner gets from a simpler world in which nothing is ever used up. If one works through wishes strictly one after another, one can fail with three blocks, because the wishes get in each other&rsquo;s way. Then the steps have to be interleaved.</p>
{recap([
    'STRIPS: states are sets of ground facts, actions have preconditions, an add list and a delete list. Facts not mentioned stay the same.',
    'Forward search applies actions to states. Backward search regresses goals: g′ = (g − ADD) ∪ PRE through relevant, consistent actions.',
    'Heuristics come from relaxed problems: ignore preconditions, ignore delete lists (h<sup>+</sup>, h<sup>FF</sup>), sub goal independence.',
    'Solving sub goals one at a time fails when they interact. The Sussman anomaly needs the steps for On(A, B) and On(B, C) to be interleaved.',
    'STRIPS planning is PSPACE-complete, yet heuristic planners solve large real problems.'],
    'chapter 8.3 plans with partial orders: add steps only as needed, link them, and order them only when they clash.')}
<p>Something for today: lay three books as in the anomaly and look for the plan with three moves. Then write a recipe card with all three lists for something in your household, such as &ldquo;load the dishwasher&rdquo;. The third list is the one that gives you something to think about.</p>
{nbcard('strips-planning', 'Run forward search on the Sussman anomaly and regress a goal through actions, then write action application, regression and a blocks world planner yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'In STRIPS, applying action a in state s gives', ['s ∪ ADD(a)', '(s − DEL(a)) ∪ ADD(a)', 's − ADD(a)', 'PRE(a)'], 1,
       'Delete, then add.', 'Facts not in the lists stay.')
K.quiz('e', 'The STRIPS assumption says', ['every action is possible', 'facts not mentioned in the effects stay unchanged', 'the goal is one fact', 'there are no variables'], 1,
       'The frame problem.', 'Only listed facts change.')
K.quiz('e', 'Move(b, x, y) in the blocks world needs', ['On(b, x), Clear(b), Clear(y)', 'On(b, y)', 'Clear(x)', 'Holding(b)'], 0,
       'b must be free and y must be free.', 'b sits on x, nothing is on b, nothing is on y.')
K.quiz('e', 'Forward planning search is also called', ['regression', 'progression', 'resolution', 'unification'], 1,
       'It moves forward in time.', 'From the initial state to the goal.')
K.quiz('m', 'An action is relevant for goal g in backward search if', ['its preconditions hold', 'it adds at least one fact of g', 'it deletes a fact of g', 'it has no effects'], 1,
       'It helps.', 'And it must also not delete any fact of g.')
K.quiz('m', 'The ignore delete lists heuristic assumes', ['actions have no preconditions', 'actions never make a fact false', 'there is one goal', 'plans have length 1'], 1,
       'Facts only grow.', 'The relaxed problem is much easier.')
K.quiz('m', 'In the Sussman anomaly, the shortest plan has how many actions?', ['2', '3', '4', '5'], 1,
       'Interleave.', 'MoveToTable(C, A), Move(B, Table, C), Move(A, Table, B).')
K.quiz('m', 'Why does solving sub goals one at a time fail on the Sussman anomaly?', ['There are too many blocks', 'The plan for one sub goal undoes the other, in either order', 'The goal is impossible', 'STRIPS cannot express it'], 1,
       'Clobbering.', 'The sub goals interact.')
K.quiz('h', 'The number of unsatisfied goal facts is admissible when', ['always', 'each action adds at most one goal fact and none is deleted', 'never', 'actions have no preconditions'], 1,
       'One action, one goal.', 'Then at least that many actions are needed.')
K.quiz('h', 'Planning with STRIPS (is there any plan?) is', ['polynomial', 'NP-complete', 'PSPACE-complete', 'undecidable'], 2,
       'Bylander 1994.', 'Plans can be exponentially long.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: regressing On(A, B) ∧ On(B, C) through Move(B, Table, C) gives a goal containing On(A, B) and Clear(B). What should a backward planner do?', ['Keep it, it is fine', 'Prune it: no state has A on B and B clear', 'Add On(B, A)', 'Regress again through the same action'], 1,
       'State constraints.', 'Something on B means B is not clear.')
K.quiz('x', 'In the style of an MIT 6.034 exam: which heuristic is admissible for STRIPS planning in general?', ['h<sup>FF</sup>', 'h<sup>+</sup> (optimal relaxed plan cost, ignoring delete lists)', 'the sum of sub goal costs', 'the number of facts in the state'], 1,
       'Relaxed problems give lower bounds when solved optimally.', 'h<sup>FF</sup> is greedy and may overestimate, and the sum double counts shared steps.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Ground MoveToTable actions for 3 blocks: n(n − 1).', '6', '3 × 2.',
       ['b has 3 choices.', 'x is another block: 2 choices.', eq('6')], check=6)
K.calc('e', 'How many unsatisfied goal facts in the Sussman start (goal On(A, B) ∧ On(B, C))?', '2', 'Neither holds yet.',
       ['On(A, B) is false.', 'On(B, C) is false.', eq('2')], check=2)
K.calc('e', 'How many facts does the regressed goal (g − ADD) ∪ PRE have for g = On(A, B), a = Move(A, Table, B)?', '3', 'g − ADD is empty.',
       ['g − {On(A, B)} = { }.', 'PRE = On(A, Table), Clear(A), Clear(B).', eq('3 facts')], check=3)
K.calc('m', 'All ground actions for 3 blocks (MoveToTable, Move from table, Move between blocks).', '18', '6 + 6 + 6.',
       ['MoveToTable: 3 × 2 = 6. From the table: 3 × 2 = 6.', 'Between blocks: 3 × 2 × 1 = 6.', eq('18')], check=18)
K.calc('m', 'The same for 4 blocks.', '48', '12 + 12 + 24.',
       ['4 × 3 = 12 and 12.', '4 × 3 × 2 = 24.', eq('48')], check=48)
K.calc('m', 'Forward breadth first search on the Sussman anomaly. How many blocks world states exist for 3 blocks?', '13', 'All arrangements of 3 named blocks into stacks.',
       ['All on the table: 1. One stack of 2 and one alone: 6.', 'One stack of 3: 3! = 6.', eq('1 + 6 + 6 = 13')], check=13)
K.calc('h', 'How many states does the blocks world with 4 blocks have?', '73', 'Count by stack shapes.',
       ['All alone: 1. One pair, two alone: 6 × 2 = 12. Two pairs: 3 × 4 = 12.', 'A tower of 3 and one alone: 4 × 6 = 24. A tower of 4: 24.', eq('1 + 12 + 12 + 24 + 24 = 73')], check=73)
K.calc('h', 'Linear planning on the Sussman anomaly with On(A, B) first gave 5 actions. How many more than the shortest plan?', '2', '5 − 3.',
       ['Linear plan: 5 actions.', 'Shortest plan: 3.', eq('2 wasted actions')], check=2)
K.calc('h', 'The ignore delete lists heuristic h<sup>+</sup> for the Sussman start.', '3', 'Find the shortest relaxed plan.',
       ['MoveToTable(C, A) gives Clear(A). Move(A, Table, B) gives On(A, B), and Clear(B) is not deleted.', 'Move(B, Table, C) gives On(B, C). Two actions cannot add both goals and Clear(A).', eq('h<sup>+</sup> = 3')], check=3)
K.calc('x', 'In the style of a Stanford CS221 problem: air cargo with 2 planes, 2 cargo items and 3 airports. How many ground Fly(p, from, to) actions with from ≠ to?', '12', 'p, then an ordered pair of airports.',
       ['2 planes.', 'Ordered pairs of different airports: 3 × 2 = 6.', eq('2 × 6 = 12')], check=12)

# ---------------------------------------------------------------- assignments
K.assign('apply', 'e', 'Apply a STRIPS action',
         '<p>A state is a Python set of fact strings. An action is a dictionary with sets "pre", "add" and "del". Write <code>apply(state, action)</code>: return None if some precondition is missing, else the new state (delete first, then add).</p>',
         '''
def apply(state, action):
    # your code here
    pass
''', [("sorted(apply({'On(C, A)', 'On(A, Table)', 'On(B, Table)', 'Clear(C)', 'Clear(B)'}, {'pre': {'On(C, A)', 'Clear(C)'}, 'add': {'On(C, Table)', 'Clear(A)'}, 'del': {'On(C, A)'}}))",
       ['Clear(A)', 'Clear(B)', 'Clear(C)', 'On(A, Table)', 'On(B, Table)', 'On(C, Table)']),
      ("apply({'On(A, Table)'}, {'pre': {'Clear(A)'}, 'add': set(), 'del': set()})", None),
      ("sorted(apply({'P', 'Q'}, {'pre': {'P'}, 'add': {'R'}, 'del': {'P'}}))", ['Q', 'R'])],
         '''
def apply(state, action):
    for p in action["pre"]:
        if p not in state:
            return None
    new = set(state)
    for d in action["del"]:
        new.discard(d)
    for a in action["add"]:
        new.add(a)
    return new
''', 'Check every precondition. Then copy the state, remove the delete list and add the add list.', '<p>Test 1 is MoveToTable(C, A) in the Sussman start.</p>')
K.assign('regress', 'm', 'Regress a goal through an action',
         '<p>Write <code>regress(goal, action)</code> with sets as in the last task. Return None if the action is not relevant (adds nothing in the goal) or not consistent (deletes something in the goal). Otherwise return (goal − add) ∪ pre.</p>',
         '''
def regress(goal, action):
    # your code here
    pass
''', [("sorted(regress({'On(A, B)', 'On(B, C)'}, {'pre': {'On(A, Table)', 'Clear(A)', 'Clear(B)'}, 'add': {'On(A, B)'}, 'del': {'On(A, Table)', 'Clear(B)'}}))",
       ['Clear(A)', 'Clear(B)', 'On(A, Table)', 'On(B, C)']),
      ("regress({'On(A, B)'}, {'pre': {'X'}, 'add': {'Y'}, 'del': set()})", None),
      ("regress({'P', 'Q'}, {'pre': {'R'}, 'add': {'P'}, 'del': {'Q'}})", None),
      ("sorted(regress({'P'}, {'pre': {'R', 'S'}, 'add': {'P'}, 'del': set()}))", ['R', 'S'])],
         '''
def regress(goal, action):
    if len(goal & action["add"]) == 0:
        return None
    if len(goal & action["del"]) > 0:
        return None
    return (goal - action["add"]) | action["pre"]
''', 'Use set intersection (&) to test relevance and consistency, then set difference and union.', '<p>Test 3: the action adds P but deletes Q, which the goal also needs, so it cannot be the last step.</p>')
K.assign('bwplan', 'h', 'A blocks world planner',
         '<p>A state is a dictionary from block to what it sits on ("Table" or another block). Write <code>plan_blocks(start, goal)</code> that returns a shortest list of moves as (block, to) pairs, using breadth first search. A move picks a clear block and puts it on the table (if it is not there already) or on another clear block. goal is a dictionary of required On facts.</p>',
         '''
def plan_blocks(start, goal):
    # your code here
    pass
''', [("len(plan_blocks({'A': 'Table', 'B': 'Table', 'C': 'A'}, {'A': 'B', 'B': 'C'}))", 3),
      ("plan_blocks({'A': 'Table', 'B': 'Table'}, {'A': 'B'})", [('A', 'B')]),
      ("plan_blocks({'A': 'B', 'B': 'Table'}, {'A': 'B'})", []),
      ("len(plan_blocks({'A': 'B', 'B': 'C', 'C': 'Table'}, {'C': 'B', 'B': 'A'}))", 3)],
         '''
def plan_blocks(start, goal):
    queue = [(start, [])]
    seen = [start]
    while queue:
        state, plan = queue.pop(0)
        done = True
        for b in goal:
            if state[b] != goal[b]:
                done = False
        if done:
            return plan
        below = set(state.values())
        free = []
        for b in sorted(state):
            if b not in below:
                free.append(b)
        for b in free:
            targets = []
            if state[b] != "Table":
                targets.append("Table")
            for y in free:
                if y != b:
                    targets.append(y)
            for to in targets:
                new = dict(state)
                new[b] = to
                if new not in seen:
                    seen.append(new)
                    queue.append((new, plan + [(b, to)]))
    return None
''', 'A block is clear if no block sits on it. Keep a queue of (state, plan) and a list of seen states.', '<p>Test 4 turns a tower upside down. At the start A is on top and C is at the bottom. The goal puts C on B and B on A, so A must end at the bottom. The shortest plan has three moves: A to the table, B onto A, then C onto B.</p>')

K.must('STRIPS', 'State = set of facts. Action = PRE, ADD, DEL. RESULT = (s − DEL) ∪ ADD. Unmentioned facts stay.')
K.must('Regression', 'g′ = (g − ADD) ∪ PRE, for actions that add part of g and delete none of it.')
K.must('Heuristics', 'Ignore preconditions, ignore delete lists (h<sup>+</sup> admissible, h<sup>FF</sup> greedy), sub goal independence.')
K.must('Sussman anomaly', 'C on A, goal A on B and B on C. Either sub goal order undoes the other. Shortest plan 3: C to table, B on C, A on B.')
K.must('Complexity', 'STRIPS planning is PSPACE-complete. Blocks world states: 13 for 3 blocks, 73 for 4.')

T = K.topic(
    slug='strips-planning', topic='strips-planning', step=(8, 'Planning', 'cai-planning', 'Find a sequence of actions with logic: situation calculus, deductive planning, STRIPS, sub goals and partial order planning.', 'College'),
    title='STRIPS planning and sub goals', short='STRIPS and sub goals', badge='8.2', minutes=50,
    lead='Describe actions by what they need, add and delete, and search for plans forwards and backwards. Build planning heuristics by relaxing the problem, and see with the Sussman anomaly why solving sub goals one at a time can fail.',
    desc='STRIPS states and action schemas, the STRIPS assumption, PDDL, the blocks world, air cargo and spare tyre domains, forward progression and backward regression search, relevant and consistent actions, heuristics from relaxations, linear sub goal planning, the Sussman anomaly and interleaving, and the complexity of planning.',
    summary='STRIPS actions, forward and backward search, planning heuristics, sub goals and the Sussman anomaly.',
    keywords=['STRIPS', 'PDDL', 'blocks world', 'progression', 'regression', 'planning heuristic', 'sub goal', 'Sussman anomaly', 'linear planning'],
    recap='<p>STRIPS: (s − DEL) ∪ ADD. Search forwards or backwards with relaxed heuristics. Interacting sub goals must be interleaved.</p>',
    nb={'bw': 'Forward search on the Sussman anomaly', 'regress': 'Regressing a goal through actions'})
