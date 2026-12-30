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
<h3>&ldquo;We should do something for grandpa&rdquo;</h3>
<p>It is Sunday, coffee, five grown-up children around a table. Somebody says: &ldquo;We should do something for grandpa.&rdquo; Everybody nods. One is already thinking of a cruise, the second of a new armchair, the third of somebody who does the shopping for him. In half an hour they will be arguing, and nobody will know why.</p>
<p>If somebody had asked at the beginning &ldquo;What exactly do we want to achieve?&rdquo;, it would have come out that grandpa has been alone since March and hardly goes out any more. For this an armchair is the wrong thing, and so is a cruise.</p>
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
<h3>Say it back</h3>
<p>The most useful sentence in this whole chapter is: &ldquo;Let me say it in my own words.&rdquo; It costs ten seconds. In half of all cases the other person says &ldquo;Yes, exactly&rdquo;, and in the other half they say &ldquo;No, not quite&rdquo;, and then you have saved yourself three weeks.</p>
<p>With &ldquo;improve the traffic&rdquo; there are at least three quite different jobs in it. If commutes should become shorter, you look at the traffic lights in the evening. If there should be fewer crashes, you look at a few dangerous crossings, and maybe the cars should even drive more slowly. If the air should become cleaner, you look at buses. Whoever does not ask picks one of these without noticing.</p>
{script('Clarifying a decomposition prompt', [
    ['Interviewer', 'Design a system to improve traffic in a big city.'],
    ['Candidate', 'Let me restate it: reduce the time people lose in traffic. Is the goal shorter commutes, fewer crashes or less pollution?'],
    ['Interviewer', 'Shorter commutes.'],
    ['Candidate', 'Who is the customer, the city transport department? And what can they change: signals, lanes, bus routes, prices?'],
    ['Interviewer', 'The transport department. Signals and bus lanes, not prices.'],
    ['Candidate', 'Then I will assume A1: we have live data from traffic sensors. A2: success is average peak commute time, measured monthly. I will split the problem now and come back to these.']])}
<h3>Guesses with a number</h3>
<p>You will not get an answer to everything, not even at a customer. Then you guess, but openly. A1: there is live data from sensors. A2: the average time in the evening counts.</p>
<p>The number in front of it has a purpose. In the second hour somebody can say: &ldquo;A1 is wrong, we only have that for the main roads.&rdquo; And you know at once which parts of your plan hang on A1. A guess that nobody wrote down still turns up, but in the seventh week, and then it is called a misunderstanding.</p>
{note('Stop clarifying when you can state the goal, the user, the success metric and two or three constraints. Anything still unknown becomes a labelled assumption. In an interview that point usually comes within about five minutes, then you move on and say you will revisit the assumptions.', 'tip')}
''', kw=['problem decomposition', 'restate', 'clarifying questions', 'assumptions', 'success metric', 'interview timing'])

K.lesson('mece', 'Logic trees that are MECE', f'''
<h3>Four people tidy up a garage</h3>
<p>If one person does &ldquo;the back&rdquo;, the second &ldquo;tools&rdquo;, the third &ldquo;whatever is lying around&rdquo; and the fourth &ldquo;the bicycles&rdquo;, then two people pick up the same pump and nobody touches the shelf on the left. In the evening each of them has worked hard.</p>
<p>If you divide it into four corners, it works. Each thing lies in exactly one corner, and there is no fifth one.</p>
<p>This is all that is behind the strange word MECE. Nothing twice, nothing forgotten.</p>
{viz('fddecomptree')}
<h3>The leaf that hangs in two places</h3>
<p>The animation begins with &ldquo;Pay insurance claims faster&rdquo; and grows four branches. Intake, checks, approval, form handling. Each gets leaves. It looks tidy.</p>
<p>Then the overlap is found. &ldquo;Scanned forms&rdquo; is under intake, and again under form handling. In a real project this means that two people each build a program that reads forms, and in the fifth week they find out over lunch.</p>
<p>And in the last step comes the more difficult question: what is missing? Two leaves that are the same can be found by a computer. Something that is not there, it cannot. Here nobody has thought about the customer who is waiting and would like to know how it is going. Yet the phone calls about this are perhaps a third of the work.</p>
<p>Choose &ldquo;My own goal&rdquo; and write a branch for each line, with a colon and commas. Then take the tree away from yourself for a minute and ask: who would be annoyed that they are not on it?</p>
{table(['Way to split', 'Example for claims paid faster', 'Watch out for'], [
    ['By stage of a process', 'Intake, checks, approval, payment', 'Steps that run in parallel'],
    ['By a formula', 'Days = wait time + work time', 'The formula must really add up'],
    ['By who', 'Customers, handlers, team leads, finance', 'People with two roles'],
    ['By type', 'Simple claims, complex claims, disputed claims', 'An other bucket that hides most cases'],
    ['Internal and external', 'Causes we control and causes we do not', 'Pretending the outside world can be changed']])}
<h3>How do you find the cut</h3>
<p>If you do not know how to begin, take the path the thing travels. A claim comes in, is checked, approved, paid. You can follow it with your finger, and with a path you notice when a piece is missing.</p>
<p>The second good way is a sum. &ldquo;Nine days are the waiting time plus the working time.&rdquo; This is not an opinion, it adds up. And already it says that you should look at the waiting, since there are only 20 minutes of work in it.</p>
<p>Do not divide it by departments if you can avoid it. Then each branch looks like somebody&rsquo;s area, and exactly between the areas is where things lie around.</p>
{field('logic trees', [
    ['Two branches both mention scanned forms', 'Pick one home for the leaf, rename the other, and tell the person who owns each branch'],
    ['A branch has only one leaf', 'Either split it further or fold it into its parent'],
    ['Everything lands in other', 'Your split does not match the real work. Try a different way to split'],
    ['The customer says you missed something', 'Good. Add the branch and thank them. That is the point of drawing it']])}
''', kw=['MECE', 'logic tree', 'issue tree', 'mutually exclusive', 'collectively exhaustive'])

K.lesson('fermi', 'Fermi estimates for scale', f'''
<h3>How many sweets are in the jar</h3>
<p>At the school fair there is a large jar. The children shout numbers: 100, 5,000, a million. One girl holds her hand against it. &ldquo;Ten next to each other, about ten rows round, and fifteen layers.&rdquo; She says 900. It was 1,040.</p>
<p>She had not known how many there were. She had split a question that nobody could answer into three that anybody could answer by looking.</p>
{run('fermi')}
<h3>Three factors and a range</h3>
<p>The program asks how many IT tickets come in per day in a company. 20,000 people, this is known. Of these between 5 and 15 percent ask for help in a day. Each writes one or two tickets. The low values multiplied give 1,000, the high ones 6,000.</p>
<p>And the best single guess is not 3,500 in the middle, but 2,449. When one multiplies, the middle has to be taken by multiplying too: the root of 1,000 times 6,000. 2,449 is 2.45 times as much as 1,000, and 6,000 is 2.45 times as much as 2,449. It is the same distance on both sides.</p>
<p>Then the peak. Half of the tickets in the three busiest hours: 1,225 in 10,800 seconds, so 0.11 per second. One every nine seconds.</p>
<h3>What you do with it</h3>
<p>Now comes the reason for doing all this. One ticket every nine seconds is something a single small computer does easily, even if you are off by a factor of ten. So you no longer need to talk about clusters, queues and scaling. In ten lines a two-hour meeting has become superfluous.</p>
<p>If 11,000 per second had come out, you would have had to talk about nothing else. You need the rough number to know which conversation you are in.</p>
{table(['Number to estimate', 'Break it into', 'Why it matters'], [
    ['Users', 'staff &times; share who do the task', 'Licences, training and support load'],
    ['Records', 'items a day &times; days kept', 'Storage and search size'],
    ['Peak requests a second', 'requests a day &times; share at peak &divide; seconds in the peak', 'Whether one server is enough'],
    ['Cost a month', 'tasks &times; cost per task', 'Fits the business case or not']])}
{note('Keep a low and a high value for each factor and say the range out loud. When factors multiply, the geometric mean, the square root of low &times; high, is a fair single guess. Write each factor as an assumption the customer can correct.', 'tip')}
''', kw=['Fermi estimation', 'order of magnitude', 'back of the envelope', 'sizing', 'peak load'])

K.lesson('ipo', 'Inputs, process, outputs and owners', f'''
<h3>The recipe card</h3>
<p>On a good recipe card there are four things. What you need, what you do, what comes out, and &ldquo;from Aunt Milena&rdquo; at the bottom, in case you have a question. If the first is missing, you are standing in front of the oven and have no eggs. If the last is missing, you do not know whom to call.</p>
<p>Give each leaf of your tree such a card.</p>
{table(['Leaf', 'Input', 'Process', 'Output', 'Owner'], [
    ['Read forms', 'Scanned PDF forms', 'Extract 14 fields with a model, check formats', 'Filled claim fields with confidence', 'Claims IT'],
    ['Route inbox', 'Shared inbox', 'Sort by type and urgency', 'A queue per handler', '<b>unknown</b>'],
    ['Policy lookup', 'Policy API', 'Fetch status by policy number', 'Active or lapsed', 'Platform team'],
    ['Review screen', 'Fields and policy status', 'Show, edit and approve', 'An approved claim', 'Claims team lead']])}
<h3>The gap in the table</h3>
<p>Look at the row &ldquo;Route inbox&rdquo;. Under owner it says &ldquo;unknown&rdquo;. It is one small word in a table with twenty fields, and it is the most important one of all. Because nobody owns the inbox, claims lie in it for three days. This was the reason for the whole project.</p>
<p>A gap in this table is never a flaw in your work. It is a discovery. Write &ldquo;unknown&rdquo; in it in large letters, and do not fill it with a guess so that it looks better.</p>
{run('leafcheck')}
<h3>The program reads the cards</h3>
<p>It goes through the four leaves and checks each one. An input? An owner? &ldquo;GAP: Route inbox has no owner.&rdquo; Then it puts them in order. The lookup of the policies and the reading of the forms need nothing else. Routing comes after that. The screen is last, since it needs the others.</p>
<p>With four leaves you see that yourself. With thirty you do not, and there it regularly turns out that A waits for B, B for C and C for A. A person overlooks such a circle. The program stops and says so.</p>
{ts('leaf_check.ts', LEAF_TS, {2: 'Each leaf records its input, its owner and the leaves it needs first.', 11: 'A missing input or owner is a gap to raise.', 17: 'Take every leaf whose needs are already built.', 18: 'Sort so the order is the same on every run.', 19: 'Nothing ready but leaves remain means a loop.'})}
{deep('Trade offs and failure modes per leaf', '<p>For each leaf, write one trade off and one failure mode. Read forms: a bigger model is more accurate but slower and dearer, and it fails on handwriting. Route inbox: rules are easy to explain but miss new claim types, and the inbox can flood after a storm. Policy lookup: a cache is fast but can be stale after renewals. Writing these down early turns surprises into tests and into the risk log of the scope.</p>')}
''', kw=['inputs process outputs', 'owner', 'data source', 'trade offs', 'failure modes'])

K.lesson('skeleton', 'Dependency order and the walking skeleton', f'''
<h3>The tent in the rain</h3>
<p>You reach the campsite, and it begins to rain. Nobody lays out all the pegs in a row now and straightens them. First the poles, then the cover over it, two pegs, everybody in. It is crooked. It is dry. Then you go out again and do it properly, corner by corner, and at any time you could go back in.</p>
<p>If you do it the other way round, first all pegs perfectly, then all the poles, you have beautiful pegs and are wet.</p>
{viz('fddecompskel')}
<h3>Four parts out of six</h3>
<p>In the animation six parts of the claims screen come in one after the other. Level 1 needs nothing: the access to the data. Level 2: reading forms and looking up policies. Level 3: the screen, the dashboard and the fraud score.</p>
<p>Then it goes backwards. Which parts does the screen really need? Access, reading, looking up. That is four with the screen itself. Dashboard and fraud score turn grey. They are good ideas, for later.</p>
<p>Take the pump app and look at which part drops out there. Then write a circle into the parts: make the first one need the last one. The animation notices it.</p>
{versus('Layer by layer or walking skeleton', ['', 'Layer by layer', 'Walking skeleton'], [
    ['First thing users see', 'After every layer is done', 'In the first weeks'],
    ['Integration problems found', 'At the end', 'At the start'],
    ['Risk if time runs out', 'Nothing works end to end', 'A thin version works'],
    ['Feedback', 'Late and expensive', 'Early and cheap']],
    'Build the thinnest path that works end to end, then grow it.')}
<h3>Why thin is allowed to be ugly</h3>
<p>The first version may only read a single kind of form. It may show the result in an unformatted list. For the other kinds it says: &ldquo;I can&rsquo;t do this one yet.&rdquo; But the way from the paper to the screen is complete, and a real handler can press a button on it.</p>
<p>On this day you learn things that no plan contains. That the server for scans only delivers at night. That the handlers have two monitors and need yours on the narrow one. That &ldquo;approved&rdquo; has to go to two places. If you learn this in week three, it is a note. In week ten it is a catastrophe.</p>
<p>And there is a second reason. If the money runs out in the middle, you have something that works, only small. With the other way of building you have a perfect database and nothing to show.</p>
{see('agents', 'ag-when', 'Workflow or agent: choosing the simplest design', 'The simplest design that works is usually the right walking skeleton.')}
''', kw=['dependency order', 'topological sort', 'walking skeleton', 'MVP', 'thin slice', 'iteration'])

K.lesson('prioritise', 'Which leaf first', f'''
<h3>What gets packed first</h3>
<p>The house is on fire, everybody is outside already, and you have one minute. Nobody takes the washing machine with them, though it was the most expensive. You take what is worth a lot, stands near the door and can be carried.</p>
<p>It rarely burns in projects. But there is always less time than leaves.</p>
{run('leafrank')}
<h3>How the points come about</h3>
<p>Impact from 1 to 5. Then effort and risk, and with these a small number is good. The program turns them round, so 6 minus the value, and multiplies: with routing the inbox it is 3 times 5 times 5, so 75. With reading the forms 5 times 3 times 4, so 60. With the fraud score 5 times 1 times 1, so 5.</p>
<p>The fraud score has the same impact as reading the forms. It is at the bottom because it is hard and risky, and because in the first version nothing depends on it.</p>
{table(['Leaf', 'Impact', 'Effort', 'Risk', 'Decision'], [
    ['Route inbox', '3', '1', '1', 'Do now, a quick win'],
    ['Read forms', '5', '3', '2', 'Core of the walking skeleton'],
    ['Policy lookup', '4', '2', '3', 'Needed by the review screen, start the access request now'],
    ['Fraud score', '5', '5', '5', 'Iteration 2, after the data is proven'],
    ['Admin dashboard', '1', '2', '1', 'Later, nice to have']])}
<h3>When you do not follow the list</h3>
<p>The policy lookup is in third place, and still you should do something for it today: submit the request for access. This takes ten minutes and then lies on somebody&rsquo;s desk for three weeks. Things that only have to be waited for are always started first, no matter how many points they have.</p>
{note('The score is a way to start the talk, not a formula to obey. A low score leaf that unblocks everything else, such as an access request, still goes first.', 'warn')}
<p>And say your choice in one sentence with &ldquo;because&rdquo;. &ldquo;First the inbox, because it is ready in three days and you will notice it on Monday. Next to it the forms, because that is where the hours are.&rdquo; Whoever hears this can disagree. Whoever is only shown a table can only nod.</p>
''', kw=['prioritisation', 'impact effort risk', 'sequencing', 'first leaf'])

K.lesson('bank', 'A practice bank of decomposition prompts', f'''
<h3>Piano and football</h3>
<p>Nobody learns to break down problems by reading about it, just as nobody learns to swim from a book. You need twenty of them, on paper, with a clock beside you.</p>
<p>Take one of the ten each day. 20 minutes. Cover up the columns on the right first. Say it back in your own words, write down three guesses, draw a tree with four branches, put a number on the size, choose the first leaf and say why.</p>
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
<h3>Comparing without marks</h3>
<p>If your tree looks different from the one in the table, this does not mean that it is wrong. Check it against four questions. Does a leaf appear twice? Is there somebody whom nobody thought about? Does the thin path end with a person who sees something? And could you say on Monday morning what you would begin with?</p>
<p>If you can answer all four, it is a good answer.</p>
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
<h3>Going through the hospital</h3>
<p>Look at how the estimate works in it. 600 beds, an average stay of 5 days. So each day one fifth of the beds becomes free, 120. And if the hospital is always about equally full, about 120 new people have to come in each day as well. From two numbers that everybody at the hospital knows by heart, a third follows that says how much there is to plan.</p>
<p>And look at the last line. A simple average is better at first than a complicated model, as long as there is only a month of data. It is a trade off, said out loud, with the point in time from which it no longer applies.</p>
{see('mlops', 'mlops-system-design', 'Designing an ML system end to end', 'When a leaf becomes a model, this chapter takes it from data to a deployed service.')}
<h3>What an hour of splitting costs and brings</h3>
<p>Suppose a team of four works for 10 weeks, at 400 euros per person and day. That is 80,000 euros. If two of them build the same reader without knowing it, for two weeks each, 4,000 of it is lost. If the most important access is asked for four weeks too late, the whole team waits, and that is 32,000.</p>
<p>An afternoon with everybody at a wall with sticky notes is four times half a day, so 800 euros. It only has to find one of the two.</p>
<h3>A second example: the lost suitcases of Mahé</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the airport on Mahé, the largest island of the Seychelles, too many suitcases went missing. Not many are lost for good, but 1,900 a year arrived a day or more after their owners. For holidaymakers who go on by boat this is unpleasant: the suitcase then follows them from island to island. The airport hired a small company, and Shanelle Hoareau was given the job. In the letter it said: &ldquo;Introduce artificial intelligence for baggage.&rdquo;</p>
<p>At the first meeting she asked if she could say it in her own words. &ldquo;People should have their suitcase on the first evening.&rdquo; The head of ground services said that this was what he had meant. She asked what could be changed and what could not. The conveyor belts could not, there was no money for that. She wrote down three guesses. A1: each suitcase is scanned at arrival. A2: most of the late ones never got onto the plane. A3: the boats are the airport&rsquo;s business only as far as the pier.</p>
<p>Then she drew a tree along the path. Before the flight, in the plane, at the airport, onward to the hotel. Under each branch three or four leaves. Somebody from the harbour office who was only there by chance looked at it and said: &ldquo;And who tells the guest?&rdquo; It was the fifth branch. Nobody had it.</p>
<p>They estimated. 1,900 a year are about five a day. In the season perhaps twelve. &ldquo;For twelve suitcases&rdquo;, said Shanelle, &ldquo;we don&rsquo;t need artificial intelligence. We need to know which twelve.&rdquo;</p>
<p>She made a card for each leaf. With &ldquo;Compare the list of the plane with the scans&rdquo; there was an owner, an input, everything. With &ldquo;Decide on which boat a late suitcase goes&rdquo; there was nothing under owner. She asked around for three days. It turned out that this was decided by whoever happened to be at the counter, with the help of a timetable from the year before last.</p>
<p>The first version was thin. Every day after landing a program compared two lists and wrote down which suitcases were missing. Someone copied the names into a message by hand: &ldquo;Your suitcase is still in Doha. It will arrive tomorrow at 14:10. In which hotel are you?&rdquo; It took nine working days until that worked.</p>
<p>It was not a single suitcase faster. But the complaints fell from 160 a month to 45, as the guests knew what was happening. And from the answers they now had for the first time a list of which suitcase has to go to which island.</p>
<p>In the second round came the boats. Whoever answered got their suitcase on the first possible boat, and not on the one that somebody thought of. Out of 2.6 days on average it became 1.3.</p>
<p>A3 had been wrong. The boats were the airport&rsquo;s business, even beyond the pier. She had crossed it out in week four, and since it had a number, everybody knew which two leaves had to be looked at again.</p>
<h3>A wrong belief: clever people see the solution straight away</h3>
<p>There are people who hear a problem and have an answer after ten seconds. It looks impressive. In interviews and at customers many believe that this is what is expected of them.</p>
<p>What they have after ten seconds is the answer to the first thing that occurred to them. Sometimes it is right. If it is wrong, they notice late, because now they are defending it.</p>
<p>Listen to experienced people at work. They ask surprisingly simple things. Who is it for? How many are there? What happens before that? What if it does not come? It does not sound clever, and after a quarter of an hour the difficult problem is lying on the table in twelve pieces, each of which somebody could begin with. This is the skill.</p>
''', kw=['decomposition practice', 'interview prompts', 'case interview', 'answer outline', 'NYC traffic'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>First say it back and write down your guesses with a number. Cut along a path or a sum, so that nothing hangs twice and nothing is missing. Estimate how large it is, since the size decides what you have to talk about. For each leaf write down what goes in, what comes out and who owns it. Build the thinnest path that goes all the way through. Start with whatever only has to be waited for.</p>
<p>Something for today: take a large vague wish from your own life, &ldquo;getting fitter&rdquo; or &ldquo;tidying up the cellar&rdquo;. Draw a tree with four branches and find the leaf you could begin with tomorrow at eight. Then ask somebody what is missing.</p>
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
