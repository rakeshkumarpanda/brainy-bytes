# Multi agent 1.2: orchestrators and workers. Checked against Anthropic's "How we built our multi-agent research
# system" (13 June 2025): the lead plans and saves its plan to memory, briefs need an objective, output format, tool
# and source guidance and clear boundaries, effort scales with complexity (1 agent with 3 to 10 tool calls for a
# simple fact, 2 to 4 subagents with 10 to 15 calls each for comparisons, more than 10 for complex research), the lead
# starts 3 to 5 subagents in parallel and parallel tool calls cut research time by up to 90 percent, a citation
# agent attributes claims, and rainbow deployments shift traffic between versions. Topologies follow the LangGraph
# multi agent docs (supervisor, hierarchical, network) and Anthropic's "Building effective agents" (December 2024).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-orch')
K = Kit()

K.code('orchestrate', r'''
# An orchestrator in miniature: plan, brief each worker, run them, combine short reports with sources.
def plan(question):
    return ["on road prices", "safety record", "service centres"]

def brief(part):
    return {"goal": f"Find {part} for the top 3 scooters in Pune",
            "format": "3 bullet points, each with a source link",
            "tools": ["web_search"], "stop": f"Only {part}. Other workers cover the rest."}

def worker(b):                        # a stand in for a real agent loop with web search
    facts = {"on road prices": "Scooter A costs the most (made up data)", "safety record": "Scooter B has the best crash test (made up data)",
             "service centres": "Scooter C has the most centres (made up data)"}
    part = b["goal"].split("Find ")[1].split(" for")[0]
    return {"part": part, "summary": facts[part], "source": f"https://example.org/{part.replace(' ', '-')}"}

question = "Which electric scooter should a student in Pune buy?"
reports = [worker(brief(p)) for p in plan(question)]
for r in reports:
    print(f"- {r['summary']} [{r['source']}]")
print("answer built from", len(reports), "reports, every claim has a source")
''')

K.code('effort', r'''
# Scale the effort to the question. These bands come from Anthropic's research system prompts.
def effort(kind):
    if kind == "fact":
        return {"helpers": 0, "tool_calls": "3 to 10", "why": "one agent is enough"}
    if kind == "compare":
        return {"helpers": "2 to 4", "tool_calls": "10 to 15 each", "why": "one helper per option"}
    return {"helpers": "more than 10", "tool_calls": "many", "why": "clear split of duties"}

for q, kind in [("Capital of Bhutan?", "fact"),
                ("Compare 3 phones for a parent", "compare"),
                ("Map every EV maker in India and their supply chains", "deep")]:
    e = effort(kind)
    print(f"{q[:45]:<46} helpers: {e['helpers']}, calls: {e['tool_calls']}")
''')

TS_BRIEF = r'''
// Check a worker brief before sending it. Vague briefs caused duplicated work and gaps.
type Brief = { goal: string; format: string; tools: string[]; boundary: string };

function problems(b: Brief): string[] {
  const out: string[] = [];
  if (b.goal.split(" ").length < 6) out.push("goal too vague");
  if (!b.format) out.push("no output format");
  if (b.tools.length === 0) out.push("no tools named");
  if (!b.boundary) out.push("no boundary: may overlap other workers");
  return out;
}

async function runAll(briefs: Brief[]): Promise<string[]> {
  const jobs = briefs.map(async (b, i) => {
    const p = problems(b);
    return p.length ? `worker ${i + 1} NOT sent: ${p.join(", ")}` : `worker ${i + 1} done: ${b.goal}`;
  });
  return Promise.all(jobs);
}

runAll([
  { goal: "Find on road prices of the top 3 scooters in Pune", format: "table with source links", tools: ["web_search"], boundary: "prices only" },
  { goal: "Research scooters", format: "", tools: [], boundary: "" },
]).then((lines) => console.log(lines.join("\n")));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'The orchestrator and worker pattern', f'''
<h3>Election night</h3>
<p>It is six in the evening, the polling stations are closing. In the editorial office of a newspaper sits Mr Okonkwo. He has twelve reporters. He does not go out himself, although he would be good at it. He hands out slips of paper.</p>
<p>&ldquo;Adaeze, constituency 4. I want to know who is ahead, by how many votes, and one sentence from the winner. 80 words. At ten at the latest. You can call the returning officer, here is the number. Turnout in the city is being done by Bayo, leave that alone.&rdquo;</p>
<p>Twelve such slips. Then he waits. At ten twelve short texts are lying in front of him. He reads them, notices that two contradict each other, makes a call. Then he writes the front page. He is the only one that evening who knows everything, and he did not find out any of it himself.</p>
<p>This is an orchestrator with its workers. It is the most common form of a team of agents, and it is called that everywhere: orchestrator, lead or supervisor.</p>
<h3>Why the boss does not go out</h3>
<p>It is difficult for people who are good at something to leave it to others. Mr Okonkwo used to be the best reporter. In his first year as editor he ran off himself when something exciting happened. During this time six people called, and nobody answered.</p>
<p>With a lead agent it is the same, only for a different reason. When it begins to search itself, its desk fills up with details. After 40 pages about constituency 4 it has forgotten that there is a constituency 9. Its strength is precisely that it has little lying in front of it.</p>
{wwh('A lead agent that plans and delegates to worker agents, then combines their results.',
     'The parts of the job are only known after reading the request, and they can run in parallel.',
     'Plan, write one clear brief per worker, run them at the same time, collect short reports, combine, and check sources.')}
{scene('the newspaper editor', '<p>On election night a newspaper editor sends one reporter to each constituency. Each reporter gets a clear brief: which seat, what to find, how many words, and deadline 10 pm. Nobody covers two seats, and nobody writes the front page except the editor, who combines the reports into one story.</p>')}
{viz('agorch')}
<h3>Take away the slips</h3>
<p>In the animation you type in a question. The leader thinks: which parts does a good answer have? Then it writes an order for each. Read the example in step 2 slowly. It says what is to be found, in which form, with what, and what is not to be done.</p>
<p>Then three run at the same time, each comes back with a brief report with sources, and the leader puts it together.</p>
<p>Now take away the clear orders. You only have to tick off one box. Two workers do the same thing, and one part is missing. All of them worked hard. Nobody did anything wrong. They simply had not been told.</p>
<p>And with the third suggestion one of them does not come back. Look at what is repeated: only this one part. The other two are not asked to do it again. This sounds obvious. Many programs do it differently and begin again from the beginning.</p>
{run('orchestrate')}
<p>In the output of the program there are three sentences, and behind each there is an address. &ldquo;answer built from 3 reports, every claim has a source&rdquo;. The leader has a simple rule: no sentence without a source. A report without one goes back. Because it did not read the pages itself, this is its only way of being able to check anything.</p>
''', kw=['orchestrator', 'worker', 'supervisor', 'lead agent', 'delegate'])

K.lesson('brief', 'Writing briefs workers can follow', f'''
<h3>&ldquo;Bring something to drink&rdquo;</h3>
<p>You send somebody shopping and say, &ldquo;Bring something to drink.&rdquo; They come back with six bottles of lemonade. You had meant milk. Whose fault is it?</p>
<p>When Anthropic built its research team, the first version of the leader wrote orders of this kind: &ldquo;Research the shortage of chips.&rdquo; One worker looked at the crisis of 2021. Two others both looked at the supply chains of the current year. Nobody looked at the prices. The solution was not a better model. The leader was taught to write better orders.</p>
{table(['Part of a brief', 'Weak', 'Strong'], [
    ['Objective', 'Research scooters', 'Find on road prices of the top 3 electric scooters in Pune'],
    ['Output format', '(none)', 'A table: model, price, source link'],
    ['Tools and sources', '(none)', 'Web search. Prefer maker and RTO sites over forums'],
    ['Boundary', '(none)', 'Prices only. Another worker covers safety']])}
<h3>Four boxes that have to be filled in</h3>
<p>What is to be found out? Not &ldquo;scooters&rdquo;, but, &ldquo;the on-road prices of the three best-selling electric scooters in Pune&rdquo;. When somebody can say what the answer looks like, then the question is clear.</p>
<p>In which form? &ldquo;A table with model, price, link.&rdquo; If you do not say this, one brings a novel, the second three words and the third a table with other columns. The leader then has to fit together three things that do not fit.</p>
<p>With what? &ldquo;The web search. Take the pages of the manufacturers rather than forums.&rdquo; This saves half the way.</p>
<p>And where does it end? &ldquo;Only prices. Somebody else is looking after safety.&rdquo; This is the line that is nearly always missing. Somebody who searches diligently always finds something interesting at the side of the road. Without a boundary they stop and pick it up.</p>
{tsrun('brief', TS_BRIEF, {2: 'Every brief has the same four parts.', 6: 'A goal of only a few words is too vague.', 9: 'Without a boundary, workers overlap.', 14: 'Each brief becomes a job that runs at the same time.', 18: 'Promise.all waits for every worker.'})}
<h3>A gatekeeper for orders</h3>
<p>The program checks each order before it is sent off. If the goal only consists of a few words, it goes back. If the boundary is missing, too. Only what has passed is started, and all at the same time with Promise.all.</p>
<p>This check costs nothing, and it stands at the most favourable place of all. A bad order that is sent off costs ten minutes of a worker, and at the end a hole in the answer. A bad order that is noticed costs one second. In the chapter on patterns this was called a gate in front of the expensive step.</p>
<p>You can use the four boxes with people as well. Try it once. The next time that you ask somebody for something, write these four sentences. You will probably notice at the third box that you did not quite know yourself what you wanted.</p>
''', kw=['brief', 'objective', 'output format', 'boundary', 'parallel', 'Promise.all'])

K.lesson('effort', 'Scaling the effort to the question', f'''
<h3>A fire engine for a candle</h3>
<p>Somebody calls the fire brigade: &ldquo;A candle has fallen over, it is already out.&rdquo; If six vehicles with sirens turn up for this, something is wrong. If with a burning factory one person comes on a bicycle, too. A control centre has a list of which operation needs how much.</p>
<p>An early version of the research team started 50 helpers for simple questions. They searched the internet for sources that did not exist, and kept each other busy. A model has no natural feeling for what is worth what. For it each question is equally important, if nobody tells it.</p>
{run('effort')}
<h3>Three sizes</h3>
<p>The capital of Bhutan: no helper at all, the leader does it itself with a few calls. Comparing three telephones: two to four helpers. A map of all manufacturers of electric vehicles in India together with their suppliers: more than ten, with clearly separated tasks.</p>
<p>These rules are not in the program. They are in the instructions for the leader, as ordinary sentences. &ldquo;For a simple fact take one agent and 3 to 10 calls. For a comparison...&rdquo; You see again how much can be done with a few good sentences, if they contain numbers.</p>
<h3>Side by side on two levels</h3>
<p>In the same report there is something on speed. The leader started its helpers three to five at a time and not one after another. And each helper used several tools at the same time. Together, the time for difficult questions was shortened by up to 90 per cent. What took half an hour before took three minutes.</p>
<p>There is one disadvantage, and it is openly mentioned there. The leader waits until the whole group is back. If four are finished after one minute and the fifth takes ten, then everybody waits for ten. While they are out, it cannot tell them anything new either. This could be solved, but then it becomes considerably more complicated. If you are building your first team, wait.</p>
{note('Models are bad at guessing how much effort a task needs. Write the effort rules into the orchestrator’s prompt in plain numbers.', 'tip')}
<h3>Counting how much is enough</h3>
<p>How does Mr Okonkwo know whether he needs three reporters or twelve? He counts the constituencies. He does not ask himself, &ldquo;How important is the evening?&rdquo; but, &ldquo;How many separate things are there to find out?&rdquo;</p>
<p>A leader can count in the same way. Take the question, &ldquo;Which of these two laptops has the better battery?&rdquo; There are two things to find out, and they belong together. One worker, or none at all.</p>
<p>&ldquo;Compare the three largest providers of home internet in our city.&rdquo; Three things, each one separate. Three workers.</p>
<p>&ldquo;Which companies in the wind power industry have changed their boss this year?&rdquo; This one is different. You do not know how many there are. So first a single worker makes a list, and only then does one know how many there are to be. The first step is always to find out how large the task is.</p>
<p>Give the leader these three examples as part of its instructions, with the numbers. A model that has seen three cases with the right size will also guess the fourth correctly. A model that has only read, &ldquo;Use an appropriate number,&rdquo; takes five each time, because five sounds appropriate.</p>
<p>And put a hard upper limit in the program itself, for example at most eight, no matter what the leader wants. The sentences are there so that it usually chooses well. The limit is there for the one day on which it does not, so that the 50 helpers from the beginning of this lesson can never happen to you.</p>
''', kw=['effort', 'scale', 'tool calls', 'parallel tool calls', '90 percent'])

K.lesson('shapes', 'Supervisor, hierarchy and network', f'''
<h3>A football team, an army, and a village</h3>
<p>There are three basic forms in which people work together.</p>
<p>In the football team there is a coach, and everybody talks to her. If the left wing wants to change something, he says so to the coach. This is the supervisor.</p>
<p>In an army there is a general, below her are officers, below them soldiers. No general talks to 10,000 people. This is a hierarchy.</p>
<p>In a village everybody talks to everybody. It is lively, and there is always something going on. But if you want to know who decided that the fountain should be moved, nobody can tell you. This is a network.</p>
{table(['Shape', 'Who talks to whom', 'Good for', 'Watch out for'], [
    ['Supervisor', 'Lead to each worker', 'Most research and review tasks', 'The lead becomes a bottleneck'],
    ['Hierarchy', 'Top lead, team leads, workers', 'Large jobs with many workers', 'Messages lose detail at each level'],
    ['Network', 'Any agent to any agent', 'Open ended simulations', 'Loops, cost blow ups, hard debugging']])}
<h3>The column on the far right</h3>
<p>With the supervisor everything goes through one place. If there are five workers, that is fine. With fifty there are fifty reports on one desk, and we are back where we started.</p>
<p>With the hierarchy each level summarises. From 50 pages one becomes, from ten of these one again. Do you know the game in which a sentence is whispered from ear to ear? &ldquo;Two of the three prices are from last year&rdquo; becomes &ldquo;prices available&rdquo; after the second level.</p>
<p>With the network the worst can happen: two agents that hand each other a task all night long. For researchers who want to observe how groups behave this is exciting. For a system that is supposed to pay invoices it is not.</p>
<p>So take the first one. If it no longer suffices, ask first whether the task cannot be made smaller, and only then add a level.</p>
{deep('Making it reliable in production', '<p>Anthropic shared several lessons. Save the plan to memory, because long runs may trim the lead’s context. Let workers write big results to files or storage and pass back a pointer, so the lead does not play a game of telephone. When a worker fails, resume from that point instead of starting again. When you ship a new version, move traffic gradually from old to new while both run, called a rainbow deployment, so agents already running are not broken. Their lead also waited for each batch of workers before moving on, which is simple but can slow things down.</p>')}
<h3>The trick with the shelf</h3>
<p>One of the tips in the box above deserves an example. A worker has made a table with 400 rows. If it writes these into its report, the leader has to read them, and when it passes them on, copy them. In doing so mistakes happen, and it is expensive. Instead it puts the table on a shelf, into a file, and only writes, &ldquo;The table is at results/prices.csv, 400 rows, the cheapest is 71,000.&rdquo; Whoever needs it goes and gets it. No reporter reads out his whole notepad to Mr Okonkwo either.</p>
{see('agents', 'ag-durable', 'Agent design: durable execution', 'Resuming from saved steps is how long running teams survive failures.')}
<h3>Passing on without loss</h3>
<p>With each of these shapes there is the same weak point: something goes from one head into another. Look at how that happened with Mr Okonkwo. Adaeze was at the polling station. She saw crying helpers, heard three speeches, and noted down 40 numbers. What arrives at the office is 80 words. That is what it is supposed to be. But if at eleven he asks, &ldquo;How many invalid votes were there?&rdquo; it is not in the 80 words.</p>
<p>So the good reporters do two things. They send the 80 words, and they put their full notes in a folder to which he has access. The short text says where they are. Nearly always the short text is enough. In the one case in which it is not, nobody has to go out again.</p>
<p>This is the shelf from above, seen from the side of the person who writes the report. Three habits make it work:</p>
<ul><li>Keep the report short enough that five of them can be read in one go.</li><li>Always state where the complete version is, with the exact path.</li><li>Say what was not found. &ldquo;No figure for turnout in the north, the office did not answer.&rdquo; Otherwise the leader thinks that everything is there.</li></ul>
<p>The third point is the one with the greatest effect. A gap that has been mentioned can be filled. A gap that nobody mentions ends up in the newspaper.</p>
''', kw=['supervisor', 'hierarchical', 'network', 'topology', 'rainbow deployment', 'resume'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Lead plans, workers do parts, lead combines.</p>',
    '<p>Four part briefs, parallel workers.</p>',
    '<p>Effort rules, the right shape, short sourced reports.</p>',
    '<p>Saved plans, resume on failure, rainbow deployments, prompts tuned from traces.</p>')}
{grow('Delegate.', 'Brief well.', 'Run it reliably.')}
<h3>A second example: spring cleaning in a shared house</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Eight people live in a house, and once a year there is a big cleaning day. In the first year Pavla said at breakfast, &ldquo;Today we are cleaning everything. Off you go!&rdquo; In the evening three people had cleaned the kitchen, one after another. Nobody had cleaned the cellar. Two had argued about whether the sofa should be thrown away. Everybody was exhausted and cross.</p>
<p>In the second year she sat down with a piece of paper on the evening before. She did not clean herself on this day. That took some courage, and at first there were remarks.</p>
<p>She wrote slips. &ldquo;Jonas: bathroom on the first floor. Finished means: tiles, toilet, mirror, floor, and the bin is empty. The cleaning things are in the blue bucket. Not the washing machine, Mei is doing that.&rdquo; &ldquo;Mei: washing machine and everything to do with laundry. Finished means...&rdquo; Each slip had four lines.</p>
<p>With the attic she hesitated. Nobody had been up there for years. She did not know what there was. So she only sent somebody to look first. &ldquo;Samir: go up for ten minutes and tell me what is there. Do not carry anything.&rdquo; He came back: &ldquo;Boxes, a broken window, and a wasps&rsquo; nest.&rdquo; So the attic was not a task for one person with a broom. She changed the plan. A tradesman for the window, nobody near the nest.</p>
<p>For watering the flowers on the windowsill she did not write a slip. She did it herself while the coffee was running through. An order, a person, a report for half a minute of work: that would have been silly.</p>
<p>At two o&rsquo;clock Jonas was not back. The others were finished. She went up. He had discovered an old mosaic under the bath mat and was scrubbing it with a toothbrush. It looked wonderful. It had not been on the slip. She added to her notes for next year: &ldquo;Write down when it is good enough.&rdquo;</p>
<p>At four they walked through the house together. She had the slips in her hand and compared. In the kitchen the oven was missing. It said so on the slip, the person had forgotten it. Ten minutes. If she had only asked, &ldquo;Is everything done?&rdquo; they would all have said yes.</p>
<p>In the third year she wanted to divide the house into two teams, each with a leader of its own. With eight people. They laughed her out of the room, and rightly so.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The orchestrator is the cleverest part, so I put all my effort into it.&rdquo; It is true that it often gets the largest model. But look at where teams really fail: at the orders and at the reports. A brilliant leader with vague slips gets twelve texts that do not fit together. An average one with good slips gets twelve half pages from which an answer can be made. The work is in the paper that goes back and forth.</p>
{lab('Be the orchestrator', 'Take the question “Which city in India is best for a family holiday in December?”. Decide the effort band. Write three worker briefs with all four parts. Then swap briefs with a friend and check each other’s for gaps and overlaps.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>For a real task that you want to hand over write an order with the four boxes: what, in which form, with what, where it ends. Give it to somebody who knows nothing about it, and ask them to tell you in their own words what they would do now. Do not correct them. Only write down what they understood differently. Then improve the slip and try it with a second person.</p>
<p>Then take a question in the animation and set the number of workers to 4. Is there a fourth part that is really independent of the other three? If you have to think about it for a long time, you have found the right number.</p>
{recap([
    '<b>Orchestrator and workers</b>: the lead plans, briefs, starts workers, and combines short reports.',
    '<b>Briefs</b>: objective, output format, tools and sources, boundary.',
    '<b>Effort</b>: fact 1 agent and 3 to 10 calls, comparison 2 to 4 helpers, deep research more than 10.',
    '<b>Speed</b>: start 3 to 5 workers at once and call tools in parallel, up to 90% faster.',
    '<b>Shapes</b>: supervisor (common), hierarchy (large), network (rare). Save the plan, resume on failure.'],
    'Multi agent 1.3: handoffs and agents as tools.')}
{files('Two tasks: check a brief, and pick the effort band.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'The orchestrator mainly', ['Does every search itself', 'Plans, delegates to workers and combines their results', 'Only formats text', 'Stores files'], 1, 'Lead.', 'Workers do the detail.')
K.quiz('e', 'Workers in a supervisor team usually', ['Talk to each other all the time', 'Only talk to the lead', 'Talk to users', 'Never return anything'], 1, 'Star shape.', 'Easy to debug.')
K.quiz('e', 'A good brief includes', ['Only the topic', 'Objective, output format, tools and boundaries', 'The model name', 'A joke'], 1, 'Four parts.', 'Clear end points.')
K.quiz('e', 'Vague briefs mostly cause', ['Faster answers', 'Duplicated work and gaps', 'Lower prices', 'Nothing'], 1, 'Overlap.', 'Nobody knows where their job ends.')
K.quiz('m', 'For a simple fact, Anthropic’s rules use', ['50 helpers', 'One agent with 3 to 10 tool calls', '10 helpers', 'No tools'], 1, 'Small.', 'Effort matches the question.')
K.quiz('m', 'Parallel workers and parallel tool calls cut research time by up to', ['10%', '50%', '90%', '200%'], 2, '90%.', 'For complex queries.')
K.quiz('m', 'Why do workers return summaries instead of everything?', ['To save disk', 'To keep the lead’s context small and focused', 'Because tools forbid it', 'To hide errors'], 1, 'Compression.', 'The lead needs results, not raw pages.')
K.quiz('m', 'A rainbow deployment', ['Colours the UI', 'Moves traffic gradually from the old version to the new while both run', 'Deletes old agents', 'Runs only at night'], 1, 'Gradual.', 'Running agents are not broken.')
K.quiz('h', 'Which shape is hardest to debug?', ['Supervisor', 'Hierarchy', 'Network where any agent can call any other', 'Single agent'], 2, 'Network.', 'Loops and surprises.')
K.quiz('h', 'A worker fails halfway through a long run. Best response?', ['Restart everything', 'Retry or resume that worker from its saved state', 'Ignore it silently', 'Delete the plan'], 1, 'Resume.', 'Do not throw away good work.')
K.quiz('x', 'Interview: design a research agent team for analysts comparing 20 companies.', ['One agent reads everything', 'A lead with effort rules, one worker per few companies with four part briefs, parallel runs, short sourced reports written to storage, a citation check, resume on failure, and evaluations on known answers', 'Twenty agents talking freely', 'Ask the user to do it'], 1, 'Supervisor plus reliability.', 'Briefs, parallel, sources, resume, evals.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The lead starts 4 workers. Each makes 12 tool calls. Total worker tool calls?', '48', 'Multiply.', ['4 workers.', '12 each.', eq('48')], check=48)
K.calc('e', 'Each worker returns a 1,500 token report. Tokens added to the lead for 4 workers?', '6000', 'Multiply.', ['4 &times; 1,500.', 'Summaries only.', eq('6,000')], check=6000)
K.calc('m', 'Workers in sequence take 5 minutes each, 4 workers. In parallel the slowest takes 6. Minutes saved?', '14', 'Subtract.', ['20 in sequence.', '6 in parallel.', eq('14')], check=14)
K.calc('m', 'Research took 50 minutes before. A 90% cut makes it how many minutes?', '5', 'Keep 10%.', ['50 &times; 0.1.', 'After the cut.', eq('5')], check=5)
K.calc('h', 'Each worker reads 60,000 tokens and returns 2,000. What fraction of what it read reaches the lead? 3 decimals.', '0.033', 'Divide.', ['2,000 / 60,000.', 'Compression.', eq('0.033')], check=0.0333, tol=0.0006)
K.calc('h', 'Two of 5 workers overlap fully because of vague briefs. What fraction of worker effort is wasted?', '0.2', 'One of the two is wasted.', ['1 wasted worker.', '/ 5.', eq('0.2')], check=0.2, tol=0.001)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('brief_gaps', 'e', 'Find the gaps in a brief',
         '<p>Write <code>brief_gaps(b)</code>. b is a dict that may have keys "goal", "format", "tools" and "boundary". Return a list of the missing or empty keys, in that order.</p>',
         '''
def brief_gaps(b):
    # your code here
    pass
''', [('brief_gaps({"goal": "Find prices", "format": "table", "tools": ["web"], "boundary": "prices only"})', []),
      ('brief_gaps({"goal": "Research"})', ['format', 'tools', 'boundary']),
      ('brief_gaps({"goal": "", "format": "x", "tools": [], "boundary": "y"})', ['goal', 'tools'])],
         '''
def brief_gaps(b):
    return [k for k in ["goal", "format", "tools", "boundary"] if not b.get(k)]
''', 'An empty string or empty list counts as missing.', '<p>Checking briefs in code catches the vague ones before they waste a worker.</p>')
K.assign('helpers_for', 'm', 'Pick the effort band',
         '<p>Write <code>helpers_for(kind, options)</code>. For kind "fact" return 0. For "compare" return the number of options, but at least 2 and at most 4. For anything else return 10.</p>',
         '''
def helpers_for(kind, options):
    # your code here
    pass
''', [('helpers_for("fact", 5)', 0), ('helpers_for("compare", 3)', 3), ('helpers_for("compare", 9)', 4), ('helpers_for("compare", 1)', 2), ('helpers_for("deep", 0)', 10)],
         '''
def helpers_for(kind, options):
    if kind == "fact":
        return 0
    if kind == "compare":
        return max(2, min(4, options))
    return 10
''', 'max(2, min(4, n)) clamps a number into a range.', '<p>Plain number rules stop the lead from starting 50 helpers for a simple question.</p>')

K.must('Orchestrator and workers', 'The lead plans, briefs and starts workers, then combines their short reports. Workers do not see each other.')
K.must('Four part brief', 'Objective, output format, tools and sources, boundary. Vague briefs cause duplicated work and gaps.')
K.must('Effort rules', 'Fact: 1 agent, 3 to 10 calls. Comparison: 2 to 4 helpers, 10 to 15 calls each. Deep research: more than 10 helpers.')
K.must('Speed', 'Start 3 to 5 workers at once, call tools in parallel. Up to 90% less time on complex research (Anthropic, June 2025).')
K.must('Shapes and reliability', 'Supervisor, hierarchy, network. Save the plan, pass big results by reference, resume failed workers, use rainbow deployments.')

T = K.topic(
    slug='ag-orch', topic='ag-orch', step=(1, 'Teams of agents', 'ag-x1', 'When many agents beat one, how a lead agent directs helpers, and how agents pass work to each other.', 'Multi agent systems'),
    title='Orchestrators and workers', short='Orchestrators and workers', badge='1.2', minutes=40,
    lead='Build the most common team design: a lead agent that plans, writes clear four part briefs, runs workers in parallel, scales effort to the question and combines sourced reports, and learn the supervisor, hierarchy and network shapes.',
    desc='orchestrator, worker, supervisor, lead agent, brief, objective, output format, boundary, effort rules, parallel, tool calls, 90 percent, hierarchical, network, rainbow deployment, citation, resume, Promise.all, TypeScript',
    summary='A lead agent that plans, briefs workers, runs them in parallel and combines the results.',
    keywords=['orchestrator', 'workers', 'briefs', 'supervisor'],
    recap='<p>The lead plans, writes four part briefs, runs workers in parallel with effort matched to the question, and combines short sourced reports.</p>',
    added='2026-12-08')
