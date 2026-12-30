# Chapter 5.1: constraint satisfaction problems and arc consistency. Source: slide Set 4, slides 1 to 7 (CSP
# preliminaries, the N queens formulation with Boolean variables X_ij, map colouring and the car assembly job
# scheduling example, domain consistency, the constraint network, arc consistency and its three outcomes, AC-3,
# forward checking against arc consistency) and the class of 8 February 2026. Constraint types, path and k
# consistency and the AC-3 complexity follow Russell and Norvig, AIMA 4th ed., sections 6.1 and 6.2.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from coreaikit import wwh, versus, nbcard, recap, src, algo

K = Kit()

K.code('check', r'''
# Map colouring of Australia as a CSP. A full assignment is a solution if no two neighbours share a colour.
neighbours = [("WA", "NT"), ("WA", "SA"), ("NT", "SA"), ("NT", "Q"), ("SA", "Q"),
              ("SA", "NSW"), ("SA", "V"), ("Q", "NSW"), ("NSW", "V")]

def broken(colour):
    bad = []
    for a, b in neighbours:
        if colour[a] == colour[b]:
            bad.append(a + "-" + b)
    return bad

good = {"WA": "red", "NT": "green", "SA": "blue", "Q": "red", "NSW": "green", "V": "red", "T": "green"}
poor = {"WA": "red", "NT": "green", "SA": "blue", "Q": "green", "NSW": "red", "V": "red", "T": "red"}
print("good assignment breaks:", broken(good))
print("poor assignment breaks:", broken(poor))
print("number of full assignments:", 3 ** 7)
''')

K.code('ac3', r'''
# AC-3 on the slide network: A < B and B < C, every domain {1, 2, 3}.
domains = {"A": [1, 2, 3], "B": [1, 2, 3], "C": [1, 2, 3]}

def ok(x, vx, y, vy):                    # is the pair allowed by the constraint between x and y?
    if (x, y) == ("A", "B"): return vx < vy
    if (x, y) == ("B", "A"): return vx > vy
    if (x, y) == ("B", "C"): return vx < vy
    if (x, y) == ("C", "B"): return vx > vy

def revise(x, y):
    removed = False
    for vx in domains[x][:]:              # loop over a copy, because we delete from the list
        support = False
        for vy in domains[y]:
            if ok(x, vx, y, vy):
                support = True
        if not support:
            domains[x].remove(vx)
            print("remove", vx, "from", x, "(no partner in", y + ")")
            removed = True
    return removed

queue = [("A", "B"), ("B", "A"), ("B", "C"), ("C", "B")]
while len(queue) > 0:
    x, y = queue.pop(0)
    if revise(x, y):
        for arc in [("A", "B"), ("B", "A"), ("B", "C"), ("C", "B")]:
            if arc[1] == x and arc[0] != y and arc not in queue:
                queue.append(arc)         # the neighbours of x must be checked again
print(domains)
''')

K.lesson('idea', 'What a constraint satisfaction problem is', f'''
<h3>Four lodgers and one bathroom</h3>
<p>In a shared flat there are four people and one bathroom. Anna has to be out by seven. Ben cannot shower straight after Anna, because the water is cold then. Clara needs half an hour. David does not mind, as long as it is before eight. On the fridge there is a sheet with the times, and somebody is supposed to fill it in.</p>
<p>Nobody would solve that by going on a journey from an empty sheet to a full one and thinking about which way is the shortest. One looks at the sheet and thinks: &ldquo;Anna can only be at half past six. Then Ben is out at half past seven.&rdquo; The rules themselves tell you what is possible. One does not have to try everything out, because one can look inside the task.</p>
{src('slide Set 4, slides 1 to 4, and the class of 8 February 2026.')}
<p>That is the difference from the previous chapters. There a state was a closed box. One could only ask &ldquo;is this the goal?&rdquo; and &ldquo;what comes next?&rdquo;. Here the box is made of glass. There are variables (Anna&rsquo;s time, Ben&rsquo;s time), there are domains (which times are possible at all), and there are constraints (which combinations are not allowed). Such a task is called a constraint satisfaction problem, CSP for short.</p>
{wwh('A CSP has a set of variables X = {X<sub>1</sub>, ..., X<sub>n</sub>}, a domain D<sub>i</sub> of allowed values for each variable, and a set of constraints C that say which combinations of values are allowed. A solution is a complete assignment that breaks no constraint.',
     'Only the final assignment matters, not the path. Writing the problem as variables and constraints lets general methods prune huge parts of the space at once: one rule like "WA and NT differ" removes every assignment that breaks it.',
     'Assign values one variable at a time, and after each choice use the constraints to remove values that can no longer work (constraint propagation). When a variable has no value left, go back (backtracking, chapter 5.2).')}
<h3>A map with three coloured pencils</h3>
<p>The best-known example is a map of Australia. There are seven regions and three colours, and neighbours must not have the same colour, otherwise one cannot see the border.</p>
{table(['Part', 'Value'], [
    ['Variables', 'WA, NT, SA, Q, NSW, V, T'],
    ['Domains', 'D<sub>i</sub> = {red, green, blue}'],
    ['Constraints', 'Neighbouring regions differ: WA ≠ NT, WA ≠ SA, NT ≠ SA, NT ≠ Q, SA ≠ Q, SA ≠ NSW, SA ≠ V, Q ≠ NSW, NSW ≠ V'],
    ['A solution', 'WA = red, NT = green, SA = blue, Q = red, NSW = green, V = red, T = green']])}
<p>The seven regions are the variables, the three colours are the domain, and each border is a constraint. Whether you have shower times or colours in front of you makes no difference to the method. That is the nice thing. Whoever can solve one of them can solve all of them.</p>
{code('check')}
<p>The function <code>broken</code> checks a finished colouring. It goes through the nine borders and collects those where both sides have the same colour. With the first one the list is empty, so it is a solution. With the second, Northern Territory and Queensland are both green, and New South Wales and Victoria both red.</p>
<p>There are 3 × 3 × 3 × 3 × 3 × 3 × 3 = 2,187 ways of colouring seven regions. One could check them all. With 81 squares and nine digits, as in a sudoku, one could no longer do that before the sun goes out.</p>
<p>Have a look at Tasmania. It is an island, it has no border with anybody. So it can have any colour, and one does not have to think about it at all. Such independent pieces should be looked for first, because each of them makes the rest smaller.</p>
''', kw=['constraint satisfaction problem', 'CSP', 'variables', 'domains', 'constraints', 'map colouring', 'constraint graph'])

K.lesson('examples', 'More CSPs: N queens and job scheduling', f'''
<h3>The same thing in different clothes</h3>
<p>In a theatre there are three rehearsals, two rooms and one lighting technician. In a hospital there are night shifts and nobody may do two in a row. In a car factory there are axles and wheels. If you listen to people at work, you hear constraints everywhere: &ldquo;not before&rdquo;, &ldquo;not at the same time&rdquo;, &ldquo;only with&rdquo;.</p>
{src('slide Set 4, slides 3 and 4.')}
{table(['Part', 'Formulation'], [
    ['Variables', 'X<sub>ij</sub> for 0 ≤ i, j &lt; N, one for each square (row i, column j)'],
    ['Domains', '{0, 1}: 1 means a queen stands on the square'],
    ['Same row', '∀ i, j, k: (X<sub>ij</sub>, X<sub>ik</sub>) ∈ {(0, 0), (0, 1), (1, 0)}, at most one queen'],
    ['Same column', '∀ i, j, k: (X<sub>ij</sub>, X<sub>kj</sub>) ∈ {(0, 0), (0, 1), (1, 0)}'],
    ['Diagonals', '(X<sub>ij</sub>, X<sub>i+k, j+k</sub>) and (X<sub>ij</sub>, X<sub>i+k, j−k</sub>) ∈ {(0, 0), (0, 1), (1, 0)}'],
    ['Count', '∑<sub>i, j</sub> X<sub>ij</sub> = N, exactly N queens']])}
<p>This is the version of the queens with one switch per square. 1 means there is a queen here. That sounds natural, but look at how many rules are needed: for each row, for each column, for each diagonal, and at the end the number of queens has to be right as well.</p>
<p>It can be done more cleverly. If one says from the beginning &ldquo;there is one queen in each column&rdquo;, then there is only one number per column, the row. The whole rule about columns disappears, because it can no longer be broken. A good variable makes a constraint unnecessary. Remember this sentence, it is the most valuable one in the chapter when you have your own problem in front of you.</p>
{table(['Part', 'Formulation'], [
    ['Variables', 'Axle<sub>F</sub>, Axle<sub>B</sub>, Wheel<sub>RF</sub>, Wheel<sub>LF</sub>, Wheel<sub>RB</sub>, Wheel<sub>LB</sub>, Nuts for each wheel, Cap for each wheel, Inspect: 15 tasks, each value is a start time'],
    ['Precedence', 'T<sub>1</sub> + d<sub>1</sub> ≤ T<sub>2</sub>: task 1 must finish before task 2 starts. Axle<sub>F</sub> + 10 ≤ Wheel<sub>RF</sub>, Wheel<sub>RF</sub> + 1 ≤ Nuts<sub>RF</sub>, Nuts<sub>RF</sub> + 2 ≤ Cap<sub>RF</sub>, ...'],
    ['Disjunctive', 'The two axles share one tool: Axle<sub>F</sub> + 10 ≤ Axle<sub>B</sub> or Axle<sub>B</sub> + 10 ≤ Axle<sub>F</sub>'],
    ['Inspection last', 'X + d<sub>X</sub> ≤ Inspect for every other task X, and Inspect takes 3 minutes'],
    ['Deadline 30 minutes', 'D<sub>i</sub> = {1, 2, 3, ..., 27}, so even Inspect ends by minute 30']])}
<p>With the car the values are not colours but times. &ldquo;The wheel can only be put on when the axle is in&rdquo; becomes AxleF + 10 ≤ WheelRF: the axle takes 10 minutes, and only then may the wheel begin. The third line is a different kind of rule. There is only one tool for the axles. So either the front one first or the back one, but not both at once. This &ldquo;either or&rdquo; is what makes scheduling difficult.</p>
{table(['Kind of constraint', 'Example'], [
    ['Unary (one variable)', 'SA ≠ green, B ≠ 3'],
    ['Binary (two variables)', 'WA ≠ NT, A &lt; B'],
    ['Global (any number)', 'Alldiff(all cells in a Sudoku row)'],
    ['Preference (soft)', 'Prof. R prefers morning lectures. Breaking it costs, but is allowed (constrained optimisation)']])}
<p>The last row is the most human one. &ldquo;Professor R. would rather teach in the morning&rdquo; is not a rule but a wish. It may be broken, it just costs something. If one treats wishes as rules, there is often no solution at all. If one treats rules as wishes, there is trouble. When you collect the constraints for somebody, ask with each one: &ldquo;And what happens if that doesn&rsquo;t work?&rdquo; If the answer is &ldquo;Then we can&rsquo;t do it&rdquo;, it is a rule. If the answer is a sigh, it is a wish.</p>
''', kw=['N queens CSP', 'boolean variables', 'job scheduling', 'precedence constraint', 'disjunctive constraint', 'unary', 'binary', 'global constraint', 'Alldiff'])

K.lesson('consistency', 'Node and arc consistency', f'''
<h3>Crossing out before you begin</h3>
<p>Four friends want to meet for dinner. Before anybody makes a suggestion, each of them crosses out the days on which they definitely cannot come. Suddenly only Tuesday and Thursday are left. Nobody has decided anything yet, nobody has tried anything out. And yet most of the work has been done.</p>
<p>This is called constraint propagation. One uses the rules in order to cross out values that cannot be part of any solution.</p>
{src('slide Set 4, slide 6.')}
{wwh('Constraint propagation removes values from domains that cannot be part of any solution, before or during search. Node consistency handles unary constraints and arc consistency handles binary ones.',
     'Every value removed now is a whole branch the search never has to try. Sometimes propagation alone solves the problem or proves it impossible, with no search at all.',
     'A variable is node consistent if every value in its domain satisfies its unary constraints, so dom(B) = {1, 2, 3, 4} is not node consistent under B ≠ 3. An arc ⟨X, r(X, Y)⟩ is arc consistent if for each value x in dom(X) there is some y in dom(Y) with r(x, y) true. If not, delete the values of X that have no partner.')}
<p>There are two simple levels. The first concerns each one alone. &ldquo;I never have time on a Monday&rdquo; crosses out Monday, and that is all. That is node consistency.</p>
<p>The second concerns two at a time. &ldquo;I only come if my wife can come, and she only has time on Tuesday.&rdquo; So everything except Tuesday can be crossed out for me too. For each value that I still have there has to be a partner at the other person that fits. If there is none, the value can go. That is arc consistency.</p>
{fxs(
    fx('Arc consistency', '∀ x ∈ dom(X) ∃ y ∈ dom(Y): r(x, y)', 'Every value of X has a supporting value of Y. A network is arc consistent when all its arcs are.', key=True),
    fx('The three outcomes (slide 6)', 'a domain is empty ⇒ no solution. Every domain has one value ⇒ the unique solution. Some domains have several values ⇒ search is still needed', 'Arc consistency alone does not always decide the problem.'))}
<p>Read the first formula aloud: for each x in X&rsquo;s list there is a y in Y&rsquo;s list such that the rule is satisfied. The upside down A means &ldquo;for every&rdquo;, the reversed E means &ldquo;there is one&rdquo;. That is all that the signs say.</p>
<p>The second box describes how crossing out can end. If somebody has nothing left, there is no solution, and one knows that without having tried a single one. If everybody has exactly one value left, one is finished. And if some still have several, one has to try something out. Then comes the next chapter.</p>
<p>An arc has a direction. &ldquo;For each of my days there is one of yours&rdquo; is something different from &ldquo;for each of your days there is one of mine&rdquo;. So each rule between two people is checked twice.</p>
''', kw=['constraint propagation', 'node consistency', 'domain consistency', 'arc consistency', 'constraint network', 'support'])

K.lesson('ac3', 'The AC-3 algorithm', f'''
<h3>The queue of questions</h3>
<p>A woman is planning a tour with three guides. B has to start after A, and C after B. Each of them could take slot 1, 2 or 3. She asks one question after another. &ldquo;A, is there somebody later than you for each of your slots?&rdquo; For slot 3 there is not. Cross it out. &ldquo;B, is there an earlier A for each of yours?&rdquo; Not for 1. Cross it out. And so on.</p>
<p>But then something happens. When B loses its 3, she has to go back to A and ask again. For A had relied on that 3. &ldquo;I can take 2, because B can take 3.&rdquo; That is no longer true.</p>
<p>This is the heart of the method AC-3. There is a list of questions. As soon as somebody has lost something, all those who might have relied on it are asked once more.</p>
{src('slide Set 4, slide 7.')}
{algo('AC-3', [
    'function AC-3(csp):',
    '    queue = all arcs (X, Y) of the csp',
    '    while queue is not empty:',
    '        (X, Y) = remove the first arc',
    '        if REVISE(X, Y):',
    '            if dom(X) is empty: return false          # no solution',
    '            for each neighbour Z of X except Y: add (Z, X) to queue',
    '    return true',
    '',
    'function REVISE(X, Y):',
    '    revised = false',
    '    for each x in dom(X):',
    '        if no y in dom(Y) satisfies the constraint with x:',
    '            delete x from dom(X) and set revised = true',
    '    return revised'])}
{steps('AC-3 on the slide network A &lt; B &lt; C with domains {1, 2, 3}', [
    'Arc (A, B): A = 3 has no larger B. Remove 3 from A. dom(A) = {1, 2}.',
    'Arc (B, A): B = 1 has no smaller A. Remove 1 from B. dom(B) = {2, 3}.',
    'Arc (B, C): B = 3 has no larger C. Remove 3. dom(B) = {2}. Add (A, B) to the queue again.',
    'Arc (C, B): C must be larger than 2, so C = 3. dom(C) = {3}.',
    'Arc (A, B) again: A must be less than 2, so A = 1.',
    eq('A = 1, B = 2, C = 3: every domain has one value, the unique solution, found with no search')])}
{viz('ac3', pre='abc')}
<p>Go through it in the animation. Crossed out numbers are struck through, and at the edge you see which questions are still waiting. In the end there is A = 1, B = 2, C = 3. There is only one solution, and it was found without a single guess. Then take &ldquo;Australia after WA = red and Q = green&rdquo;. There the crossing out ends with an empty list. So there is no solution any more with this beginning.</p>
{code('ac3')}
<p>Look at the function <code>revise</code>. For each value of x it looks for a partner at y. If it finds none, the value is removed. <code>domains[x][:]</code> makes a copy of the list. That is important, because one must not delete something from a list while one is walking along it. Otherwise one skips the next entry without noticing.</p>
<p>The last six lines of the program are the going back. If x has lost something, all the questions that point to x are put in the queue again, except the one from the variable that has just been the reason.</p>
{fxs(fx('Cost of AC-3', 'O(c d³)', 'c binary constraints, domains of size at most d. Each arc can be added to the queue at most d times (once per value deleted from its head), and REVISE costs d² checks.', key=True))}
<p>How long does that take at most? Each value can only be crossed out once. So each question comes back at most as many times as there are values in the list. Each time all the pairs have to be compared. That gives d times d² per rule. With ten values that is 1,000 small steps per rule. For a computer that is nothing, and it can be done before each decision.</p>
''', kw=['AC-3', 'REVISE', 'queue of arcs', 'unique solution', 'A less than B less than C'])

K.lesson('fcvsac', 'Forward checking against arc consistency', f'''
<h3>The neighbour and the whole staircase</h3>
<p>Somebody on the second floor says: &ldquo;On Saturday I&rsquo;m having a party.&rdquo; The careful neighbour thinks: &ldquo;Then I won&rsquo;t have mine on Saturday.&rdquo; The even more careful one thinks further: &ldquo;Then the one next door will have to take Friday. And since the one above me also only has Friday left, those two are going to clash.&rdquo;</p>
<p>The first kind of thinking is called forward checking. It only looks at those who are directly affected. The second is arc consistency. It goes on until nothing changes any more.</p>
{src('slide Set 4, slide 7.')}
{versus('Two kinds of inference', ['', 'Forward checking', 'Arc consistency (AC-3)'], [
    ['What it checks', 'Only arcs from the variable just assigned to its unassigned neighbours', 'Every arc in the network, again and again until nothing changes'],
    ['Strength', 'Weaker', 'Stronger: it also catches conflicts between two unassigned variables'],
    ['Cost per step', 'Cheap: O(d) per neighbour', 'Heavier: up to O(c d³)'],
    ['Australia, after WA = red and Q = green', 'NT = {blue}, SA = {blue}, and no failure is seen yet', 'Checks NT against SA, finds both must be blue, empties a domain: failure detected at once']],
    'forward checking is cheap and often enough. Running AC-3 after each choice (MAC, chapter 5.2) prunes more and is the usual choice for hard problems.')}
{viz('ac3', pre='aus')}
<p>You see the difference with Australia. Western Australia is red, Queensland is green. Forward checking crosses out red and green at the neighbours, and then both Northern Territory and South Australia have only blue left. It is satisfied, for everybody still has something. But these two are neighbours of each other. Both of them cannot be blue. AC-3 asks this question, and notices it immediately.</p>
{table(['Level', 'Meaning'], [
    ['Node (1 consistency)', 'Each value meets its unary constraints'],
    ['Arc (2 consistency)', 'Each value of a variable has a partner in every neighbour'],
    ['Path (3 consistency)', 'Each consistent pair (x, y) can be extended to any third variable z'],
    ['k consistency', 'Any consistent assignment to k − 1 variables extends to any k-th variable'],
    ['Strong n consistency', 'k consistent for every k ≤ n: then a solution can be found with no backtracking, but reaching it costs exponential time in general']])}
<p>One can take this further and check three at a time, or four. With each level one finds more, and with each level it gets more expensive. It is like checking a suitcase before a journey. Once through is sensible. Taking out each item and holding it up beside each other one is thorough, and the plane is gone.</p>
{note('Arc consistency cannot see that 2 colours are not enough for a triangle WA, NT, SA: each arc on its own is fine ({red, blue} against {red, blue}). Path consistency catches it.', 'warn')}
<p>The note gives the simplest example in which looking at pairs is not enough. Three regions all touching each other, and only two colours. Each pair by itself is fine: one red, the other blue. Only when one looks at all three at once does one see that it cannot work. Three people, two chairs, and each two of them say: &ldquo;The two of us would manage.&rdquo;</p>
''', kw=['forward checking', 'arc consistency', 'MAC', 'path consistency', 'k consistency'])

K.lesson('maths', 'The maths: counting assignments and solutions', f'''
<h3>How many ways are there</h3>
<p>A child has 3 T-shirts and 4 pairs of trousers. That makes 12 ways of getting dressed. If she had seven parts with 3 possibilities each, there would be 3 to the power of 7, that is 2,187.</p>
{fxs(
    fx('Number of complete assignments', 'd<sup>n</sup>', 'n variables, domain size d. Australia: 3<sup>7</sup> = 2,187.', key=True),
    fx('Naive search tree', 'n! · d<sup>n</sup> leaves', 'If any unassigned variable can be chosen at each level: n d choices at the top, (n − 1) d next, and so on. Fixing the variable order (assignments commute) brings it back to d<sup>n</sup>.', key=True),
    fx('Solutions of the Australia map', '3 × 2 × 3 = 18', 'Pick SA (3 ways). WA, NT, Q, NSW, V form a chain around SA and must alternate the other two colours (2 ways). T is free (3 ways).'))}
<p>The second box is about something that costs a lot of time if one overlooks it. If one is allowed to decide each time which region is coloured next, then the same colouring turns up in a great many orders. First Western Australia and then Queensland, or the other way round: it is the same picture.</p>
{steps('Worked example: why fixing the order matters', [
    'Australia has n = 7 and d = 3.',
    'Naive tree: 7! × 3⁷ = 5,040 × 2,187 = 11,022,480 leaves.',
    'With a fixed order: 3⁷ = 2,187 leaves.',
    eq('assignments commute (WA = red then NT = green is the same as the reverse), so a CSP search needs only d<sup>n</sup>')])}
<p>From eleven million it becomes 2,187, only because one decides on an order. Nothing was lost, because the order does not play a part in the solution.</p>
<p>The third box counts the solutions with a nice trick. South Australia touches five of the others. If you colour it first, there are 3 ways. After that only two colours are left for the rest, and because they lie in a row around it, they have to alternate. So there are just 2 ways for all of them together. Tasmania is free, 3 more. 3 × 2 × 3 = 18. So 18 of 2,187 colourings are right, not even one in a hundred.</p>
{steps('Worked example: Boolean N queens', [
    '4 queens with X<sub>ij</sub>: 16 Boolean variables.',
    'Complete assignments: 2¹⁶ = 65,536.',
    'With one variable per column (domain size 4): 4⁴ = 256.',
    eq('a good formulation shrinks the space 256 times')])}
<p>And here once more is the proof that a good variable is worth more than a fast computer. Four queens with switches: 65,536 possibilities. With one number per column: 256. The same task, the same solution.</p>
''', kw=['d to the n', 'n factorial', 'commutativity', '18 solutions'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the fridge to the exam office</h3>
{ladder(
    '<p>A CSP is like a seating plan: everyone needs a seat (a value), and some people cannot sit next to each other (constraints). You fill seats one by one and cross out seats that would break a rule.</p>',
    '<p>A CSP is (X, D, C). Constraints can be unary, binary, global or soft. Node consistency fixes unary constraints, arc consistency makes every value have a partner. AC-3 runs in O(c d³) and ends with an empty domain (no solution), single values (unique solution) or a need to search.</p>',
    '<p>Any finite CSP can be turned into a binary CSP using auxiliary variables (dual graph). Global constraints have special propagators, for example Alldiff with matching gives stronger pruning than pairwise ≠. Strong k consistency removes the need to backtrack but costs exponential time in k.</p>',
    '<p>Modern solvers mix constraint propagation with SAT style clause learning (lazy clause generation), and constraint programming is used for industrial scheduling, rostering and chip verification. Research studies tractable classes by the structure of the constraint graph (tree width) and by the type of constraints (CSP dichotomy theorem, proved in 2017).</p>')}
{scene('university exam timetabling', '<p>Each exam is a variable, its domain is the set of time slots, and two exams that share a student must not be in the same slot (a binary ≠ constraint, like map colouring). Room capacity gives global constraints, and "no student has two exams in one day" gives more. Universities solve this every term with constraint solvers that combine propagation and search.</p>')}
<p>The students in the scene would never say &ldquo;constraint&rdquo;. They say: &ldquo;I have two exams on Tuesday morning!&rdquo; That is an edge in the graph.</p>
<h3>A second example: the market stalls of Lublin</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Magda has been organising the Saturday market in a suburb of Lublin for a year. There are six stalls for six places in a row. Some places have electricity and some do not, some lie in the sun and some in the shade. Every Friday evening there are arguments on the phone. This time her nephew Kuba is visiting, and he says: &ldquo;Don&rsquo;t phone. Write down what everybody says, as a rule.&rdquo;</p>
<p>They take six slips of paper and write the names on them: fish, cheese, bread, flowers, honey, coffee. Next to each one they write the numbers of the places, 1 to 6. &ldquo;Those are the domains,&rdquo; says Kuba. Magda looks at him. &ldquo;Those are the places,&rdquo; she says.</p>
<p>First the rules that concern only one. The fish needs electricity, and there is electricity only at 1, 2 and 3. So 4, 5 and 6 are crossed out. The coffee needs electricity too. Flowers need shade, that is 5 or 6. &ldquo;That was node consistency,&rdquo; says Kuba. &ldquo;That was common sense,&rdquo; says Magda.</p>
<p>Then the rules between two. The cheese must not be next to the fish, because of the smell. The bread has to be next to the cheese. Coffee does not want to be beside the fish either. And honey wants to be at the edge, 1 or 6.</p>
<p>&ldquo;The fish at 2 would have neighbours 1 and 3,&rdquo; says Kuba. &ldquo;Coffee also only has 1, 2 and 3 left. If the fish is at 2, there is no place for the coffee.&rdquo; He crosses out the 2 for the fish. For the same reason the 2 goes for the coffee. So one is at 1 and the other at 3. &ldquo;Wait,&rdquo; says Magda, &ldquo;then honey can&rsquo;t have the 1 any more. One of the two is always there.&rdquo; Honey only has 6 left. And with that the 6 is gone for the flowers, so they are at 5.</p>
<p>Left are 2 and 4 for the cheese and the bread. But they have to be side by side, and 2 and 4 are not. Nobody says anything. All the slips have at least one number on them, and yet it does not work. &ldquo;So there&rsquo;s no solution,&rdquo; says Kuba. &ldquo;Then I know at last why there&rsquo;s an argument every Friday,&rdquo; says Magda.</p>
<p>She goes through the rules again and asks herself with each one what would happen if it were broken. Fish without electricity: impossible, the ice melts. Bread not beside the cheese: &ldquo;They just like chatting.&rdquo; She crosses out this rule. Now the cheese goes to 4 if the fish is at 1, for 2 would be beside it. Bread at 2, coffee at 3. She rings up all six in ten minutes. The baker is offended for about as long as it takes to drink a cup of coffee, which is now right next to him.</p>
<h3>A wrong belief: if everybody still has a possibility, then there is a solution</h3>
<p>Kuba and Magda saw it: every slip still had at least one number, and yet it was impossible. Arc consistency only looks at two at a time. It can prove that something does not work, namely when a list becomes empty. It cannot prove that something does work, as long as there are several values left. Then one has to try it out. How to do that without going mad is in the next chapter.</p>
''', kw=['seating plan', 'dual graph', 'Alldiff propagator', 'lazy clause generation', 'tree width', 'timetabling'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>If only the finished plan counts and one can write down rules, then it is a CSP: variables, domains, constraints. Because the rules can be seen, one can cross things out before one tries anything. For each value there has to be a partner at each neighbour, otherwise it goes. Whoever loses a value makes it necessary to ask others again. An empty list is a proof that it does not work. And a well-chosen variable often saves a whole rule.</p>
{recap([
    'A <b>CSP</b> is variables X, domains D and constraints C. A solution assigns every variable with no constraint broken. Only the final assignment matters.',
    'Examples: Australia map colouring (3<sup>7</sup> = 2,187 assignments, 18 solutions), N queens (Boolean X<sub>ij</sub> or one variable per column), and car assembly scheduling with precedence and disjunctive constraints.',
    'Constraints are unary, binary, global (Alldiff) or soft (preferences).',
    '<b>Arc consistency</b>: every value of X has a partner in Y. <b>AC-3</b> repeats REVISE until no arc changes, in O(c d³).',
    'Outcomes: an empty domain means no solution, single values give the unique solution, otherwise search is needed. A &lt; B &lt; C with {1, 2, 3} gives A = 1, B = 2, C = 3.',
    'Forward checking only looks at the arcs from the variable just assigned. Arc consistency looks at all arcs and finds failures earlier.'],
    'chapter 5.2 searches for solutions with backtracking and the MRV, degree and LCV heuristics.')}
<p>Something for today: take an appointment that several people have to agree on. Write down for each of them the days that are possible, and the rules between two of them. Cross out until nothing changes any more. Notice whether you had to try out anything at all.</p>
{nbcard('csp-basics', 'Check map colourings, run AC-3 on the slide network, then write REVISE and AC-3 yourself and count the solutions of a small map.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A CSP is defined by', ['States and actions', 'Variables, domains and constraints', 'A heuristic and a cost', 'A population'], 1,
       'Three parts.', 'X, D and C.')
K.quiz('e', 'In Australia map colouring, how many colours does each domain have?', ['2', '3', '4', '7'], 1,
       'Red, green, blue.', 'D<sub>i</sub> = {red, green, blue}.')
K.quiz('e', 'Which region has no constraints with the others?', ['SA', 'NSW', 'T', 'WA'], 2,
       'An island.', 'Tasmania has no neighbours on the mainland, so any colour works.')
K.quiz('e', 'B ≠ 3 is a', ['Unary constraint', 'Binary constraint', 'Global constraint', 'Preference'], 0,
       'One variable.', 'It involves only B.')
K.quiz('m', 'An arc (X, Y) is arc consistent if', ['X and Y have equal domains', 'Every value of X has some value of Y that satisfies the constraint', 'Y has one value', 'X is assigned'], 1,
       'Support.', '∀ x ∃ y: r(x, y).')
K.quiz('m', 'After AC-3, every domain has exactly one value. This means', ['No solution', 'The unique solution is found', 'Search is still needed', 'AC-3 failed'], 1,
       'Slide 6.', 'Single values mean the unique solution.')
K.quiz('m', 'AC-3 on A &lt; B &lt; C with domains {1, 2, 3} gives', ['A = 1, B = 2, C = 3', 'A = 3, B = 2, C = 1', 'No solution', 'A = 1, B = 3, C = 2'], 0,
       'Only one way.', 'Each value is forced.')
K.quiz('m', 'In car assembly scheduling, "the two axles cannot be fitted at the same time" is a', ['Unary constraint', 'Precedence constraint', 'Disjunctive constraint', 'Soft constraint'], 2,
       'Either one first.', 'Axle<sub>F</sub> + 10 ≤ Axle<sub>B</sub> or Axle<sub>B</sub> + 10 ≤ Axle<sub>F</sub>.')
K.quiz('h', 'What is the cost of AC-3 with c constraints and domain size d?', ['O(c d)', 'O(c d²)', 'O(c d³)', 'O(d<sup>c</sup>)'], 2,
       'd re-adds times d² checks.', 'Each arc can return to the queue d times, and REVISE costs d².')
K.quiz('h', 'Why can AC-3 not prove that a triangle cannot be coloured with 2 colours?', ['It has a bug', 'Each single arc is consistent, the problem is only visible with three variables at once', 'Triangles have no arcs', 'It needs unary constraints'], 1,
       'Pairs look fine.', '{red, blue} against {red, blue} is consistent for each pair. Path consistency is needed.')
K.quiz('x', 'In the style of a Berkeley CS188 exam: WA = red and Q = green are assigned. Which does forward checking miss that arc consistency catches?', ['NT has no colour', 'NT and SA are both forced to blue, but they are neighbours', 'V must be red', 'T must be green'], 1,
       'Two unassigned neighbours.', 'Forward checking only looks at arcs from WA and Q. AC-3 checks NT against SA and empties a domain.')
K.quiz('x', 'In the style of an Oxford exam: a naive CSP search lets any unassigned variable be chosen at each level. How many leaves does its tree have for n variables with domain size d?', ['d<sup>n</sup>', 'n! d<sup>n</sup>', 'n d', 'd!'], 1,
       'Choices per level.', 'n d at level 1, (n − 1) d at level 2, ..., giving n! d<sup>n</sup>. Commutativity cuts it to d<sup>n</sup>.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Complete assignments for Australia: 7 regions, 3 colours.', '2187', '3⁷.',
       ['3³ = 27.', '3⁶ = 729.', eq('3⁷ = 2,187')], check=3 ** 7)
K.calc('e', 'How many binary constraints does the Australia map have?', '9', 'Count neighbouring pairs.',
       ['WA-NT, WA-SA, NT-SA, NT-Q.', 'SA-Q, SA-NSW, SA-V, Q-NSW, NSW-V.', eq('4 + 5 = 9')], check=9)
K.calc('e', 'Arcs for AC-3 on the Australia map (each constraint gives 2).', '18', '2 × 9.',
       ['9 constraints.', 'Two directions each.', eq('18 arcs')], check=18)
K.calc('m', 'Number of solutions of the Australia map with 3 colours.', '18', 'SA, then the chain, then T.',
       ['SA: 3 choices.', 'The chain WA, NT, Q, NSW, V alternates the 2 other colours: 2 ways.', eq('3 × 2 × 3 (T) = 18')], check=18)
K.calc('m', 'Boolean formulation of 4 queens: how many complete assignments?', '65536', '16 variables, 2 values.',
       ['4 × 4 = 16 variables.', '2¹⁶.', eq('65,536')], check=2 ** 16)
K.calc('m', 'One variable per column for 4 queens: complete assignments?', '256', '4⁴.',
       ['4 variables.', '4 values each.', eq('256')], check=256)
K.calc('m', 'AC-3 bound c d³ for Australia: c = 9, d = 3.', '243', '9 × 27.',
       ['d³ = 27.', '9 × 27.', eq('243 checks at most')], check=243)
K.calc('h', 'Leaves of the naive tree for Australia: 7! × 3⁷.', '11022480', '5040 × 2187.',
       ['7! = 5,040.', '5,040 × 2,187.', eq('11,022,480')], check=5040 * 2187)
K.calc('h', 'Car assembly with domains {1, ..., 27} and 15 variables. How many complete assignments, as a power of 27? Give the exponent.', '15', '27<sup>15</sup>.',
       ['Each of the 15 tasks takes one of 27 start times.', 'd<sup>n</sup> = 27<sup>15</sup>.', eq('exponent 15, about 2.9 × 10²¹ assignments')], check=15)
K.calc('x', 'In the style of a CMU 15-381 problem: with A &lt; B, B &lt; C, C &lt; D and every domain {1, ..., 5}, how many values are left in dom(B) after AC-3?', '2', 'B needs one smaller and two larger values.',
       ['A ≥ 1 means B ≥ 2.', 'C ≤ 4 and D ≤ 5 mean B ≤ 3.', eq('dom(B) = {2, 3}, 2 values')], check=2)

# ---------------------------------------------------------------- assignments
K.assign('revise', 'm', 'REVISE and AC-3',
         '<p>Write <code>ac3(domains, less)</code>. domains is a dict of lists. less is a list of [X, Y] pairs meaning X &lt; Y. Run AC-3 and return the new domains as a dict of sorted lists, or None if a domain becomes empty.</p>',
         '''
def ac3(domains, less):
    # your code here
    pass
''', [("ac3({'A': [1, 2, 3], 'B': [1, 2, 3], 'C': [1, 2, 3]}, [['A', 'B'], ['B', 'C']])", {'A': [1], 'B': [2], 'C': [3]}),
      ("ac3({'A': [1, 2, 3, 4, 5], 'B': [1, 2, 3, 4, 5], 'C': [1, 2, 3, 4, 5], 'D': [1, 2, 3, 4, 5]}, [['A', 'B'], ['B', 'C'], ['C', 'D']])", {'A': [1, 2], 'B': [2, 3], 'C': [3, 4], 'D': [4, 5]}),
      ("ac3({'A': [1, 2], 'B': [1, 2], 'C': [1, 2]}, [['A', 'B'], ['B', 'C']])", None),
      ("ac3({'X': [3], 'Y': [1, 5]}, [['X', 'Y']])", {'X': [3], 'Y': [5]})],
         '''
def ac3(domains, less):
    dom = {}
    for v in domains:
        dom[v] = list(domains[v])
    arcs = []
    for x, y in less:
        arcs.append([x, y, "lt"])
        arcs.append([y, x, "gt"])
    queue = list(arcs)
    while len(queue) > 0:
        x, y, kind = queue.pop(0)
        removed = False
        for vx in dom[x][:]:
            support = False
            for vy in dom[y]:
                if (kind == "lt" and vx < vy) or (kind == "gt" and vx > vy):
                    support = True
            if not support:
                dom[x].remove(vx)
                removed = True
        if removed:
            if len(dom[x]) == 0:
                return None
            for arc in arcs:
                if arc[1] == x and arc[0] != y and arc not in queue:
                    queue.append(arc)
    for v in dom:
        dom[v].sort()
    return dom
''', 'Make two arcs per constraint, one "less than" and one "greater than". After a removal from X, put back every arc (Z, X).', '<p>The third test has 3 variables in a chain but only 2 values, so a domain empties.</p>')
K.assign('count', 'e', 'Count the colourings of a map',
         '<p>Write <code>count_colourings(regions, borders, k)</code> that returns how many ways the regions can be coloured with k colours so that no two bordering regions share a colour. Try every complete assignment.</p>',
         '''
def count_colourings(regions, borders, k):
    # your code here
    pass
''', [("count_colourings(['WA', 'NT', 'SA', 'Q', 'NSW', 'V', 'T'], [['WA', 'NT'], ['WA', 'SA'], ['NT', 'SA'], ['NT', 'Q'], ['SA', 'Q'], ['SA', 'NSW'], ['SA', 'V'], ['Q', 'NSW'], ['NSW', 'V']], 3)", 18),
      ("count_colourings(['A', 'B', 'C'], [['A', 'B'], ['B', 'C'], ['A', 'C']], 2)", 0),
      ("count_colourings(['A', 'B'], [['A', 'B']], 3)", 6)],
         '''
def count_colourings(regions, borders, k):
    n = len(regions)
    count = 0
    for code in range(k ** n):
        colour = {}
        rest = code
        for r in regions:
            colour[r] = rest % k
            rest = rest // k
        good = True
        for a, b in borders:
            if colour[a] == colour[b]:
                good = False
        if good:
            count = count + 1
    return count
''', 'Turn each number from 0 to k<sup>n</sup> − 1 into a colouring by writing it in base k.', '<p>This brute force tries all 2,187 colourings of Australia. Chapter 5.2 does the same job far faster with backtracking.</p>')

K.must('CSP', 'Variables X, domains D, constraints C. Solution: complete and consistent assignment.')
K.must('Examples', 'Australia: 3<sup>7</sup> = 2,187 assignments, 18 solutions. N queens with X<sub>ij</sub> ∈ {0, 1}. Car assembly with precedence T1 + d1 ≤ T2 and disjunctive constraints.')
K.must('Arc consistency', '∀ x ∈ dom(X) ∃ y ∈ dom(Y): r(x, y). AC-3 costs O(c d³).')
K.must('Three outcomes', 'Empty domain: no solution. All singletons: unique solution. Otherwise search.')
K.must('Forward checking against AC-3', 'FC checks arcs from the newly assigned variable only. AC-3 checks every arc and finds failures earlier.')

T = K.topic(
    slug='csp-basics', topic='csp-basics', step=(5, 'Constraint satisfaction', 'cai-csp', 'Problems made of variables, domains and constraints: arc consistency, backtracking with smart ordering, and local search.', 'College'),
    title='Constraint satisfaction problems and arc consistency', short='CSPs and AC-3', badge='5.1', minutes=50,
    lead='Some problems are best written as variables that need values under rules. Learn to formulate map colouring, N queens and job scheduling as CSPs, and to shrink domains with node and arc consistency and the AC-3 algorithm.',
    desc='Variables, domains and constraints, the Australia map, N queens with Boolean variables, car assembly scheduling, types of constraints, node and arc consistency, AC-3 with the slide example, its O(cd³) cost, forward checking against arc consistency and higher consistency.',
    summary='CSP formulation, constraint types, node and arc consistency, AC-3 and its three outcomes.',
    keywords=['constraint satisfaction', 'CSP', 'AC-3', 'arc consistency', 'map colouring', 'job scheduling', 'N queens'],
    recap='<p>Write the problem as variables, domains and constraints, then let arc consistency remove values that cannot work.</p>',
    nb={'check': 'Checking a map colouring', 'ac3': 'AC-3 on the slide network A < B < C'})
