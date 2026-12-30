# Agent design 2.1: workflow patterns. Checked against Anthropic's "Building effective agents" (19 December 2024):
# workflows (predefined code paths) against agents (the model directs its own process), the augmented LLM building
# block, and the five patterns prompt chaining (with programmatic gates), routing, parallelisation (sectioning and
# voting), orchestrator-workers and evaluator-optimiser, plus the advice to start with the simplest solution, add
# complexity only when it clearly improves results, and be careful with frameworks that hide prompts.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-patterns')
K = Kit()

K.code('chain', r'''
# Prompt chaining with a gate: step 1 makes an outline, plain code checks it, step 2 writes from it.
def llm_outline(topic):                    # stand in for a model call
    return ["Why water matters", "Where homes waste water", "Five easy savings", "Teach your family"]

def gate(outline):                         # plain code, not a model
    problems = []
    if not 3 <= len(outline) <= 5:
        problems.append("need 3 to 5 headings")
    if len(set(outline)) != len(outline):
        problems.append("duplicate headings")
    return problems

def llm_write(outline):                    # stand in for a second model call
    return " ".join("[" + h + "]" for h in outline)

outline = llm_outline("saving water at home")
issues = gate(outline)
print("outline:", outline)
print("gate:", "pass" if not issues else issues)
if not issues:
    print("post:", llm_write(outline))
''')

K.code('route', r'''
# Routing: a cheap classifier picks a category, each category has its own prompt and model.
ROUTES = {
    "refund": {"model": "large", "prompt": "Follow refunds.md. Ask before refunds over 2,000 rupees."},
    "tech": {"model": "large", "prompt": "Ask for the app version and steps to reproduce."},
    "general": {"model": "small", "prompt": "Answer briefly and kindly."},
}

def classify(text):                        # in real life: a small, fast model with a few examples
    t = text.lower()
    if any(w in t for w in ["refund", "money back", "broken", "return"]):
        return "refund"
    if any(w in t for w in ["crash", "error", "login", "upload"]):
        return "tech"
    return "general"

for msg in ["My order arrived broken, I want my money back", "The app crashes on upload", "What are your opening hours?"]:
    r = classify(msg)
    print(r.ljust(8), ROUTES[r]["model"].ljust(6), "|", ROUTES[r]["prompt"])
''')

ROUTER = '''import anthropic

client = anthropic.Anthropic()
CATEGORIES = ["refund", "tech", "general"]

def classify(text: str) -> str:
    reply = client.messages.create(
        model="claude-haiku-5-5",                    # small, fast model for routing
        max_tokens=5,
        system="Classify the customer message as exactly one word: refund, tech or general.",
        messages=[{"role": "user", "content": text}],
    )
    label = reply.content[0].text.strip().lower()
    return label if label in CATEGORIES else "general"      # never trust the label blindly

print(classify("My order arrived broken, I want my money back"))'''

TS_EVAL = r'''
// Evaluator and optimiser: a generator drafts, an evaluator checks clear criteria, repeat until it passes.
type Verdict = { pass: boolean; feedback: string[] };

function generate(round: number, feedback: string[]): string {
  const base = "Save water: turn off the tap while brushing";
  const extra = feedback.includes("add a number") ? " and save up to 6 litres a minute" : "";
  const end = feedback.includes("end with an action") ? ". Try it tonight!" : ".";
  return round === 1 ? base + "." : base + extra + end;
}

function evaluate(text: string): Verdict {
  const feedback: string[] = [];
  if (!/\d/.test(text)) feedback.push("add a number");
  if (!text.endsWith("!")) feedback.push("end with an action");
  if (text.length > 90) feedback.push("make it shorter");
  return { pass: feedback.length === 0, feedback };
}

let draft = "", verdict: Verdict = { pass: false, feedback: [] };
for (let round = 1; round <= 3 && !verdict.pass; round++) {
  draft = generate(round, verdict.feedback);
  verdict = evaluate(draft);
  console.log(`round ${round}: ${verdict.pass ? "PASS" : "fix: " + verdict.feedback.join(", ")} | ${draft}`);
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Workflows before agents', f'''
<h3>A kitchen in the evening</h3>
<p>It is half past seven, the restaurant is full. If you stand in the kitchen for a moment and watch, you see five ways of working together.</p>
<p>At the front something goes along in a row. One person washes and cuts, the next one fries, the third puts it on the plate. Each does one thing, and passes it on.</p>
<p>At the hatch stands somebody with the slips of paper. &ldquo;Dessert, to Yuki. Curry, to the hot stove. Salad, to the cold station.&rdquo; This person does not cook at all. They only decide on where something goes.</p>
<p>At the starters three people are working side by side, each on one part. When all are finished, it goes out together.</p>
<p>At the back a large order has come in, a wedding with special wishes. The chef looks at it, thinks and divides it up: &ldquo;You do the fish, you do the sauce, and we need somebody for the cake.&rdquo; Tomorrow it would be a different division.</p>
<p>And at the pass stands the chef&rsquo;s deputy with a spoon. She tastes. &ldquo;More acid.&rdquo; Back. Tastes again. &ldquo;Good.&rdquo;</p>
<p>Nobody in this kitchen has read a book about workflow patterns. But it is exactly these five that were described by Anthropic in the guide &ldquo;Building effective agents&rdquo; in December 2024.</p>
<h3>Workflow and agent, once more</h3>
<p>The guide makes a distinction that is worth remembering. In a workflow your program decides on the way, and the model helps at certain places. In an agent the model decides on the way. All five patterns of this chapter are workflows, or nearly. And the advice of the guide was: begin with these. The teams with the best results had not used complicated frameworks, but simple patterns, cleverly put together.</p>
{wwh('Five reusable shapes for systems built from model calls: chaining, routing, parallelisation, orchestrator and workers, evaluator and optimiser.',
     'Most tasks do not need a free roaming agent. A known shape is easier to test, cheaper and safer.',
     'Pick the simplest pattern that fits, combine patterns when needed, and move to an agent only when the steps cannot be known in advance.')}
{scene('a restaurant kitchen', '<p>A restaurant kitchen uses all five patterns. Orders go in sequence from chopping to cooking to plating (chaining). The head waiter sends desserts to the pastry chef and curries to the main kitchen (routing). Three cooks prepare starters at once (parallelisation). The head chef splits a big banquet order among cooks (orchestrator and workers). And the head chef tastes each dish and sends it back until it is right (evaluator and optimiser).</p>')}
{viz('agpatterns')}
<h3>Send your own request through</h3>
<p>At the start &ldquo;routing&rdquo; is selected, with a customer who wants their money back. You see how a small model chooses a category, and how the request then goes to a prompt that is only good at refunds. Now take the second suggestion, the app that crashes. The same kitchen, a different station.</p>
<p>Then go through the others one after another. With the chain pay attention to the check between the steps. With the evaluator set the number of rounds to 1 and then to 4, and think about what each further round costs. With the orchestrator pay attention to the moment at which the subtasks come into being. Nobody had written them down beforehand.</p>
<p>Finally type in a request from your own work, and send it through all five. With two of them it will feel silly. These are the ones that you do not need.</p>
''', kw=['workflow patterns', 'Building effective agents', 'workflow vs agent', 'composable'])

K.lesson('chain', 'Prompt chaining and routing', f'''
<h3>A relay race with a judge</h3>
<p>Writing a good article in one go is difficult, even for people. Most of them make an outline first, look at it, and only then write. This is what a chain does. The first call makes the outline. The second writes the text from it. Perhaps a third shortens it.</p>
<p>Between the runners stands a judge. In the jargon this is called a gate. The judge is not a model, but quite ordinary code. &ldquo;Does the outline have between three and six points? If not, back.&rdquo;</p>
{run('chain')}
<h3>Why the gate stands exactly there</h3>
<p>In the output there are four headings, then &ldquo;gate: pass&rdquo;, and then the text with four sections. The check took a millionth of a second and cost nothing. If the outline had consisted of one single point, then the most expensive step, the writing, would not have been started at all.</p>
<p>Remember this for your own chains. Put the check in front of the expensive step and not behind it. In a factory nobody paints a car first and then looks at whether it has four doors.</p>
<p>A second advantage of chains is less visible. If the result is bad, you can look at each link. Was the outline already wrong? Or was it good and the text is bad? With one large call you only see that it did not work.</p>
<h3>The person with the slips of paper</h3>
{run('route')}
<p>The second program sorts. &ldquo;refund&rdquo; goes to the large model with the rule to ask above 2,000 rupees. &ldquo;tech&rdquo; as well, with the instruction to ask for the version of the app. &ldquo;general&rdquo; goes to the small model with &ldquo;Answer briefly and kindly&rdquo;.</p>
<p>There are two gains here. Each instruction can be short, since it only has to fit one kind of request. And the easy questions, usually most of them, go to a model that costs a fraction.</p>
<p>Work it out: 1,000 requests, 700 of them simple. Suppose that the large model costs 2 cents per request, the small one 0.2. All to the large one: 20 dollars. Sorted: 300 × 2 + 700 × 0.2 = 600 + 140 = 740 cents, so 7.40 dollars. The sorting itself costs a little on top, with a small model perhaps 50 cents in total.</p>
{sdk('router.py', ROUTER, {8: 'A small, fast model is enough for picking a category.', 9: 'Only a word is needed, so max_tokens is tiny.', 14: 'Check the label against the list. Fall back safely if it is odd.'})}
<h3>What the sorter does when it is unsure</h3>
<p>In the listing look at the last lines. The model is supposed to answer with one word from a list. It nearly always does. Once in a thousand times it says, &ldquo;This is probably a refund.&rdquo; Then the word is not on the list, and the program takes the general category as a safe way out. If this line is missing, the program crashes with the thousandth customer, or, worse, the request disappears without anybody noticing.</p>
<p>Think about which mistake is the worse one. If a simple question goes to the large model, it costs one cent. If a difficult one goes to the small model, you get a bad answer. So tell your sorter, &ldquo;If in doubt, take the large one.&rdquo;</p>
''', kw=['prompt chaining', 'gate', 'routing', 'classifier', 'small model'])

K.lesson('para', 'Parallelisation and orchestrator workers', f'''
<h3>Three examiners or one</h3>
<p>A large school has 300 examination papers that have to be marked. There are two ways of using several people.</p>
<p>First: each of them takes a different exercise. Mrs Lind marks exercise 1 in all the papers, Mr Sato exercise 2. Each looks at only one thing and is good at it. In the end the points are added up. This is called sectioning.</p>
<p>Second: with a really important paper three people mark the same thing without talking to one another. If two say &ldquo;passed&rdquo; and one says &ldquo;failed&rdquo;, it is passed. Or, stricter, if one single person has doubts, somebody looks at it again. This is called voting.</p>
<p>Both can be done with model calls, and since they run at the same time, it does not take any longer than a single one.</p>
<h3>Why several small eyes see more than one large one</h3>
<p>You could write into one single prompt, &ldquo;Check whether the facts are right, whether the tone is friendly, and whether there is anything in it that we are not allowed to say.&rdquo; It will work somewhat. With three separate calls, each with one single question, it works better. You know this from proofreading. If you look for typing errors and for content at the same time, you miss both.</p>
<p>This is particularly useful for a guard. One call answers the customer. At the same time a second one only asks, &ldquo;Is this request all right?&rdquo; The guard does not have to be able to answer, and the one that answers does not have to be suspicious.</p>
{versus('Parallel or orchestrated', ['', 'Parallelisation', 'Orchestrator and workers'], [
    ['Subtasks decided', 'In advance, by your code', 'At run time, by a model'],
    ['Good for', 'Guardrails, several checks, voting', 'Coding across files, research with many sources'],
    ['Combining results', 'Plain code (any, all, majority)', 'A model synthesises them'],
    ['Predictability', 'High', 'Medium']],
    'If you can list the subtasks today, use parallelisation. If only the model can, use an orchestrator.')}
<h3>The difference that is easy to overlook</h3>
<p>From the outside parallelisation and orchestrator look the same: one box, several boxes next to each other, one box. The difference is in who invented the middle boxes.</p>
<p>With parallelisation you did, last week. There are always three checks, and they are always the same.</p>
<p>With the orchestrator it is the model, at this moment, for this task. &ldquo;Rename the field user_id everywhere.&rdquo; In how many files does it appear? You do not know. The lead model looks, finds seven, and creates seven orders. Tomorrow it is two.</p>
<p>The rule at the bottom of the table is so useful that you should write it down. If you can list the subtasks today, take parallelisation. If only the model can do it, take an orchestrator. And if you can list them but do not feel like it, sit down for ten minutes and list them.</p>
{see('agents', 'ag-orch', 'Orchestrators in depth', 'The Multi agent section builds a full orchestrator.')}
<h3>Why three votes help, and when they do not</h3>
<p>You can work out what voting achieves. Suppose that one examiner overlooks an error in 20 of 100 cases. That is 0.2. Now three look at it independently, and it is enough if one of them raises their hand. The error only gets through if all three miss it:</p>
<p>0.2 × 0.2 × 0.2 = 0.008</p>
<p>From 20 in 100 to less than 1 in 100. For something that costs three small calls this is a lot.</p>
<p>But the sum has a condition that is easily overlooked, and it is in the word &ldquo;independently&rdquo;. If the three examiners learned from the same book and the book is wrong, then all three overlook the same error. Then it is not 0.008 but still 0.2, and it looks much more convincing, since three have signed.</p>
<p>With models this is a real danger. Three calls to the same model with the same question are like three copies of the same person. So give them different eyes. One is asked, &ldquo;Are all the numbers right?&rdquo; The second, &ldquo;What would an angry customer criticise about this?&rdquo; And the third gets a different model. Then the errors no longer fall on the same places.</p>
<p>And the other side: with three watching, there are more false alarms. If each of them is worried without a reason in 5 of 100 cases, then with three it is about 14 of 100. Somebody has to look at these. So decide on how many hands are needed according to what is worse, an error that gets through or an alarm for nothing.</p>
''', kw=['parallelisation', 'sectioning', 'voting', 'orchestrator', 'workers'])

K.lesson('eval', 'Evaluator and optimiser', f'''
<h3>The writer and her editor</h3>
<p>A writer sends in a chapter. The editor writes next to it, &ldquo;The beginning is too long. We only learn on page 4 that he is a doctor. Good dialogue.&rdquo; She rewrites it. He reads again. After the third time it is good, and both know it.</p>
<p>Why does this work? The editor could possibly not have written the book himself. But he can say what is not right. Judging is easier than doing it, and saying precisely what is wrong is the most valuable part of all.</p>
<p>With models one can do the same with two roles. One writes, one checks and gives feedback, the first improves it.</p>
{tsrun('evaluator_optimiser', TS_EVAL, {2: 'The evaluator returns pass or fail with specific feedback.', 6: 'The generator uses the feedback in later rounds.', 13: 'Clear, checkable criteria. Vague criteria make a vague loop.', 20: 'Cap the rounds. Three is plenty for most tasks.'})}
<h3>Three things that have to be right</h3>
<p>In the program there are clear criteria that can be checked. In the first round something is missing, the feedback says what, in the second or third it is in order. And there is an upper limit for the rounds.</p>
<p>First: the criteria have to be clear. &ldquo;Is it good?&rdquo; is not a criterion. &ldquo;Does it contain a price, a date and a telephone number, and is it shorter than 100 words?&rdquo; is. If you yourself cannot say what good means, two models cannot find out either. They will send each other compliments, or go round in circles.</p>
<p>Second: the feedback has to be able to help. If the writer lacks a fact, she can rewrite the sentence ten times.</p>
<p>Third: there has to be an end. A very strict examiner always finds something. After three rounds the improvement is usually small, and after five it sometimes gets worse again.</p>
<h3>Who should be the judge</h3>
<p>If the same model checks its own text, it is often too kind, like a pupil who marks his own work. It helps to give the examiner a fresh start, without the history of how the text came about, and only with the criteria and the text. And wherever a check with ordinary code is possible, take this. A word count is never in a generous mood.</p>
<h3>Three rounds in full</h3>
<p>Let us look over the shoulders of the two. The task is a short message to a customer whose delivery is late. The criteria: the reason, a new date, what the customer can do, at most 60 words, no blame.</p>
<p>First version: &ldquo;Dear customer, unfortunately there have been delays due to unforeseen circumstances. We ask for your patience and understanding.&rdquo;</p>
<p>The editor: &ldquo;Reason missing, &rsquo;unforeseen circumstances&rsquo; is not one. Date missing. Nothing on what the customer can do. Length fine.&rdquo;</p>
<p>Second version: &ldquo;Your sofa is delayed because the supplier delivered the wrong fabric. It will arrive on 14 January. If this is too late, you can cancel free of charge, by replying to this message.&rdquo;</p>
<p>The editor: &ldquo;Reason, date and choice are there. 33 words. But &rsquo;the supplier delivered the wrong fabric&rsquo; puts the blame on somebody else. Suggestion: &rsquo;because the fabric was not right and we are having it made again&rsquo;.&rdquo;</p>
<p>Third version, with this change. All five points are fulfilled. Finished.</p>
<p>Look at what made the second round possible. The editor did not write, &ldquo;Make it more personal.&rdquo; He named what was missing. And look at where the date came from. The first version did not have it, and the writer could not invent it. She had to look it up. So the one who writes needs access to the facts as well, otherwise the second round only becomes more beautiful and not better.</p>
''', kw=['evaluator', 'optimiser', 'generator', 'feedback loop', 'criteria'])

K.lesson('when', 'Choosing, and when to use an agent', f'''
<h3>The staircase</h3>
<p>You remember the birthday cake: first the bakery, then the packet, then the confectioner. Here is the same staircase once more, with all the steps in between.</p>
{table(['If the task...', 'Try'], [
    ['Is one clear step', 'A single model call'],
    ['Has fixed steps you can write down', 'Prompt chaining with gates'],
    ['Has distinct kinds of input', 'Routing'],
    ['Needs several independent checks or views', 'Parallelisation'],
    ['Splits into parts only known at run time', 'Orchestrator and workers'],
    ['Has clear quality criteria and benefits from revision', 'Evaluator and optimiser'],
    ['Is open ended with unknown steps and checkable results', 'An agent']])}
<h3>Going up it with one task</h3>
<p>A company wants to answer reviews on the internet. Let us see how far they have to climb.</p>
<p>First step: one call. &ldquo;Here is a review, write a friendly answer.&rdquo; They try it with 30 reviews. 22 are good. With eight there is something wrong: with bad reviews the answer sounds too cheerful.</p>
<p>Second: routing. A small call determines whether it is praise, a complaint or an insult. Each has an instruction of its own. Now 27 of 30.</p>
<p>The other three have a different problem. There are promises in them that nobody can keep: &ldquo;We will refund you the full amount!&rdquo; They add a parallel guard which only asks, &ldquo;Is anything promised here?&rdquo; 30 of 30.</p>
<p>There they stop. Nobody needed an orchestrator, nobody an agent. The whole thing consists of three calls and 60 lines of code. If somebody had said in the first meeting, &ldquo;We are building an agent for reviews,&rdquo; they would still be building.</p>
<p>Notice how they went about it. They did not look for a pattern. They had 30 real examples, saw what was wrong, and added exactly what was needed to deal with it.</p>
{see('agents', 'ag-when', 'Workflow or agent?', 'The decision walk from the Foundations section.')}
<h3>About frameworks</h3>
<p>In the guide there is a cautious sentence on frameworks. They help you to start quickly. But they often add layers behind which you no longer see what is really being sent to the model. And when something goes wrong, this is the only thing that you want to know. If you use one, find out as the very first thing how you can have the finished prompt displayed. If you cannot find out within half an hour, take a different one.</p>
''', kw=['choosing a pattern', 'simplest solution', 'frameworks', 'when to use agents'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Chaining, routing, parallelisation, orchestrator and workers, evaluator and optimiser.</p>',
    '<p>Builds chains with code gates and routers with safe fallbacks.</p>',
    '<p>Combines patterns, measures them against a baseline, keeps prompts visible.</p>',
    '<p>Picks the right shape fast, knows the failure modes, avoids needless agents.</p>')}
{grow('Name the patterns.', 'Build two.', 'Choose and measure.')}
<h3>A second example: a publishing house for school books</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A small publisher brings out exercise books for children. The editor, Mrs Novák, would like to have help. She describes what happens to a book, and while she is telling it the five patterns turn up one after another, without her knowing their names.</p>
<p>&ldquo;First somebody writes a list of topics. I look at it. If fractions are missing, it goes back straight away. I would never let somebody write 80 pages and only then notice that fractions are missing.&rdquo; This is a chain with a gate.</p>
<p>&ldquo;Then the exercises are divided up. Arithmetic goes to Pavel, texts go to Jana. Pavel cannot write texts. I once let him.&rdquo; This is routing.</p>
<p>&ldquo;When the pages are finished, three people look at them at the same time. One does the sums again. One looks at whether an eight-year-old understands the words. And one only looks at the pictures. You will not believe what we once printed.&rdquo; Parallelisation by sections.</p>
<p>&ldquo;With the difficult ones, the competition problems, we have two people do them independently of each other. If they get different answers, then the problem is badly worded.&rdquo; Voting.</p>
<p>&ldquo;Sometimes a school comes and wants a book of its own, for deaf children, or bilingual. Then there is no plan. I sit down, think about what is needed, and call the people.&rdquo; Orchestrator.</p>
<p>&ldquo;And with the introduction Jana and I play table tennis. She writes, I scribble all over it, she writes. After three times we stop. After that we only swap the commas around.&rdquo; Evaluator, with an upper limit.</p>
<p>Then she is asked where she would begin. She does not think for long. &ldquo;With the sums. It is the dullest, and mistakes in it are the most embarrassing.&rdquo; It turns out that no model at all is needed for this. A program works out the exercises again. It takes an afternoon to write and finds four mistakes in the book that has just been printed.</p>
<p>Next comes the check for difficult words. This one is a single call per page. After that they stop for the time being and see how it goes.</p>
<p>This is the point of the whole chapter. Mrs Novák&rsquo;s work contains all five patterns. This does not mean that all five should be built. Somebody who knows the patterns sees where they could go. Somebody who is good at it chooses one.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The patterns are levels, and at the top is the agent.&rdquo; They are tools in a box. Nobody asks whether a pair of pliers is more advanced than a screwdriver. A company in which 90 per cent of the requests run through a simple sorter with three good prompts is not behind the times. It has understood its work.</p>
{lab('Redesign a messy prompt', 'Take one long prompt you use, such as “read this report, find problems, write a summary and an email”. Split it into a chain of three calls with one code gate. Write down which pattern each part is, and what the gate checks. Run both versions on three examples and compare.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>For one day watch a place at which several people work together: a kitchen, a building site, an office, your family before a journey. Look for all five patterns, and write down one concrete scene for each. One of them you will probably not find. Think about whether it is missing there, or whether it is not needed.</p>
<p>Then take a task of your own and climb the staircase. Begin with one single call and ten real examples. Go up one step only when you can say which example makes it necessary.</p>
{recap([
    '<b>Workflows</b>: your code decides the path. <b>Agents</b>: the model decides. Prefer workflows when steps are known.',
    '<b>Chaining</b> with code gates. <b>Routing</b> to specialised prompts or models.',
    '<b>Parallelisation</b>: sectioning or voting, combined by code.',
    '<b>Orchestrator and workers</b>: subtasks decided at run time. <b>Evaluator and optimiser</b>: draft, judge, revise, with a round cap.',
    '<b>Start simple</b>: add complexity only when it clearly helps. Know what frameworks hide.'],
    'Agent design 2.2: humans in the loop.')}
{files('Two tasks: a gate check, and majority voting.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In a workflow, who decides the path?', ['The model', 'Your code', 'The user only', 'Nobody'], 1, 'Predefined.', 'Agents let the model decide.')
K.quiz('e', 'A gate in prompt chaining is', ['A model', 'Plain code that checks a step’s output', 'A firewall', 'A password'], 1, 'Check.', 'Catches mistakes early.')
K.quiz('e', 'Sending easy questions to a small model and hard ones to a big model is', ['Voting', 'Routing', 'Chaining', 'Caching'], 1, 'Classify first.', 'Saves money.')
K.quiz('e', 'Running three checks at the same time is', ['Parallelisation', 'Routing', 'Reflexion', 'Compaction'], 0, 'At once.', 'Sectioning or voting.')
K.quiz('m', 'Orchestrator and workers differs from parallelisation because', ['It is slower', 'Subtasks are decided at run time by a model', 'It uses no model', 'It is the same'], 1, 'Run time.', 'Only the model knows the parts.')
K.quiz('m', 'Evaluator and optimiser works best when', ['Criteria are vague', 'Good criteria exist and feedback improves results', 'There is no time', 'Only one try is allowed'], 1, 'Clear criteria.', 'Like an editor.')
K.quiz('m', 'Why cap evaluator rounds?', ['To save disk', 'So a picky evaluator cannot loop forever', 'It is required', 'For style'], 1, 'Cost and time.', 'Three is often plenty.')
K.quiz('m', 'A router returns an odd label like “banana”. The code should', ['Crash', 'Fall back to a safe default route', 'Return banana', 'Retry forever'], 1, 'Fallback.', 'Never trust labels blindly.')
K.quiz('h', 'What did Building effective agents say about frameworks?', ['Always use one', 'They help start but can hide prompts, so understand what they do', 'Never code', 'They are illegal'], 1, 'Visibility.', 'Debugging needs the real prompts.')
K.quiz('h', 'A content filter flags a post if any of 3 reviewers flags it. This is', ['Sectioning', 'Voting with an any rule', 'Routing', 'Chaining'], 1, 'Same task, many runs.', 'Combine with any, all or majority.')
K.quiz('x', 'Interview: support tickets are refunds, tech issues or general. Refunds over 2,000 need approval. Design it.', ['One giant autonomous agent', 'A router with a small model, a specialised prompt and tools per route, a code gate for refund amounts with human approval, and evaluation per route', 'Answer everything with one prompt', 'Only humans'], 1, 'Patterns plus gates.', 'Simple, testable, safe.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A chain has 3 model calls of 2 seconds each. Total time in seconds?', '6', 'Add.', ['One after another.', '3 &times; 2.', eq('6 s')], check=6)
K.calc('e', 'Three parallel checks of 2 seconds each run at once. Total time?', '2', 'The slowest one.', ['All at the same time.', 'Max of 2, 2, 2.', eq('2 s')], check=2)
K.calc('m', '70% of 1,000 tickets go to a small model at 0.2 rupees, 30% to a large one at 1.5 rupees. Total rupees?', '590', 'Weighted sum.', ['700 &times; 0.2 = 140.', '300 &times; 1.5 = 450.', eq('590 rupees')], check=590)
K.calc('m', 'Sending all 1,000 to the large model would cost how many rupees more than routing?', '910', 'Subtract.', ['1,000 &times; 1.5 = 1,500.', '1,500 &minus; 590.', eq('910')], check=910)
K.calc('h', 'Three independent reviewers each miss a bad post 20% of the time. With the any rule, chance all three miss it? 3 decimals.', '0.008', 'Multiply.', ['0.2<sup>3</sup>.', '= 0.008.', eq('0.008')], check=0.008, tol=0.0005)
K.calc('h', 'An evaluator loop passes in round 1 with chance 0.5, otherwise round 2 with 0.8 of the rest. Chance it passes within 2 rounds? 2 decimals.', '0.90', 'Add.', ['0.5 + 0.5 &times; 0.8.', '= 0.5 + 0.4.', eq('0.90')], check=0.9, tol=0.005)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('gate', 'e', 'Write a gate',
         '<p>Write <code>gate(outline)</code>. outline is a list of headings. Return a list of problems: "too few" if under 3 headings, "too many" if over 5, "duplicate" if any heading repeats (ignoring case), and "too long" if any heading is over 40 characters. Check in that order. Return an empty list if it passes.</p>',
         '''
def gate(outline):
    # your code here
    pass
''', [('gate(["A", "B", "C"])', []), ('gate(["A", "a"])', ['too few', 'duplicate']),
      ('gate(["A", "B", "C", "D", "E", "F"])', ['too many']), ('gate(["x" * 41, "B", "C"])', ['too long'])],
         '''
def gate(outline):
    problems = []
    if len(outline) < 3:
        problems.append("too few")
    if len(outline) > 5:
        problems.append("too many")
    if len({h.lower() for h in outline}) != len(outline):
        problems.append("duplicate")
    if any(len(h) > 40 for h in outline):
        problems.append("too long")
    return problems
''', 'A set of lower case headings shows duplicates.', '<p>Cheap code checks between model calls catch many errors early.</p>')
K.assign('vote', 'm', 'Combine votes',
         '<p>Write <code>combine(votes, rule)</code>. votes is a list of True (flag) and False. rule is "any", "all" or "majority" (more than half). Return True or False.</p>',
         '''
def combine(votes, rule):
    # your code here
    pass
''', [('combine([False, True, False], "any")', True), ('combine([False, True, False], "majority")', False),
      ('combine([True, True, False], "majority")', True), ('combine([True, True], "all")', True), ('combine([], "any")', False)],
         '''
def combine(votes, rule):
    if rule == "any":
        return any(votes)
    if rule == "all":
        return len(votes) > 0 and all(votes)
    return sum(votes) * 2 > len(votes)
''', 'any() and all() do most of the work. Count True values for the majority.', '<p>Choose the rule by the cost of a miss: any for safety, majority for balance.</p>')

K.must('Workflows vs agents', 'Workflow: code decides the path. Agent: the model decides. Building effective agents (Dec 2024): start simple, prefer workflows when steps are known.')
K.must('Chaining and routing', 'Chain fixed steps with code gates between. Route by category to specialised prompts, tools or models (small for easy, large for hard).')
K.must('Parallelisation', 'Sectioning (different parts at once) or voting (same task several times), combined by code: any, all, majority.')
K.must('Orchestrator and evaluator', 'Orchestrator splits work at run time for workers. Evaluator and optimiser: draft, judge with clear criteria, revise, cap rounds.')
K.must('Frameworks', 'Useful to start, but understand the prompts and calls they hide. Add complexity only when it measurably helps.')

T = K.topic(
    slug='ag-patterns', topic='ag-patterns', step=(2, 'Patterns, people and reliability', 'ag-d2', 'Proven workflow shapes, people in the loop, and agents that survive crashes.', 'Agent design'),
    title='Workflow patterns', short='Workflow patterns', badge='2.1', minutes=45,
    lead='The five patterns from Building effective agents: prompt chaining with gates, routing, parallelisation by sectioning and voting, orchestrator and workers, and evaluator and optimiser, plus how to choose between them and when to build a real agent.',
    desc='workflow patterns, Building effective agents, workflow vs agent, prompt chaining, gate, routing, classifier, parallelisation, sectioning, voting, orchestrator workers, evaluator optimiser, frameworks, simplest solution, TypeScript',
    summary='Five proven workflow shapes and how to pick the simplest one that works.',
    keywords=['workflow patterns', 'routing', 'orchestrator', 'evaluator optimiser'],
    recap='<p>Prefer workflows when the steps are known. Chain with gates, route by category, run checks in parallel, orchestrate when parts appear at run time, and revise with an evaluator when criteria are clear.</p>',
    added='2026-12-08')
