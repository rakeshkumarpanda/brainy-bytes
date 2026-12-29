# Chapter 5.2: backtracking search for CSPs. Source: slide Set 4, slides 5 to 7 (backtracking, minimum remaining
# values, the degree heuristic with SA first, least constraining value with WA = red and NT = green, forward
# checking and constraint propagation, MAC) and the class of 8 February 2026. Commutativity, backjumping,
# conflict directed backjumping and no good learning follow Russell and Norvig, AIMA 4th ed., section 6.3.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('plain', r'''
# Plain backtracking on the map of Australia, fixed order and fixed colour order.
order = ["WA", "NT", "NSW", "Q", "SA", "V", "T"]
neighbours = {"WA": ["NT", "SA"], "NT": ["WA", "SA", "Q"], "SA": ["WA", "NT", "Q", "NSW", "V"],
              "Q": ["NT", "SA", "NSW"], "NSW": ["Q", "SA", "V"], "V": ["SA", "NSW"], "T": []}
colours = ["red", "green", "blue"]
tries = 0

def backtrack(assignment):
    global tries
    if len(assignment) == len(order):
        return assignment
    var = order[len(assignment)]               # next variable in the fixed order
    for c in colours:
        tries = tries + 1
        clash = False
        for n in neighbours[var]:
            if assignment.get(n) == c:
                clash = True
        if not clash:
            assignment[var] = c
            result = backtrack(assignment)
            if result is not None:
                return result
            del assignment[var]                # undo and try the next colour
            print("backtrack: undo", var, "=", c)
    return None

print(backtrack({}))
print("colours tried:", tries)
''')

K.code('mrvfc', r'''
# Backtracking with MRV (fewest values left) and forward checking on the same map.
neighbours = {"WA": ["NT", "SA"], "NT": ["WA", "SA", "Q"], "SA": ["WA", "NT", "Q", "NSW", "V"],
              "Q": ["NT", "SA", "NSW"], "NSW": ["Q", "SA", "V"], "V": ["SA", "NSW"], "T": []}

def solve(assignment, domains):
    if len(assignment) == len(neighbours):
        return assignment
    # MRV: the unassigned variable with the fewest values left (ties: most neighbours)
    best = None
    for v in neighbours:
        if v not in assignment:
            if best is None or len(domains[v]) < len(domains[best]) or \
               (len(domains[v]) == len(domains[best]) and len(neighbours[v]) > len(neighbours[best])):
                best = v
    for c in domains[best]:
        new_domains = {}
        for v in domains:
            new_domains[v] = list(domains[v])
        new_domains[best] = [c]
        dead = False
        for n in neighbours[best]:              # forward checking
            if n not in assignment and c in new_domains[n]:
                new_domains[n].remove(c)
                if len(new_domains[n]) == 0:
                    dead = True
        print("choose", best, "=", c, " dead end" if dead else "")
        if not dead:
            assignment[best] = c
            result = solve(assignment, new_domains)
            if result is not None:
                return result
            del assignment[best]
    return None

start = {}
for v in neighbours:
    start[v] = ["red", "green", "blue"]
print(solve({}, start))
''')

K.lesson('idea', 'Backtracking search', f'''
<h3>The puzzle with 48 pieces</h3>
<p>A child is putting together a jigsaw puzzle. She takes a piece, it fits, she carries on. The fifth fits as well. With the ninth nothing works any more. There is a gap, and no piece goes in. So she takes out the last one and tries another one there. If none works there either, she takes out the one before it.</p>
<p>She does not sweep everything off the table. Nor does she put the other 39 pieces in somewhere, only to notice at the end that something was wrong at the ninth. She notices the mistake as early as possible, and she takes back as little as possible.</p>
<p>This is called backtracking. It is the depth first search from chapter 2.2, with two additions: one decides about one variable at a time, and one checks the rules after each step.</p>
{src('slide Set 4, slide 5, and the class of 8 February 2026.')}
{wwh('Backtracking search is depth first search that assigns one variable at a time and goes back as soon as a constraint is broken.',
     'Arc consistency alone often leaves several values per variable. Plain search over complete assignments tries all d<sup>n</sup> of them. Backtracking checks constraints after each single choice, so a bad partial assignment is abandoned at once, together with every completion of it.',
     'Pick an unassigned variable, try each value in its domain, and keep a value only if it fits with the values already chosen. Recurse. If no value works, undo the last choice and try that variable\'s next value.')}
<p>Why is checking early so valuable? Because with one bad beginning one throws away all the endings that belong to it. If Western Australia and Northern Territory are both red, there are still 3 to the power of 5, that is 243 ways of colouring the rest. All 243 are wrong. One look saves them all.</p>
{algo('BACKTRACKING-SEARCH (AIMA figure 6.5)', [
    'function BACKTRACK(assignment, csp):',
    '    if assignment is complete: return assignment',
    '    var = SELECT-UNASSIGNED-VARIABLE(csp, assignment)        # MRV, degree',
    '    for each value in ORDER-DOMAIN-VALUES(var, assignment):  # LCV',
    '        if value is consistent with assignment:',
    '            add {var = value} to assignment',
    '            inferences = INFERENCE(csp, var, value)          # forward checking or MAC',
    '            if inferences is not failure:',
    '                add inferences to csp',
    '                result = BACKTRACK(assignment, csp)',
    '                if result is not failure: return result',
    '                remove inferences from csp',
    '            remove {var = value} from assignment',
    '    return failure'])}
<p>There are three places in this framework that one can fill in different ways: which variable comes next, which value is tried first, and what one works out in advance. The rest of the chapter deals with these three.</p>
{viz('mapcolor', vo='fixed', val='fixed', inf='none', k=3)}
<p>Leave everything on &ldquo;fixed&rdquo; and &ldquo;none&rdquo; first, and press Step. Western Australia red, Northern Territory green, New South Wales red. That all looks good. Then Queensland has to be blue. And now South Australia has five neighbours, and among them there are all three colours. Dead end. Back.</p>
{code('plain')}
<p>The output shows the two steps back: Queensland&rsquo;s blue is taken back, and because nothing else works there either, New South Wales&rsquo;s red as well. With green in New South Wales it then goes through. Altogether 17 colours were tried. In the program <code>del assignment[var]</code> is the hand that takes the piece out of the puzzle again. If you forget it, the wrong piece stays where it is, and all the further checks work with an untruth.</p>
''', kw=['backtracking search', 'depth first', 'commutativity', 'undo', 'Australia'])

K.lesson('ordering', 'Which variable next, which value first', f'''
<h3>Whom to ask first</h3>
<p>You are organising a dinner for eight people. Seven of them say: &ldquo;Any time is fine.&rdquo; The eighth is a midwife and has exactly one free evening. Whom do you ring up first? Anybody who has done this once knows the answer. If you begin with the seven easy ones and agree on Friday with them, then at the end you ring the midwife, and everything begins again.</p>
<p>So start with whoever has the least choice.</p>
{src('slide Set 4, slide 5.')}
{table(['Heuristic', 'Rule', 'Why it helps', 'Slide example'], [
    ['Minimum remaining values (MRV), also "most constrained variable" or "fail first"', 'Choose the variable with the fewest legal values left', 'If some variable has no values left, MRV picks it and the failure is found at once, before wasting time on others', 'After WA and NT are coloured, SA has only one colour left, so colour SA next'],
    ['Degree heuristic', 'Choose the variable involved in the most constraints on other unassigned variables', 'Lowers the branching factor of future choices. Used to break ties of MRV, and at the very start when all domains are equal', 'Choose SA first: it has degree 5'],
    ['Least constraining value (LCV)', 'Try first the value that rules out the fewest choices for neighbouring variables', 'Leaves the most room for the rest, so a solution is found sooner', 'After WA = red and NT = green, Q = blue would remove SA\'s last value, so LCV prefers Q = red']])}
<p>The first rule is called MRV, minimum remaining values. It is also called &ldquo;fail first&rdquo;, and that sounds strange, for who wants to fail. What is meant is this: if it is not going to work, I want to know it at once and not in an hour.</p>
<p>The second rule helps when several have equally little choice. Then take the one who has the most to do with the others. That is the degree. South Australia touches five neighbours, so it comes first.</p>
<p>The third rule is about something else. Now it has been decided who comes next. Which value does this person get? Here you do the opposite: take the one that leaves the others the most freedom. If the midwife could come on Tuesday or on Friday, and three others can only come on Friday, then take Tuesday for her. That is called LCV, least constraining value.</p>
<p>Try it on your own shopping list. You need a birthday cake that has to be ordered by Wednesday, a balloon that you can get everywhere, and a present that is only sold in one shop, which closes at noon. Nobody goes for the balloon first. MRV is nothing more than this ordinary good sense, written down so exactly that a machine can do it a million times without getting tired.</p>
{note('Variable ordering is fail first: pick the hardest variable so a dead end shows up early. Value ordering is succeed first: pick the value most likely to work. When you want all solutions, or none exists, value ordering does not matter, because every value gets tried anyway.', 'exam')}
<p>Why once the hard thing first and once the easy one? Because each variable has to have its turn at some point. One cannot get round the midwife. So one had better get it over with. But with the values one is enough. The other evenings never have to be tried if the first one fits. So take the one with the best chance.</p>
{viz('mapcolor', vo='deg', val='lcv', inf='fc', k=3)}
<p>Now set &ldquo;MRV, ties broken by degree&rdquo; and &ldquo;LCV&rdquo; and forward checking. South Australia gets its colour first. After that everything falls into place, one after another, without a single step back. The map is the same, the computer too. Only the order has changed.</p>
''', kw=['MRV', 'minimum remaining values', 'most constrained variable', 'fail first', 'degree heuristic', 'least constraining value', 'LCV'])

K.lesson('inference', 'Forward checking and maintaining arc consistency', f'''
<h3>Thinking one step ahead</h3>
<p>You are pouring tea for five guests, and the pot is getting lighter. You can carry on pouring until the fifth has an empty cup. Or after the third you hold the pot up to the light and see that it will not be enough. In both cases there is too little tea. But in the second case you still have time to put on water.</p>
<p>That is the difference between plain backtracking and backtracking with inference. After each decision one briefly looks at those who have not had their turn yet: does everybody still have something?</p>
{wwh('Inference during search removes values from the domains of unassigned variables right after each choice.',
     'Without inference, backtracking only notices a problem when it reaches the stuck variable, possibly many levels later. Inference notices it immediately, when a domain becomes empty.',
     '<b>Forward checking</b>: after X = x, remove x (or any value in conflict with it) from the domain of each unassigned neighbour of X. <b>MAC</b> (maintaining arc consistency): after X = x, run AC-3 starting with the arcs (Y, X) for the unassigned neighbours Y, so the removals spread through the whole network.')}
{steps('Forward checking on Australia (fixed order)', [
    'WA = red. Remove red from NT and SA.',
    'NT = green. Remove green from SA and Q. SA = {blue}.',
    'NSW = red. Remove red from Q and V. Q = {blue}.',
    'Q = blue. Remove blue from SA. SA = { } is empty, so this branch fails at once, without trying SA.',
    eq('forward checking spots the dead end one level earlier than plain backtracking')])}
<p>With forward checking one sees after Queensland = blue that nothing is left for South Australia. One no longer has to go there first and try out three colours. The empty list says it.</p>
{viz('mapcolor', vo='fixed', val='fixed', inf='fc', k=3)}
<p>In the animation the small squares beside each region show which colours it still has. Choose forward checking and watch them disappear. Then set the number of colours to 2 and switch to MAC. MAC stands for maintaining arc consistency. It does AC-3 from the last chapter after each step. With two colours it immediately sees that Western Australia, Northern Territory and South Australia cannot work, and it is finished before it has really begun.</p>
{code('mrvfc')}
<p>This program is the good version. <code>new_domains</code> is a copy of all the lists. That is the trick with which one makes going back so easy: if the attempt fails, one throws away the copy, and the old lists are still there, unchanged. In the output there are seven decisions and not one step back.</p>
{note('Forward checking misses conflicts between two unassigned variables. After WA = red and Q = green, NT and SA both have only blue left and are neighbours. Forward checking does not see it. MAC does, because it also checks the arc NT, SA.', 'warn')}
<p>You already know the example in the note from the staircase in the last chapter. Forward checking only asks the direct neighbours of the one who has just decided. It does not ask whether two others now get into each other&rsquo;s way.</p>
<p>So which one should one take? Forward checking costs almost nothing and helps nearly always. MAC costs more with each step and saves more steps. With difficult tasks it is worth it, with easy ones it is not. As a rule of thumb: start with MRV and forward checking. If that takes too long, switch to MAC.</p>
''', kw=['forward checking', 'MAC', 'maintaining arc consistency', 'inference', 'empty domain'])

K.lesson('smarter', 'Smarter backtracking: backjumping and learning', f'''
<h3>Whose fault was it</h3>
<p>In a kitchen the dough does not rise. The apprentice takes back his last step, because that was the last one: he puts a different cloth over the bowl. Still nothing. He takes a third cloth. The baker looks over his shoulder and says: &ldquo;It&rsquo;s not the cloth. It&rsquo;s the yeast.&rdquo; The yeast was four steps ago.</p>
<p>Plain backtracking is this apprentice. It always goes back to the last decision, even if that had nothing to do with the problem.</p>
{steps('Example: why chronological backtracking wastes time', [
    'Fixed order Q, NSW, V, T, SA, WA, NT. Assign Q = red, NSW = green, V = blue, T = red.',
    'SA neighbours Q, NSW and V, which use all three colours, so SA has no value.',
    'Chronological backtracking goes back to T and tries T = green, then T = blue. Neither helps: T is not connected to SA.',
    eq('backjumping goes straight back to V, the most recent variable in SA\'s conflict set {Q, NSW, V}')])}
<p>Tasmania is the cloth. It is an island, it does not touch South Australia. And yet the simple method tries out green for Tasmania, then blue, and is surprised each time that South Australia still has no colour.</p>
<p>The baker asks a better question: which decisions took away this variable&rsquo;s possibilities? That is called the conflict set. For South Australia it is Queensland, New South Wales and Victoria. So one jumps straight back to the last one of these. That is backjumping.</p>
{table(['Method', 'Idea'], [
    ['Backjumping', 'Jump back to the most recent variable in the conflict set of the failed variable (the assigned variables that removed its values)'],
    ['Conflict directed backjumping', 'When jumping back from X to Y, add X\'s conflict set (minus Y) to Y\'s, so the next jump from Y can also skip unrelated variables'],
    ['Constraint learning (no goods)', 'Record the smallest set of assignments that caused the failure, for example {Q = red, NSW = green, V = blue}, and never try that combination again'],
    ['Symmetry breaking', 'In map colouring, any solution with colours permuted is also a solution. Fix WA = red at the start to cut the work by 3! = 6']])}
<p>The third row goes one step further still. If one has found out that red, green and blue in these three regions never go together, then one writes it down as a new rule. The next time one gets close to it, one does not even begin. That is learning in the simplest sense of the word: not making the same mistake twice.</p>
{note('Forward checking already finds every conflict that simple backjumping would jump over, so backjumping adds little to forward checking. Conflict directed backjumping and learning do add power, and they are the core of modern SAT solvers.', 'tip')}
<p>This may sound like a small improvement. It is not. The programs that check today whether a processor has a design error, or that work out which versions of a thousand software packages go together, live from precisely this: they learn thousands of such little rules while they search.</p>
''', kw=['chronological backtracking', 'backjumping', 'conflict set', 'conflict directed backjumping', 'no good', 'constraint learning', 'symmetry breaking'])

K.lesson('maths', 'The maths: branching and pruning', f'''
<h3>Worst case and everyday life</h3>
{fxs(
    fx('Worst case of backtracking', 'O(d<sup>n</sup>)', 'Every partial assignment may be extended until the last variable. General CSPs are NP complete (3 colouring is), so no method avoids this in the worst case.', key=True),
    fx('Forward checking cost per assignment', 'O(e d) at most, e = number of neighbours', 'Each neighbour loses at most the conflicting values.'),
    fx('Symmetry', 'k colours ⇒ k! equivalent solutions', 'Fixing the first colour divides the search by k, fixing an ordering of all colours by k!.'))}
<p>The first box is sobering. In the worst case it is d to the power of n, as if one had been given no help at all. No matter how clever one is, there are tasks at which everything fails. Nobody knows a method that manages all of them quickly, and most people believe that there is none.</p>
<p>And yet people solve such tasks every day with thousands of variables. Because the worst case is rare. The tasks from life have a structure, and MRV, LCV and forward checking use it.</p>
{steps('Worked example: nodes visited in the fixed order', [
    'Plain backtracking on Australia in the fixed order tries 17 colours in total (the code prints this count).',
    'With MRV, degree, LCV and forward checking, 7 choices are made and none is undone.',
    'The full space has 3⁷ = 2,187 complete assignments.',
    eq('good ordering and inference turn search into almost straight line decisions')])}
<p>2,187 possibilities, 17 attempts with the simple method, 7 with the good one. Seven is as few as it can be, for there are seven regions, and each of them needs a colour once.</p>
<p>Now look at what lies between 2,187 and 7. The simple method did not have to look at 2,170 of the possibilities at all, only because it checked immediately. The good one also saved the ten attempts that were wrong. The first saving comes from checking early, the second from the order. With seven regions the first is much bigger. With seven hundred regions the first is no longer enough, and everything depends on the second.</p>
{steps('Worked example: LCV counts', [
    'After WA = red and NT = green, Q can be red or blue.',
    'Q = red removes red from NSW (and SA has no red). Remaining values for SA and NSW: SA {blue}, NSW {green, blue}: total 3.',
    'Q = blue removes blue from SA and NSW. Remaining: SA { }, NSW {red, green}: total 2, and SA is empty.',
    eq('LCV prefers Q = red, which leaves more choices')])}
<p>This is LCV worked out by hand. If Queensland gets red, there are 3 values left altogether for the neighbours. If it gets blue, there are 2, and one of the lists is empty. So red. You can do this sum in your head. It is nothing but counting how much is left for the others.</p>
<p>The third box contains a gift. If the colours may be swapped, there are always six versions of each colouring: with three colours 3 × 2 × 1. It is the same picture with different pencils. So decide on the colour of the first region without thinking about it. If red does not work there, then green would not have worked either. This is called breaking the symmetry, and it saves a factor of six here, for one line of code.</p>
''', kw=['NP complete', 'worst case', 'symmetry', 'LCV count'])

K.lesson('compare', 'Comparing CSP search strategies', f'''
<h3>The same map, four temperaments</h3>
{versus('Backtracking with different helpers on Australia, 3 colours', ['Method', 'Order', 'Inference', 'Backtracks'], [
    ['Plain backtracking', 'Fixed WA, NT, NSW, Q, SA, V, T', 'None', '2'],
    ['With forward checking', 'Fixed', 'Forward checking', '2, but each dead end is found one level earlier'],
    ['MRV with degree and LCV', 'SA first', 'Forward checking', '0'],
    ['2 colours with MAC', 'SA first', 'MAC', 'Proves no solution after trying both colours for SA']],
    'the variable order matters most. MRV with degree tie breaking plus forward checking is a strong default, and MAC pays off on hard or impossible problems.')}
<p>Read the last column. Two steps back, two, none, and with two colours a proof that it cannot be done. The last one is easily overlooked. &ldquo;It doesn&rsquo;t work&rdquo; is a result too, and often the more important one. Anybody who has ever searched for hours for a seating plan that did not exist will know how valuable it is to be told so.</p>
{versus('Backtracking for CSPs against plain search', ['', 'Search over states (chapter 2)', 'CSP backtracking'], [
    ['State', 'Black box', 'Partial assignment with visible structure'],
    ['Pruning', 'Only by the goal test or h', 'Constraints prune at every step, inference removes values ahead'],
    ['Heuristics', 'Problem specific h', 'General ones that work for any CSP: MRV, degree, LCV']],
    'the structure of a CSP gives general purpose heuristics for free. That is the big win of formulating a problem as a CSP.')}
<p>In chapter 3.2 one had to think up a good estimate for each problem. For CSPs there are three that work for all of them. That is the reward for having written down the problem in such a tidy way.</p>
{scene('Sudoku', '<p>A Sudoku is a CSP with 81 variables, domains {1, ..., 9}, and 27 Alldiff constraints (rows, columns, boxes). Newspaper puzzles are usually solved by arc consistency alone. Harder ones need search, and MRV picks the cell with the fewest candidates first, which is exactly what a human expert does when they look for a cell with only one or two possible digits.</p>')}
<p>If you solve sudokus, you have been doing all this for a long time without knowing the names. Crossing out candidates is arc consistency. &ldquo;In this square only a 4 or a 7 is possible, so I&rsquo;ll look there first&rdquo; is MRV. And writing a number in pencil in order to see what happens is backtracking, with an eraser.</p>
''', kw=['comparison', 'Sudoku', 'general heuristics'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Three views of taking back</h3>
{ladder(
    '<p>To colour a map, start with the hardest region (the one touching the most others), pick the colour that blocks the fewest neighbours, and cross out colours as you go. If you get stuck, rub out the last choice and try again.</p>',
    '<p>Backtracking assigns one variable per level. MRV and degree choose the variable, LCV the value. Forward checking and MAC remove values ahead and catch dead ends early. Backjumping and learning avoid repeating the same mistake.</p>',
    '<p>CSPs are NP complete in general, so the worst case stays exponential, but heuristics change the average case enormously. Conflict directed backjumping and no good learning give the same kind of power as clause learning in SAT solvers. Random restarts with heavy tailed run times make solvers far more robust.</p>',
    '<p>State of the art constraint solvers (for example Google OR-Tools CP-SAT) combine propagation, clause learning, restarts and linear relaxations. Research studies phase transitions in random CSPs (hard instances sit at a critical ratio of constraints to variables) and learned branching heuristics.</p>')}
<h3>A second example: the exam timetable in Rauma</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Aino teaches at an adult education centre near Rauma, and it is her turn to make the timetable for the final exams. Seven courses, three days. Nobody may have two exams on the same day. In the staffroom hangs the timetable from last year, on which the word &ldquo;NO!&rdquo; is written in three places in red.</p>
<p>She begins with the course at the top of the list, bookkeeping, because it is at the top. Tuesday. Choir, Monday. English, Wednesday. Italian shares people with bookkeeping, so Monday. Photography, Tuesday. Pottery shares people with Italian, so Wednesday. It goes well, for six courses. Then comes Swedish. Eleven people from Italian are in Swedish, two from bookkeeping, six from photography, four from pottery and three from English. On each of the three days there is somebody who also has Swedish. She moves pottery. That is no use, because English is on Wednesday too. She moves English, and then something else does not fit. After an hour the paper has a hole in it.</p>
<p>Her colleague Mikko comes in with two cups. &ldquo;Which one has the most trouble with the others?&rdquo; he asks. She looks. Swedish shares people with five other courses. &ldquo;Then why does Swedish come last?&rdquo; &ldquo;Because it begins with S,&rdquo; says Aino.</p>
<p>They start again. Swedish first. But on which day? Mikko looks at the list. &ldquo;Bookkeeping and photography need the computer room, and on Wednesday it is taken. If Swedish gets Monday, those two only have Tuesday left. If it gets Wednesday, they lose nothing at all, because they couldn&rsquo;t have had it anyway.&rdquo; So Wednesday. They cross out Wednesday for the five that share people with Swedish. All of them still have Monday and Tuesday.</p>
<p>&ldquo;Next, whoever has the most to do with the others now,&rdquo; says Mikko. That is Italian. It shares people with bookkeeping, photography and pottery. Aino writes down Monday and crosses out Monday for the three.</p>
<p>And after that nothing has to be tried out any more. Bookkeeping, photography and pottery only have Tuesday left, and nobody is in two of them. English has nothing more to do with anybody except Swedish, so Monday. The choir has nobody in common with anybody. &ldquo;Tasmania,&rdquo; says Mikko. Aino does not know what he means, but she writes in Wednesday.</p>
<p>It took a quarter of an hour. Then she takes the old timetable off the wall and looks at the three red words. &ldquo;Photography and Swedish on the same day,&rdquo; she reads. &ldquo;They noticed that at the very end.&rdquo; She writes something on the back of the new plan for the person whose turn it will be next year: Start with Swedish.</p>
<p>On the last evening before the exams a woman comes into the staffroom. She has Swedish and Italian and works as a nurse at night. &ldquo;Last year I had both on the same day,&rdquo; she says. &ldquo;I fell asleep in the second one.&rdquo; Aino does not say anything about constraints and domains. She says: &ldquo;This year we began with yours.&rdquo;</p>
<h3>A wrong belief: when one is stuck, the last step was wrong</h3>
<p>It is so natural to take back the last thing. It is lying on top, after all. But the last decision is only the one at which the mistake became visible. It may have been made much earlier. Before you take something back, ask who took away the possibilities from the one who is stuck now. That is a question with an answer that you can read off. And it saves you from trying out three different cloths on a dough without yeast.</p>
''', kw=['NP complete', 'SAT solver', 'CP-SAT', 'phase transition', 'heavy tailed'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Backtracking puts in one piece after another, checks immediately, and takes back as little as possible. Three questions make it fast. Who comes next: the one with the least choice, and in a tie the one with the most neighbours. Which value: the one that leaves the most for the others. What do I check in advance: at least whether all my neighbours still have something. If one is stuck, one asks who is to blame and jumps there. And if there is no solution, a good search says so quickly.</p>
{recap([
    '<b>Backtracking</b> is DFS that assigns one variable at a time and undoes a choice as soon as a constraint breaks. Commutativity means one variable per level, d<sup>n</sup> leaves.',
    '<b>MRV</b> (fail first): fewest legal values. <b>Degree</b>: most constraints on unassigned variables (SA first). <b>LCV</b>: the value that rules out the fewest neighbour values (Q = red, not blue).',
    '<b>Forward checking</b> removes conflicting values from neighbours after each choice. <b>MAC</b> runs AC-3 and also catches conflicts between unassigned variables.',
    'Australia in the fixed order needs 2 backtracks. MRV with degree, LCV and forward checking needs 0.',
    '<b>Backjumping</b>, conflict directed backjumping and <b>no good learning</b> avoid going back to variables that did not cause the failure.'],
    'chapter 5.3 solves CSPs with local search (min-conflicts) and by using the shape of the constraint graph.')}
<p>Something for today: take a sudoku or make a plan for three people and three chores. Before each step, say out loud which square has the least choice. If you have to rub something out, do not look for the last number but for the guilty one.</p>
{nbcard('csp-backtracking', 'Run plain backtracking and MRV with forward checking on Australia, then write backtracking and the MRV choice yourself.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Backtracking search for CSPs is a kind of', ['Breadth first search', 'Depth first search', 'Greedy search', 'Local search'], 1,
       'Goes deep, undoes.', 'It assigns deeper and deeper and backs up when stuck.')
K.quiz('e', 'MRV chooses the variable with', ['The most values left', 'The fewest legal values left', 'The longest name', 'The most neighbours only'], 1,
       'Fail first.', 'If a variable has no values left, MRV finds it immediately.')
K.quiz('e', 'Which region does the degree heuristic choose first in Australia?', ['WA', 'T', 'SA', 'V'], 2,
       'Degree 5.', 'SA borders five other regions.')
K.quiz('e', 'LCV orders', ['Variables', 'Values', 'Constraints', 'Colours by name'], 1,
       'Least constraining value.', 'It tries first the value that rules out the fewest options for neighbours.')
K.quiz('m', 'After WA = red and NT = green, LCV prefers Q =', ['blue', 'red', 'green', 'any'], 1,
       'Slide 5.', 'Q = blue would remove SA\'s last value.')
K.quiz('m', 'Forward checking, after assigning X, removes values from', ['All variables', 'Unassigned neighbours of X', 'X only', 'Assigned variables'], 1,
       'One step ahead.', 'It only looks at arcs from X to its unassigned neighbours.')
K.quiz('m', 'Why does backtracking pick only one variable per level?', ['To save memory', 'Assignments commute, so the order of the same assignments does not matter', 'Because of MRV', 'It is a rule of DFS'], 1,
       'WA then NT = NT then WA.', 'This cuts the tree from n! d<sup>n</sup> to d<sup>n</sup>.')
K.quiz('m', 'MAC differs from forward checking because it', ['Uses no constraints', 'Runs AC-3 after each choice, spreading removals', 'Picks values randomly', 'Only works on trees'], 1,
       'Maintaining arc consistency.', 'It also catches conflicts between unassigned variables.')
K.quiz('h', 'Backjumping goes back to', ['The start', 'The most recent variable in the conflict set of the failed variable', 'A random variable', 'The variable with the most values'], 1,
       'Who caused the failure?', 'It skips variables that did not remove any value of the failed variable.')
K.quiz('h', 'When looking for ALL solutions, value ordering', ['Matters a lot', 'Does not matter, every value is tried', 'Must be LCV', 'Must be random'], 1,
       'Everything gets tried.', 'Value ordering only helps to find the first solution sooner.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: order Q, NSW, V, T, SA with Q = red, NSW = green, V = blue, T = red. SA fails. Where does conflict directed backjumping go?', ['T', 'V', 'Q', 'The start'], 1,
       'SA\'s conflict set.', 'The conflict set of SA is {Q, NSW, V}. The most recent of them is V. T is skipped.')
K.quiz('x', 'In the style of an IIT Bombay exam: which statement is true for 3 colouring of general graphs?', ['It is solvable in polynomial time with MRV', 'It is NP complete, so backtracking can need exponential time in the worst case', 'AC-3 always solves it', 'It never needs backtracking'], 1,
       'A classic hard problem.', 'Heuristics help on average but cannot remove the exponential worst case unless P = NP.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many neighbours does SA have?', '5', 'WA, NT, Q, NSW, V.',
       ['WA, NT.', 'Q, NSW, V.', eq('5')], check=5)
K.calc('e', 'After WA = red and NT = green, how many colours are left for SA?', '1', 'SA touches both.',
       ['Red is gone (WA).', 'Green is gone (NT).', eq('only blue, 1 colour')], check=1)
K.calc('e', 'Complete assignments for 7 regions with 3 colours, which a fixed order backtracking tree has at most as leaves.', '2187', '3⁷.',
       ['d<sup>n</sup>.', '3⁷.', eq('2,187')], check=2187)
K.calc('m', 'Plain backtracking in the fixed order WA, NT, NSW, Q, SA, V, T: how many backtracks?', '2', 'Undo Q, then NSW.',
       ['Q = blue leaves SA with no colour: undo Q.', 'Q has no other colour: undo NSW = red.', eq('2 backtracks')], check=2)
K.calc('m', 'LCV: after WA = red and NT = green, how many values remain in SA and NSW together if Q = red?', '3', 'SA {blue}, NSW {green, blue}.',
       ['SA: blue only, 1.', 'NSW: red removed, green and blue left, 2.', eq('1 + 2 = 3')], check=3)
K.calc('m', 'Same, if Q = blue.', '2', 'SA { }, NSW {red, green}.',
       ['SA loses blue: 0.', 'NSW loses blue: 2.', eq('0 + 2 = 2')], check=2)
K.calc('m', 'Symmetry: with 3 colours, how many colour permutations map one solution to another?', '6', '3!.',
       ['Swap the colour names in any order.', '3 × 2 × 1.', eq('6')], check=6)
K.calc('h', 'Australia has 18 solutions. If we fix SA = red to break symmetry, how many remain?', '6', '18 ⁄ 3.',
       ['Each colour of SA is equally common.', '18 ⁄ 3.', eq('6')], check=6)
K.calc('h', 'Naive tree leaves n! d<sup>n</sup> for n = 4, d = 2, against d<sup>n</sup>. What is the ratio?', '24', 'n!.',
       ['n! d<sup>n</sup> = 24 × 16 = 384.', 'd<sup>n</sup> = 16.', eq('384 ⁄ 16 = 24 = 4!')], check=24)
K.calc('x', 'In the style of a CMU 15-381 problem: a Sudoku row has 9 cells. If 6 cells are filled with 1 to 6, how many values does each empty cell of that row have left after the row\'s Alldiff is enforced?', '3', '9 − 6.',
       ['Digits 1 to 6 are used in the row.', 'Each empty cell can only take 7, 8 or 9.', eq('3 values')], check=3)

# ---------------------------------------------------------------- assignments
NB = "{'WA': ['NT', 'SA'], 'NT': ['WA', 'SA', 'Q'], 'SA': ['WA', 'NT', 'Q', 'NSW', 'V'], 'Q': ['NT', 'SA', 'NSW'], 'NSW': ['Q', 'SA', 'V'], 'V': ['SA', 'NSW'], 'T': []}"
K.assign('bt', 'm', 'Backtracking map colouring',
         '<p>Write <code>colour_map(order, neighbours, colours)</code> that colours the variables in the given order, trying colours in the given order, and backtracks when stuck. Return the assignment as a dict, or None if there is none.</p>',
         '''
def colour_map(order, neighbours, colours):
    # your code here
    pass
''', [(f"colour_map(['WA', 'NT', 'NSW', 'Q', 'SA', 'V', 'T'], {NB}, ['red', 'green', 'blue'])", {'WA': 'red', 'NT': 'green', 'NSW': 'green', 'Q': 'red', 'SA': 'blue', 'V': 'red', 'T': 'red'}),
      (f"colour_map(['WA', 'NT', 'NSW', 'Q', 'SA', 'V', 'T'], {NB}, ['red', 'green'])", None),
      ("colour_map(['A', 'B'], {'A': ['B'], 'B': ['A']}, ['x', 'y'])", {'A': 'x', 'B': 'y'})],
         '''
def colour_map(order, neighbours, colours):
    assignment = {}

    def backtrack(i):
        if i == len(order):
            return True
        var = order[i]
        for c in colours:
            clash = False
            for n in neighbours[var]:
                if assignment.get(n) == c:
                    clash = True
            if not clash:
                assignment[var] = c
                if backtrack(i + 1):
                    return True
                del assignment[var]
        return False

    if backtrack(0):
        return assignment
    return None
''', 'Use a helper backtrack(i) that colours order[i] and calls backtrack(i + 1). Delete the colour when you undo.', '<p>The answer matches the animation: two backtracks, then NSW = green.</p>')
K.assign('mrv', 'e', 'Pick the next variable with MRV and degree',
         '<p>Write <code>pick(domains, assigned, neighbours)</code>. Among unassigned variables, return the one with the fewest values in domains. Break ties by the most unassigned neighbours, then by the order the variables appear in domains.</p>',
         '''
def pick(domains, assigned, neighbours):
    # your code here
    pass
''', [(f"pick({{'WA': ['r', 'g', 'b'], 'NT': ['r', 'g', 'b'], 'SA': ['r', 'g', 'b'], 'Q': ['r', 'g', 'b'], 'NSW': ['r', 'g', 'b'], 'V': ['r', 'g', 'b'], 'T': ['r', 'g', 'b']}}, [], {NB})", 'SA'),
      (f"pick({{'WA': ['r'], 'NT': ['g'], 'SA': ['b'], 'Q': ['r', 'b'], 'NSW': ['r', 'g', 'b'], 'V': ['r', 'g', 'b'], 'T': ['r', 'g', 'b']}}, ['WA', 'NT'], {NB})", 'SA'),
      (f"pick({{'WA': ['r'], 'NT': ['g'], 'SA': ['b'], 'Q': ['r'], 'NSW': ['g', 'b'], 'V': ['r', 'g'], 'T': ['r', 'g', 'b']}}, ['WA', 'NT', 'SA', 'Q'], {NB})", 'NSW')],
         '''
def pick(domains, assigned, neighbours):
    best = None
    best_size = None
    best_degree = None
    for v in domains:
        if v in assigned:
            continue
        size = len(domains[v])
        degree = 0
        for n in neighbours[v]:
            if n not in assigned:
                degree = degree + 1
        if best is None or size < best_size or (size == best_size and degree > best_degree):
            best = v
            best_size = size
            best_degree = degree
    return best
''', 'Keep the best so far, and replace it only if the new one has fewer values, or the same number and a higher degree.', '<p>At the start all domains are equal, so degree decides: SA. In the last test NSW and V both have 2 values, and NSW has the higher degree (V is its only unassigned neighbour, and T has 3 values).</p>')

K.must('Backtracking', 'DFS, one variable per level (assignments commute), undo on a broken constraint. d<sup>n</sup> leaves.')
K.must('MRV and degree', 'MRV: fewest legal values (fail first). Degree: most constraints on unassigned variables, breaks ties. SA first.')
K.must('LCV', 'Value ruling out fewest neighbour values first. WA = red, NT = green: Q = red, not blue.')
K.must('FC and MAC', 'FC prunes neighbours of the assigned variable. MAC runs AC-3 and catches more.')
K.must('Backjumping and learning', 'Jump to the latest variable in the conflict set. Record no goods so the same failure never repeats.')

T = K.topic(
    slug='csp-backtracking', topic='csp-backtracking', step=(5, 'Constraint satisfaction', 'cai-csp', 'Problems made of variables, domains and constraints: arc consistency, backtracking with smart ordering, and local search.', 'College'),
    title='Backtracking search for CSPs', short='CSP backtracking', badge='5.2', minutes=50,
    lead='Solve CSPs by assigning one variable at a time and going back as soon as a rule breaks. Choose the next variable with MRV and degree, the value with LCV, and prune ahead with forward checking and MAC.',
    desc='Backtracking search, commutativity, the MRV, degree and LCV heuristics with the slide examples, forward checking and MAC on Australia, backjumping, conflict directed backjumping and no good learning, symmetry breaking and a comparison of strategies.',
    summary='Backtracking, MRV, degree, LCV, forward checking, MAC, backjumping and learning.',
    keywords=['backtracking search', 'MRV', 'degree heuristic', 'LCV', 'forward checking', 'MAC', 'backjumping'],
    recap='<p>Assign one variable at a time, fail first with MRV, succeed first with LCV, and prune ahead with forward checking or MAC.</p>',
    nb={'plain': 'Plain backtracking on the map of Australia', 'mrvfc': 'Backtracking with MRV and forward checking'})
