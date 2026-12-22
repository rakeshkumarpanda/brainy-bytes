# Discovery and scoping 2.4: problem decomposition. Checked against the Aced guides "Palantir forward deployed
# engineer interview" and "Forward deployed engineer interview: the definitive 2026 guide" (the decomposition round,
# its prompts and the method: clarify, stakeholders and metrics, inputs, subproblems, walking skeleton, iterate). These
# are single vendor reports, so the chapter labels them as reported. MECE and the walking skeleton are common practice.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, lab, story, field, script, tmpl

chapter('fd-decomp')
K = Kit()

K.code('fermi', r'''
# A Fermi estimate: break a number nobody knows into numbers you can guess, keep a low and a high value for each,
# and combine them. Made up company, round numbers.
import math

parts = [
    # (factor, low, high)
    ("staff", 20000, 20000),
    ("share who use IT help in a day", 0.05, 0.15),
    ("tickets per user who asks", 1, 2),
]
low = math.prod(p[1] for p in parts)
high = math.prod(p[2] for p in parts)
mid = math.sqrt(low * high)  # the geometric mean sits in the middle of a multiplied range
for name, lo, hi in parts:
    print(f"{name:32s} {lo:>8g} to {hi:<8g}")
print(f"Tickets a day: {low:,.0f} to {high:,.0f}, best single guess about {mid:,.0f}")
peak = mid * 0.5 / (3 * 3600)  # half of the day's tickets arrive in the 3 busiest hours
print(f"Peak load: about {peak:.2f} new tickets a second, so no special scaling is needed")
''')

K.code('leafcheck', r'''
# A decomposition as data: every leaf needs an input and an owner, and the build order comes from the dependencies
tree = {
    "Pay claims faster": ["Intake", "Checks", "Approval"],
    "Intake": ["Read forms", "Route inbox"],
    "Checks": ["Policy lookup"],
    "Approval": ["Review screen"],
}
leaves = {
    # leaf: (input data, owner at the customer, needs these leaves first)
    "Read forms": ("scanned PDF forms", "Claims IT", []),
    "Route inbox": ("shared inbox", "", []),
    "Policy lookup": ("policy API", "Platform team", []),
    "Review screen": ("form fields and policy status", "Claims team lead", ["Read forms", "Policy lookup"]),
}

def walk(node, depth=0):
    print("  " * depth + node)
    for child in tree.get(node, []):
        walk(child, depth + 1)

walk("Pay claims faster")
for leaf, (data, owner, _) in leaves.items():
    if not data or not owner:
        print(f"GAP: {leaf} has no {'owner' if not owner else 'input'}")

order, done = [], set()
while len(order) < len(leaves):
    ready = sorted(l for l, v in leaves.items() if l not in done and all(d in done for d in v[2]))
    if not ready:
        raise SystemExit("a loop in the dependencies")
    order += ready
    done.update(ready)
print("Build order:", " -> ".join(order))
''')

K.code('leafrank', r'''
# Which leaf first? Score impact (1-5), effort (1-5) and risk (1-5). High impact, low effort and low risk come first.
leaves = [
    ("Read forms", 5, 3, 2),
    ("Route inbox", 3, 1, 1),
    ("Policy lookup", 4, 2, 3),
    ("Fraud score", 5, 5, 5),
    ("Admin dashboard", 1, 2, 1),
]

def score(impact, effort, risk):
    return impact * (6 - effort) * (6 - risk)

for name, i, e, r in sorted(leaves, key=lambda x: score(*x[1:]), reverse=True):
    print(f"{name:16s} impact {i} effort {e} risk {r}  score {score(i, e, r):3d}")
''')

LEAF_TS = '''// Every leaf needs an input and an owner, then a build order from the dependencies (twin of the Python check)
type Leaf = { input: string; owner: string; needs: string[] };
const leaves: Record<string, Leaf> = {
  "Read forms": { input: "scanned PDF forms", owner: "Claims IT", needs: [] },
  "Route inbox": { input: "shared inbox", owner: "", needs: [] },
  "Policy lookup": { input: "policy API", owner: "Platform team", needs: [] },
  "Review screen": { input: "fields and policy status", owner: "Claims lead", needs: ["Read forms", "Policy lookup"] },
};

for (const [name, leaf] of Object.entries(leaves)) {
  if (!leaf.input || !leaf.owner) console.log(`GAP: ${name} has no ${leaf.owner ? "input" : "owner"}`);
}

const order: string[] = [];
while (order.length < Object.keys(leaves).length) {
  const ready = Object.keys(leaves)
    .filter((n) => !order.includes(n) && leaves[n].needs.every((d) => order.includes(d)))
    .sort();
  if (ready.length === 0) throw new Error("a loop in the dependencies");
  order.push(...ready);
}
console.log("Build order:", order.join(" -> "));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'Restate, clarify and label assumptions', f'''
{talk('If a friend says, plan a party, you do not start buying balloons. You ask: for whom, how many people, which day, what budget, and how will we know it went well? Decomposition starts the same way. A customer or an interviewer hands you a huge, fuzzy goal, such as improve traffic in a city. Before you split it, you say it back in your own words, ask who it is for and what success looks like, and write down every guess you are making as an assumption, so anyone can correct it.')}
{wwh('Problem decomposition is breaking a vague, open goal into smaller parts that do not overlap, that together cover the goal, and that each have an input, an owner and a way to measure them.',
     'A vague goal cannot be built, estimated or tested. Splitting it is how you find the first thing worth building and how you show an interviewer or a customer that you think clearly.',
     'Restate the goal. Ask who it serves and how success is measured. Label assumptions. Build a logic tree that is MECE. Map each leaf to inputs, process and outputs. Order the leaves by dependency. Build a thin walking skeleton first.')}
{story('The round that decides the loop', 'reported, 2026', '<p>Aced, an interview preparation company, reports that Palantir\u2019s FDE loop has decomposition, coding, re-engineering, learning and system design rounds, with no AI use allowed, and that the decomposition round, with prompts such as design a system to improve traffic in New York City, is the one that decides the loop. Treat these as reported details from one source. The method it describes is the one in this chapter: clarify the goal, find the stakeholders and metrics, list inputs, split into subproblems, build a walking skeleton, then iterate.</p>', 'https://www.aced.io/guides/palantir-forward-deployed-engineer-interview')}
{steps('The first five minutes', [
    '<b>Restate</b>: say the goal back in one sentence and ask if that is right.',
    '<b>Who</b>: who uses the result, who pays, who decides, who is affected.',
    '<b>Success</b>: one number that would show it worked, and by when.',
    '<b>Constraints</b>: budget, time, data, laws and systems that cannot change.',
    '<b>Assumptions</b>: write each guess as A1, A2, A3, so you can point at it later.'])}
{script('Clarifying a decomposition prompt', [
    ['Interviewer', 'Design a system to improve traffic in a big city.'],
    ['Candidate', 'Let me restate it: reduce the time people lose in traffic. Is the goal shorter commutes, fewer crashes or less pollution?'],
    ['Interviewer', 'Shorter commutes.'],
    ['Candidate', 'Who is the customer, the city transport department? And what can they change: signals, lanes, bus routes, prices?'],
    ['Interviewer', 'The transport department. Signals and bus lanes, not prices.'],
    ['Candidate', 'Then I will assume A1: we have live data from traffic sensors. A2: success is average peak commute time, measured monthly. I will split the problem now and come back to these.']])}
{note('Stop clarifying when you can state the goal, the user, the success metric and two or three constraints. Anything still unknown becomes a labelled assumption. In an interview that point usually comes within about five minutes, then you move on and say you will revisit the assumptions.', 'tip')}
''', kw=['problem decomposition', 'restate', 'clarifying questions', 'assumptions', 'success metric', 'interview timing'])

K.lesson('mece', 'Logic trees that are MECE', f'''
{talk('Think of cutting a pizza. Good slices do not overlap, so nobody gets the same bite twice, and together they cover the whole pizza, so no piece is left in the box. A good split of a problem works the same way. Management consultants call it MECE: mutually exclusive, nothing counted twice, and collectively exhaustive, nothing left out. You draw it as a tree. The goal is the trunk, the big parts are branches, and the small parts you can act on are leaves.')}
{viz('fddecomptree')}
{table(['Way to split', 'Example for claims paid faster', 'Watch out for'], [
    ['By stage of a process', 'Intake, checks, approval, payment', 'Steps that run in parallel'],
    ['By a formula', 'Days = wait time + work time', 'The formula must really add up'],
    ['By who', 'Customers, handlers, team leads, finance', 'People with two roles'],
    ['By type', 'Simple claims, complex claims, disputed claims', 'An other bucket that hides most cases'],
    ['Internal and external', 'Causes we control and causes we do not', 'Pretending the outside world can be changed']])}
{field('logic trees', [
    ['Two branches both mention scanned forms', 'Pick one home for the leaf, rename the other, and tell the person who owns each branch'],
    ['A branch has only one leaf', 'Either split it further or fold it into its parent'],
    ['Everything lands in other', 'Your split does not match the real work. Try a different way to split'],
    ['The customer says you missed something', 'Good. Add the branch and thank them. That is the point of drawing it']])}
''', kw=['MECE', 'logic tree', 'issue tree', 'mutually exclusive', 'collectively exhaustive'])

K.lesson('fermi', 'Fermi estimates for scale', f'''
{talk('How many piano tuners are in a big city? Nobody knows, but you can guess: how many people, how many homes have a piano, how often a piano gets tuned, how many pianos one tuner can do in a year. Multiply and you get an answer that is often right within a factor of a few. This is a Fermi estimate, named after a physicist who loved them. In decomposition you use it to size the problem: how many users, how many records, how many requests at the busiest hour. The size decides whether a spreadsheet will do or you need a real system.')}
{run('fermi')}
{table(['Number to estimate', 'Break it into', 'Why it matters'], [
    ['Users', 'staff &times; share who do the task', 'Licences, training and support load'],
    ['Records', 'items a day &times; days kept', 'Storage and search size'],
    ['Peak requests a second', 'requests a day &times; share at peak &divide; seconds in the peak', 'Whether one server is enough'],
    ['Cost a month', 'tasks &times; cost per task', 'Fits the business case or not']])}
{note('Keep a low and a high value for each factor and say the range out loud. When factors multiply, the geometric mean, the square root of low &times; high, is a fair single guess. Write each factor as an assumption the customer can correct.', 'tip')}
''', kw=['Fermi estimation', 'order of magnitude', 'back of the envelope', 'sizing', 'peak load'])

K.lesson('ipo', 'Inputs, process, outputs and owners', f'''
{talk('Every leaf of your tree is a little machine. Something goes in, something happens, something comes out. A juice machine takes oranges, squeezes them and gives juice. For each leaf, write the input data, the process, the output and the person at the customer who owns it. If you cannot name the input, you do not know where the data comes from yet. If you cannot name the owner, nobody can say yes to it. Both gaps go on your list of questions.')}
{table(['Leaf', 'Input', 'Process', 'Output', 'Owner'], [
    ['Read forms', 'Scanned PDF forms', 'Extract 14 fields with a model, check formats', 'Filled claim fields with confidence', 'Claims IT'],
    ['Route inbox', 'Shared inbox', 'Sort by type and urgency', 'A queue per handler', '<b>unknown</b>'],
    ['Policy lookup', 'Policy API', 'Fetch status by policy number', 'Active or lapsed', 'Platform team'],
    ['Review screen', 'Fields and policy status', 'Show, edit and approve', 'An approved claim', 'Claims team lead']])}
{run('leafcheck')}
{ts('leaf_check.ts', LEAF_TS, {2: 'Each leaf records its input, its owner and the leaves it needs first.', 11: 'A missing input or owner is a gap to raise.', 17: 'Take every leaf whose needs are already built.', 18: 'Sort so the order is the same on every run.', 19: 'Nothing ready but leaves remain means a loop.'})}
{deep('Trade offs and failure modes per leaf', '<p>For each leaf, write one trade off and one failure mode. Read forms: a bigger model is more accurate but slower and dearer, and it fails on handwriting. Route inbox: rules are easy to explain but miss new claim types, and the inbox can flood after a storm. Policy lookup: a cache is fast but can be stale after renewals. Writing these down early turns surprises into tests and into the risk log of the scope.</p>')}
''', kw=['inputs process outputs', 'owner', 'data source', 'trade offs', 'failure modes'])

K.lesson('skeleton', 'Dependency order and the walking skeleton', f'''
{talk('When you build a house, the foundation comes before the walls and the walls before the roof. Software parts depend on each other the same way. Sort the leaves so that each comes after the parts it needs. Then, instead of perfecting one layer at a time, build a very thin version of every part on the path from the data to the screen the user sees, all connected. That thin but working path is called a walking skeleton. Users can try it in weeks, and every later week makes it fatter.')}
{viz('fddecompskel')}
{versus('Layer by layer or walking skeleton', ['', 'Layer by layer', 'Walking skeleton'], [
    ['First thing users see', 'After every layer is done', 'In the first weeks'],
    ['Integration problems found', 'At the end', 'At the start'],
    ['Risk if time runs out', 'Nothing works end to end', 'A thin version works'],
    ['Feedback', 'Late and expensive', 'Early and cheap']],
    'Build the thinnest path that works end to end, then grow it.')}
{see('agents', 'ag-when', 'Workflow or agent: choosing the simplest design', 'The simplest design that works is usually the right walking skeleton.')}
''', kw=['dependency order', 'topological sort', 'walking skeleton', 'MVP', 'thin slice', 'iteration'])

K.lesson('prioritise', 'Which leaf first', f'''
{talk('Once the tree is drawn, you still cannot build every leaf at once. Score each leaf on three things. Impact: how much of the goal does it move? Effort: how many days to build? Risk: how likely is it to go wrong or be blocked? High impact, low effort and low risk come first. Then say your choice out loud with the reason, for example: I will start with reading forms, because it removes the biggest wait and the data is already approved. Saying why is what customers and interviewers listen for.')}
{run('leafrank')}
{table(['Leaf', 'Impact', 'Effort', 'Risk', 'Decision'], [
    ['Route inbox', '3', '1', '1', 'Do now, a quick win'],
    ['Read forms', '5', '3', '2', 'Core of the walking skeleton'],
    ['Policy lookup', '4', '2', '3', 'Needed by the review screen, start the access request now'],
    ['Fraud score', '5', '5', '5', 'Iteration 2, after the data is proven'],
    ['Admin dashboard', '1', '2', '1', 'Later, nice to have']])}
{note('The score is a way to start the talk, not a formula to obey. A low score leaf that unblocks everything else, such as an access request, still goes first.', 'warn')}
''', kw=['prioritisation', 'impact effort risk', 'sequencing', 'first leaf'])

K.lesson('bank', 'A practice bank of decomposition prompts', f'''
{talk('Decomposition is a skill you get better at with practice, like a sport. Here are ten prompts of the kind FDE interviews and real customers bring, each with an outline of a strong answer. Try each on paper for 20 minutes: clarify, split, size, order, choose the first leaf. Then compare with the outline. The outlines are not the only right answers. They show the shape a good answer has.')}
{table(['Prompt', 'Clarify first', 'Branches', 'Walking skeleton'], [
    ['Improve traffic in a big city', 'Goal: commute time, crashes or pollution. Levers allowed', 'Demand, road supply, flow control, public transport', 'Live sensor feed, signal timing model, one corridor'],
    ['Sensor data ingest for a non technical plant manager', 'What decision the manager makes, how often', 'Collect, clean, store, show, alert', 'One sensor type to one daily email'],
    ['Plan hospital beds for next week', 'Which wards, what decision, how far ahead', 'Admissions, length of stay, discharges, staffing', 'Yesterday\u2019s census to a simple forecast on a screen'],
    ['Deflect calls in a call centre', 'Which call types, what counts as deflected', 'Call reasons, self service content, routing, hand off to a person', 'Top 3 call reasons answered by text with a hand off'],
    ['Flag fraud for a small bank', 'Which fraud, cost of a false alarm', 'Data, rules, scoring, review queue, feedback', 'Two rules to a review queue with outcomes'],
    ['Cut stock outs for a retailer', 'Which stores and products, current rate', 'Demand, ordering, delivery, shelf stocking', 'One store, top 50 products, daily reorder list'],
    ['Speed up contract review for a law firm', 'Which contracts and clauses, who reviews', 'Intake, clause finding, risk rules, review, sign off', 'Find one clause type in one contract type'],
    ['Schedule field technicians', 'Jobs a day, skills, travel limits', 'Jobs, people, travel, parts, changes in the day', 'One region, next day plan, manual edits'],
    ['Forecast supply chain delays', 'Which lanes, how early is useful', 'Suppliers, transport, ports, weather, orders', 'One lane, a late order list each morning'],
    ['Build a school timetable', 'Rules that cannot bend, rules that can', 'Teachers, rooms, classes, subjects, constraints', 'One year group, hard rules only']])}
{tmpl('decomposition answer outline', """Prompt: plan hospital beds for next week (made up practice answer)

Restate: help ward managers know by Friday how many beds each ward needs next week.
Who: ward managers (users), operations director (decides), patients (affected).
Success: fewer days with patients waiting in A and E for a bed. Measured weekly.
Assumptions: A1 a daily bed census exists. A2 admissions follow a weekly pattern. A3 no new ward opens.

Fermi: 600 beds, average stay 5 days, so about 120 discharges and 120 admissions a day.

Tree: admissions (planned, emergency) | length of stay (by ward) | discharges (by day) | staffing (nurses per bed)
Leaves to inputs and owners: census (bed office), planned list (theatres), staffing (nursing office).
Order: census feed, forecast, ward screen. Staffing view waits for iteration 2.
First leaf: the census feed, because every other leaf needs it and its owner already agreed.
Risks: census is entered late at weekends. Trade off: a simple average beats a complex model until we have a month of data.""")}
{see('mlops', 'mlops-system-design', 'Designing an ML system end to end', 'When a leaf becomes a model, this chapter takes it from data to a deployed service.')}
''', kw=['decomposition practice', 'interview prompts', 'case interview', 'answer outline', 'NYC traffic'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Clarify first</b>: restate, who, success metric, constraints and labelled assumptions, in about five minutes.',
    '<b>MECE tree</b>: branches that do not overlap and together cover the goal.',
    '<b>Fermi</b>: size users, records and peak load from guesses with a low and a high value.',
    '<b>Leaves</b>: each with input, process, output, owner, a trade off and a failure mode.',
    '<b>Order and skeleton</b>: sort by dependency, then build the thinnest end to end path first.',
    '<b>First leaf</b>: high impact, low effort, low risk, and say why out loud.'],
    'Discovery and scoping 2.5: scope, estimates and the statement of work.')}
{ladder(
    '<p>Break a big job into smaller jobs that do not overlap.</p>',
    '<p>Draw a MECE tree, size it with a Fermi estimate and map each leaf to input and owner.</p>',
    '<p>Order leaves by dependency, choose a walking skeleton and defend the first leaf.</p>',
    '<p>Decompose ambiguous problems live, with stakeholders in the room, and turn the tree into a plan and a scope.</p>')}
{grow('Split one chore at home into a MECE tree.', 'Work three prompts from the practice bank in 20 minutes each.', 'Run a decomposition with a real team and turn it into a scope.')}
{lab('Decompose a prompt end to end', 'Pick a prompt from the practice bank. Restate it, write three assumptions, draw the tree in the logic tree animation, estimate the scale with the Fermi program, list leaves with inputs and owners in the leaf check program, and find the walking skeleton with the skeleton animation. Time yourself: five minutes to clarify, fifteen for the rest.')}
{files('Two tasks: find leaves that sit in two branches, and compute a build order from dependencies.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does MECE stand for?', ['Many experts, clear estimates', 'Mutually exclusive, collectively exhaustive', 'Minimum effort, compact execution', 'Model, evaluate, compare, explain'], 1, 'No overlap, no gaps.', 'Parts do not overlap and together cover the whole.')
K.quiz('e', 'What is the first step with a vague goal?', ['Pick a database', 'Restate it and ask who it serves and how success is measured', 'Write code', 'Draw the UI'], 1, 'Clarify.', 'You cannot split what you have not understood.')
K.quiz('e', 'What is a walking skeleton?', ['A Halloween demo', 'A thin version of every part on the path to the output, working end to end', 'The database only', 'A slide deck'], 1, 'Thin and connected.', 'Users can try it early, and integration problems appear early.')
K.quiz('m', 'Two branches both contain scanned forms. Which MECE rule is broken?', ['Collectively exhaustive', 'Mutually exclusive', 'Neither', 'Both'], 1, 'Counted twice.', 'A leaf should live in one branch only.')
K.quiz('m', 'Why label assumptions as A1, A2, A3?', ['It looks neat', 'So anyone can point at a guess and correct it later', 'Lawyers need it', 'To slow down'], 1, 'Visible guesses.', 'Labelled assumptions turn hidden risk into questions.')
K.quiz('m', 'A Fermi estimate gives 2,000 to 8,000 tickets a day. What is a fair single guess?', ['5,000', '4,000', '8,000', '2,000'], 1, 'Geometric mean.', 'The square root of 2,000 &times; 8,000 is 4,000.')
K.quiz('m', 'A leaf has an input but no owner. What do you do?', ['Build it anyway', 'Raise it as a question: nobody can say yes to it yet', 'Delete the leaf', 'Become the owner'], 1, 'Owner gap.', 'Every leaf needs a named owner at the customer.')
K.quiz('h', 'Your dependency sort finds nothing ready while parts remain. What does that mean?', ['The plan is done', 'There is a loop in the dependencies to break', 'Add more servers', 'Sort alphabetically'], 1, 'Nothing can start.', 'A cycle means two parts wait on each other.')
K.quiz('h', 'A leaf scores low but unblocks every other leaf, such as an access request. Where does it go?', ['Last', 'First, despite the score', 'Nowhere', 'Iteration 2'], 1, 'The score starts the talk.', 'Dependencies beat the score.')
K.quiz('h', 'When should you stop clarifying in a decomposition interview?', ['Never', 'When you can state goal, user, metric and a few constraints, with the rest labelled as assumptions', 'After 30 minutes', 'Before asking anything'], 1, 'About five minutes.', 'Then move on and revisit the assumptions later.')
K.quiz('h', 'How should you treat the reported Palantir loop details from Aced?', ['As official Palantir policy', 'As reported details from one source', 'As fiction', 'As a law'], 1, 'Single source.', 'Label single vendor reports as reported.')
K.quiz('x', 'Interview: design a system to improve traffic in a big city. What does a strong first ten minutes look like?', ['Pick a machine learning model', 'Restate, ask the goal and levers, label assumptions, draw a MECE tree such as demand, road supply, flow control and public transport, size it, then pick a walking skeleton for one corridor', 'List every city in the world', 'Talk about the budget only'], 1, 'Method out loud.', 'Interviewers score the structure and the reasons, not a single right answer.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A company has 20,000 staff and about 1 in 10 asks IT for help each day. How many tickets a day?', '2000', 'Staff times share.', ['Share: 1 in 10 = 0.1.', '20,000 &times; 0.1.', eq('2,000 tickets a day')], check=2000)
K.calc('e', 'A tree has 4 branches with 3 leaves each. How many leaves?', '12', 'Branches times leaves.', ['Branches: 4.', 'Leaves each: 3.', eq('4 &times; 3 = 12 leaves')], check=12)
K.calc('m', 'A system gets 720,000 requests a day, and half arrive in the 4 busiest hours. How many requests a second at peak?', '25', 'Peak requests over peak seconds.', ['Peak requests: 720,000 / 2 = 360,000.', 'Peak seconds: 4 &times; 3,600 = 14,400.', eq('360,000 / 14,400 = 25 a second')], check=25)
K.calc('m', 'A leaf has impact 5, effort 2 and risk 1. With score = impact &times; (6 &minus; effort) &times; (6 &minus; risk), what is the score?', '100', 'Fill in the formula.', ['6 &minus; 2 = 4.', '6 &minus; 1 = 5.', eq('5 &times; 4 &times; 5 = 100')], check=100)
K.calc('h', 'A Fermi range runs from 2,000 to 8,000. What is the geometric mean?', '4000', 'Square root of the product.', ['2,000 &times; 8,000 = 16,000,000.', 'Square root of 16,000,000.', eq('4,000')], check=4000)
K.calc('h', 'A needs nothing. B needs A. C needs B. D needs A. E needs D and C. How many dependency levels are there?', '4', 'Level = 1 + the deepest need.', ['A is level 1. B and D are level 2.', 'C is level 3.', eq('E needs C, so E is level 4')], check=4)
K.calc('h', 'The output needs parts P and Q. P needs R. Q needs R. Parts S and T are needed by nobody. Out of 6 parts, how many are in iteration 1?', '4', 'Walk back from the output.', ['Output, P and Q.', 'R through P and Q.', eq('4 parts: output, P, Q, R')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('overlap', 'e', 'Find leaves in two branches',
         '<p>Write <code>overlap(branches)</code>. branches is a dictionary from a branch name to a list of leaf names. Return a sorted list of the leaf names, in lower case, that appear in more than one branch. Compare leaves in lower case.</p>',
         '''
def overlap(branches):
    # your code here
    pass
''', [('overlap({"Intake": ["Scanned forms", "Inbox"], "Forms": ["scanned forms"]})', ['scanned forms']), ('overlap({"A": ["x"], "B": ["y"]})', []), ('overlap({"A": ["b", "a"], "B": ["a", "b"], "C": ["c"]})', ['a', 'b'])],
         '''
def overlap(branches):
    where = {}
    for name, leaves in branches.items():
        for leaf in leaves:
            where.setdefault(leaf.lower(), set()).add(name)
    return sorted(k for k, v in where.items() if len(v) > 1)
''', 'Map each lower case leaf to the set of branches it appears in.', '<p>A leaf in two branches means two people may build the same thing.</p>')
K.assign('order', 'm', 'Build order from dependencies',
         '<p>Write <code>build_order(parts)</code>. parts is a dictionary from a part name to the list of parts it needs. Repeat: take every part not yet placed whose needs are all placed, sort them alphabetically and add them to the order. Return the order as a list. If at some point nothing can be placed but parts remain, return <code>"loop"</code>.</p>',
         '''
def build_order(parts):
    # your code here
    pass
''', [('build_order({"a": [], "b": ["a"], "c": ["b"]})', ['a', 'b', 'c']), ('build_order({"ui": ["api", "db"], "api": ["db"], "db": []})', ['db', 'api', 'ui']), ('build_order({"x": ["y"], "y": ["x"]})', 'loop'), ('build_order({"b": [], "a": [], "c": ["a", "b"]})', ['a', 'b', 'c'])],
         '''
def build_order(parts):
    order = []
    while len(order) < len(parts):
        ready = sorted(p for p, needs in parts.items() if p not in order and all(n in order for n in needs))
        if not ready:
            return "loop"
        order.extend(ready)
    return order
''', 'Keep looping while some parts are unplaced, and stop with loop when a round places nothing.', '<p>The same order tells the team what can start today and what must wait.</p>')

K.must('Clarify', 'Restate the goal, name who it serves and the success metric, and label every assumption.')
K.must('MECE', 'Split so parts do not overlap and together cover the goal. Fix overlaps and ask what is missing.')
K.must('Fermi', 'Size the problem from guesses with low and high values. The geometric mean is a fair single guess.')
K.must('Leaves', 'Every leaf has an input, an owner, a trade off and a failure mode.')
K.must('Walking skeleton', 'Order by dependency, then build the thinnest end to end path first and grow it.')

T = K.topic(
    slug='fd-decomp', topic='fd-decomp', step=(2, 'Break it down and agree it', 'fd-d2', 'Decompose a vague ask and turn it into a signed scope with acceptance tests.', 'Intermediate'),
    title='Problem decomposition', short='Problem decomposition', badge='2.4', minutes=50,
    lead='Break an open ended problem into MECE parts, define success, size it with Fermi estimates, map each leaf to inputs and owners, order the work by dependency and build a walking skeleton first, with a practice bank of ten decomposition prompts.',
    desc='problem decomposition, MECE, logic tree, issue tree, clarifying questions, assumptions, Fermi estimation, inputs process outputs, dependency order, topological sort, walking skeleton, MVP, decomposition interview, FDE',
    summary='Break an open ended problem into MECE parts, define success, map inputs and sketch a walking skeleton before going deep.',
    keywords=['decomposition', 'MECE', 'Fermi', 'walking skeleton', 'logic tree'],
    recap='<p>Clarify, split without overlap or gaps, size it, give every leaf an input and an owner, and build the thinnest working path first.</p>',
    added='2026-12-19')
