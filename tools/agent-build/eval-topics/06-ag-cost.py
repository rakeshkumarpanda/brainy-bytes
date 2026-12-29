# Evaluation and production 2.3: cost and latency. Prices checked on Anthropic's pricing page on 12 December 2026:
# Claude Haiku 5.5 0.10 dollars input and 0.50 output per million tokens for prompts up to 100k tokens (0.50 and 2.50
# above), Sonnet 5.5 2 and 10, Opus 5.5 4 and 20. Prompt caching: 5 minute cache writes cost 1.25 times the input
# price, 1 hour writes 2 times, cache reads 0.1 times on most models and 0.05 times on Opus 5.5 and Sonnet 5.5. The
# Batch API is 50 percent off input and output. Anthropic's multi agent research post (June 2025) reported agents
# using about 4 times the tokens of chat and multi agent systems about 15 times, and parallel tool calls cutting
# research time by up to 90 percent.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-cost')
K = Kit()

K.code('runcost', r'''
# Cost of one agent run. Every step resends the history, so input grows step by step.
IN, OUT = 2.0, 10.0              # dollars per million tokens (Sonnet 5.5, December 2026)
CACHE_READ = 0.05                # Sonnet 5.5 cache reads cost 0.05 x input

def run_cost(steps, start=5000, grow=1500, out=300, cached=False):
    total = 0.0
    for i in range(steps):
        ctx = start + i * grow
        reused = start + (i - 1) * grow if cached and i > 0 else 0
        fresh = ctx - reused
        total += (fresh * IN + reused * IN * CACHE_READ + out * OUT) / 1_000_000
        if cached:
            total += fresh * IN * 0.25 / 1_000_000      # writing new tokens to the cache costs 1.25 x
    return total

for steps in [4, 12]:
    plain, cache = run_cost(steps), run_cost(steps, cached=True)
    print(f"{steps:>2} steps: ${plain:.4f} plain, ${cache:.4f} cached ({1 - cache / plain:.0%} less)")
''')

K.code('routing', r'''
# Route easy steps to a small model and hard steps to a big one. Prices per million tokens, December 2026.
PRICES = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}

def step_cost(model, tokens_in, tokens_out):
    pin, pout = PRICES[model]
    return (tokens_in * pin + tokens_out * pout) / 1_000_000

steps = [("classify request", "easy"), ("search orders", "easy"), ("plan refund", "hard"),
         ("draft reply", "hard"), ("check format", "easy")]

all_big = sum(step_cost("opus", 6000, 300) for _ in steps)
routed = sum(step_cost("haiku" if kind == "easy" else "sonnet", 6000, 300) for _, kind in steps)
print(f"all Opus: ${all_big:.4f}   routed: ${routed:.4f}   saving {1 - routed / all_big:.0%}")
''')

TS_BUDGET = r'''
// A budget guard: stop the agent loop before it spends more than its token or step budget.
type Budget = { maxTokens: number; maxSteps: number };

function runWithBudget(stepTokens: number[], b: Budget): string {
  let used = 0;
  for (let i = 0; i < stepTokens.length; i++) {
    if (i >= b.maxSteps) return `stopped: step limit ${b.maxSteps} reached, used ${used} tokens`;
    if (used + stepTokens[i] > b.maxTokens) return `stopped before step ${i + 1}: would pass ${b.maxTokens} tokens`;
    used += stepTokens[i];
  }
  return `finished in ${stepTokens.length} steps, ${used} tokens`;
}

const normal = [5000, 6500, 8000, 9500];
const runaway = Array.from({ length: 40 }, (_, i) => 5000 + i * 1500);
console.log(runWithBudget(normal, { maxTokens: 60_000, maxSteps: 20 }));
console.log(runWithBudget(runaway, { maxTokens: 60_000, maxSteps: 20 }));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why agents cost more than chats', f'''
<h3>The meter in the taxi</h3>
<p>You get into a taxi. The meter shows a small number. It runs with every kilometre, and it also runs when you are standing at a red light. The driver takes a wrong turning, drives round the block, and stands at the same corner again. The meter has not forgotten the detour. At the end you pay for all of it.</p>
<p>Now imagine a strange taxi in which each kilometre costs more than the one before. The first 10 cents, the second 14, the third 18. You would think very hard about whether you want to drive the detour.</p>
<p>An agent is exactly this strange taxi.</p>
<h3>Why this is so</h3>
<p>You know the reason from the chapter on the loop. A chat is one call. An agent is many, and with each one everything is sent again: the instructions, the labels of all the tools, each result so far. The third call contains the first two, the tenth the first nine.</p>
<p>Anthropic measured this in its own systems. Agents used about four times as many tokens as ordinary chats, and teams of agents about 15 times. This does not mean that agents are bad. A taxi is more expensive than the bus as well, and sometimes one needs it. But one should know that the meter is running.</p>
<p>With time it is the same. Each round takes a few seconds. With 12 rounds half a minute has passed.</p>
{wwh('Understanding and reducing the money and time each agent run takes.',
     'Costs and delays grow with every step and every token. At thousands of runs a day, small savings add up to a lot.',
     'Measure tokens and time per run, cache the repeated parts, use smaller models for easy steps, batch work that can wait, cap budgets, and cut needless steps.')}
{scene('the taxi meter', '<p>A taxi meter runs for every kilometre and every minute stuck in traffic. A driver who takes a longer road, or keeps going back to the same place, costs you more for the same trip. An agent’s token meter works the same way: every extra step and every repeated page costs money and time.</p>')}
{viz('agcost')}
<h3>Turn the switches one after another</h3>
<p>At the start the animation has 12 steps and no savings. The first call has about 4,000 tokens, each further one 1,500 more. Let us check what it shows.</p>
<p>12 × 4,000 = 48,000</p>
<p>1,500 × (0 + 1 + 2 + ... + 11) = 1,500 × 66 = 99,000</p>
<p>48,000 + 99,000 = 147,000 input tokens</p>
<p>At the example price of 3 dollars per million this is 0.441 dollars. In addition there are 3,600 output tokens at 15 dollars per million, so 0.054. Together 0.495. Exactly what is in the third step.</p>
<p>Look at the proportion. 147,000 went in and 3,600 came out. Nine tenths of the money is for reading what it has already read before.</p>
<p>Now switch on caching and read off the new number. Then the cheaper model for easy steps. Then the overnight job. Write down the four numbers. What remains is a fraction.</p>
<p>After that switch everything off again and set the number of steps to 6. What has a greater effect, a discount or half the way? Try it. You will come back to this at the end of the chapter.</p>
''', kw=['cost', 'tokens', 'latency', 'agent loop', 'context growth'])

K.lesson('prices', 'How model pricing works', f'''
<h3>A price list like at the printer&rsquo;s</h3>
<p>At a copy shop there are two prices: one for scanning in and one for printing out. Printing out is more expensive. With models it is the same. What you send in is called input, what comes out is output. The prices are given per million tokens, since a single token costs so little that nobody could write it down.</p>
{table(['Model (Dec 2026)', 'Input per million', 'Output per million'], [
    ['Claude Haiku 5.5 (prompts up to 100k tokens)', '0.10 dollars', '0.50 dollars'],
    ['Claude Sonnet 5.6', '2 dollars', '10 dollars'],
    ['Claude Opus 5.6', '4 dollars', '20 dollars']])}
<h3>Three sizes, compared</h3>
<p>These are the prices from Anthropic&rsquo;s page at the end of December 2026. Look at the proportions rather than at the individual numbers.</p>
<p>Output costs five times as much as input, in all three rows. The large model costs twice as much as the medium one. And the small one costs a twentieth of the medium one and a fortieth of the large one. With very long inputs of more than 100,000 tokens its price rises to 0.50 and 2.50, but it is still the cheapest by far.</p>
<p>This is an enormous span. If a step can be done by the small one, then you can carry it out 40 times for the price of a single one with the large one.</p>
<p>Let us work out an example. A step with 6,000 tokens in and 300 out.</p>
<p>Large: 6,000 × 4 ÷ 1,000,000 + 300 × 20 ÷ 1,000,000 = 0.024 + 0.006 = 0.030 dollars</p>
<p>Small: 6,000 × 0.10 ÷ 1,000,000 + 300 × 0.50 ÷ 1,000,000 = 0.0006 + 0.00015 = 0.00075 dollars</p>
{table(['Discount', 'How much', 'When to use'], [
    ['Prompt caching, read', '0.1 times input (0.05 on Opus 5.6 and Sonnet 5.6)', 'The same start of the prompt is sent again and again'],
    ['Prompt caching, write', '1.25 times input for 5 minutes, 2 times for 1 hour', 'Paid once when the cache is filled'],
    ['Batch API', '50 percent off input and output', 'Work that can wait, such as overnight evals']])}
<h3>The discounts on the back</h3>
<p>Every shop has a back page with special offers. Here there are two.</p>
<p>Whoever sends the same beginning again and again pays only a tenth for it, with some models even only a twentieth. For this one pays a quarter more once when it is stored. This is worth it already from the second time on.</p>
<p>And whoever is not in a hurry pays half. You hand in a pile of jobs, and they are dealt with within a day. It is like with a dry cleaner&rsquo;s that has a cheaper price for &ldquo;ready tomorrow&rdquo;. For a customer who is waiting this is out of the question. For the 500 test runs overnight it is perfect. Many people test for the full price during the day, simply because they never thought of it.</p>
{note('Prices change often. Always check the provider’s current price page before planning a budget.', 'tip')}
''', kw=['pricing', 'per million tokens', 'input', 'output', 'prompt caching', 'batch API'])

K.lesson('caching', 'Prompt caching for agents', f'''
<h3>Reading the book from the beginning</h3>
<p>A child wants to have a story read to them every evening. The mother reads chapter 1 on Monday. On Tuesday the child says, &ldquo;From the beginning!&rdquo; and she reads 1 and 2. On Wednesday 1, 2 and 3. After three weeks they need four hours per evening.</p>
<p>At some point they agree on something. She says, &ldquo;You know what happened up to yesterday,&rdquo; opens the book at the bookmark and continues from there.</p>
<p>Prompt caching is this bookmark. The provider remembers the beginning which it has already worked through. If the next request begins in exactly the same way, it continues from the bookmark.</p>
{run('runcost')}
<h3>Reading the two rows</h3>
<p>With 4 steps: 0.0700 dollars without and 0.0377 with. 46 per cent less. With 12 steps: 0.3540 without and 0.1035 with. 71 per cent less.</p>
<p>The longer the run, the more you save. This is logical, since it is exactly the repetition that becomes cheaper, and with a long run nearly everything is repetition. Compare the two columns in another way as well: without the bookmark, three times as many steps cost five times as much. With it, not quite three times. The strange taxi has become a nearly normal one.</p>
<p>It also gets faster. Whoever does not have to read the first 200 pages begins to speak earlier.</p>
<h3>The bookmark falls out easily</h3>
<p>It only works if the beginning is the same, letter by letter. Three things that ruin it again and again:</p>
<p>A time at the very top. &ldquo;It is Tuesday, 14:03:27.&rdquo; Different with each call. Move it to the end, or leave out the seconds, or give the model a tool with which it can look at the clock.</p>
<p>Tools in a changing order. Sort them.</p>
<p>Clearing up in the middle. If you take away old results, as in the chapter on context, the beginning is no longer the same from this place on. Then it has to be stored anew. So clear up seldom and then thoroughly.</p>
<p>And look at whether it really works. In each answer there is a number saying how many tokens came from the cache. If there is a zero there, although you have switched it on, then something at the front is changing. Look for it. It is nearly always something tiny.</p>
<h3>The bookmark, worked out by hand</h3>
<p>The program gives you finished sums. Here is a small one that you can check in your head. The beginning of your request, so the instructions and the labels of the tools, is 10,000 tokens long. The agent makes ten calls. The price is 2 dollars per million tokens of input.</p>
<p>Without the bookmark: 10 × 10,000 = 100,000 tokens. At 2 dollars per million this is 0.20 dollars.</p>
<p>With it: the first call writes it, for one and a quarter times the price. 10,000 × 2.50 ÷ 1,000,000 = 0.025 dollars. The other nine read it for a twentieth, so 0.10 dollars per million. 9 × 10,000 × 0.10 ÷ 1,000,000 = 0.009 dollars. Together 0.034.</p>
<p>From 0.20 to 0.034, so 83 per cent less for this part.</p>
<p>When is it not worth it? If there is no second call. Then you have paid 0.025 in place of 0.020 and got nothing for it. And if the second one comes too late. The bookmark is kept for five minutes, and each time it is used the five minutes start anew. An agent that waits for a person for an hour comes back, and the bookmark has fallen out. For this there is the version for an hour, at which the writing costs double. Work it out: from the second reading on it has paid for itself as well.</p>
''', kw=['prompt caching', 'cache read', 'cache write', 'prefix', 'cost per run'])

K.lesson('route', 'Right sized models and fewer steps', f'''
<h3>You do not take the surgeon for a plaster</h3>
<p>In a doctor&rsquo;s practice somebody at the reception takes the names. A nurse takes blood. The doctor makes the diagnosis. If the doctor did all of it herself, it would not get any better. It would only be more expensive, and the waiting room would be full.</p>
<p>Many agents use the largest model for everything. The first step is, &ldquo;Is this a question about a delivery or about a bill?&rdquo; A small model can do that in half a second.</p>
{run('routing')}
<h3>Five steps, two prices</h3>
<p>The program has five steps. Three of them are easy: classify, search, check the form. Two are difficult: plan, write. If everything goes to the large model, it is 0.1500 dollars. If the easy ones go to the small one and the difficult ones to the medium one, it is 0.0323. 78 per cent less.</p>
<p>Check whether you can find out where the money is now. The three easy steps together: 3 × 0.00075 = 0.00225. The two difficult ones with the medium model: 2 × 0.015 = 0.030. So the easy steps have practically become free. If you want to save further, you only have to look at the two difficult ones.</p>
<h3>The trap with this</h3>
<p>&ldquo;78 per cent less&rdquo; is the bill of one run. But suppose that the medium model makes a mistake in the plan in one of ten cases, and the large one only in one of fifty. A mistake means a dissatisfied customer and a person who spends ten minutes on it. Then the cheap version may be the more expensive one.</p>
<p>So never calculate per call. Calculate per task that was solved. Take your evaluation tasks, run both versions and divide the costs by the number of successes. Sometimes the large model wins, because it needs 5 steps and the small one 14.</p>
{table(['To save', 'Try', 'Watch out for'], [
    ['Money', 'Caching, small models for easy steps, batch for waiting work', 'Quality drops on hard steps, check with evals'],
    ['Time', 'Parallel tool calls, streaming replies, fewer steps, caching', 'Parallel calls can raise cost'],
    ['Both', 'Shorter tool results, trimmed history, clearer tools', 'Dropping facts the agent needs']])}
<h3>Fewer steps are the best discount</h3>
<p>Before you turn to discounts look at how your agent works. Does it call a tool three times when once would have been enough? Then build a better one, as in the chapter on tools. Does it get 5,000 tokens back where 200 would do? Does it ask one after another what it could ask at the same time?</p>
<p>A step that does not take place costs nothing, takes no time and cannot go wrong. No discount in the world is as good as that.</p>
{see('agents', 'ag-context', 'Agent design: context engineering', 'Trimming and compacting context saves tokens on every step.')}
<h3>Counting per solved task</h3>
<p>Here is the calculation that is so often left out. Suppose that with the cheap mixture a run costs 0.03 dollars and succeeds in 80 of 100 cases. With the large model it costs 0.15 and succeeds in 95. If it fails, a person has to step in, and this costs 2 dollars in working time.</p>
<p>Cheap: 0.03 + 0.20 × 2 = 0.03 + 0.40 = 0.43 dollars per request.</p>
<p>Large: 0.15 + 0.05 × 2 = 0.15 + 0.10 = 0.25 dollars per request.</p>
<p>The model that is five times as expensive is the cheaper one, by a wide margin. The bill for the tokens is higher, and the bill for everything together is lower. If you only look at the page of the provider, you make the wrong decision and are even proud of it.</p>
<p>Now turn it round. If a failure costs only 0.10 dollars, because the user simply types it again, then it is 0.03 + 0.02 = 0.05 against 0.15 + 0.005 = 0.155. Now the cheap one wins clearly.</p>
<p>So the first number that you need is not on any price list. It is, &ldquo;What does it cost us when it goes wrong?&rdquo; Ask the people who clear up afterwards. They know it, and usually nobody has ever asked them.</p>
''', kw=['model routing', 'small models', 'parallel tool calls', 'streaming', 'fewer steps'])

K.lesson('budget', 'Budgets and runaway agents', f'''
<h3>The tap that nobody turned off</h3>
<p>Somebody goes on holiday for two weeks and leaves the tap running a little. Nothing breaks. No alarm. When they come back, there is a bill.</p>
<p>An agent that goes round in circles is this tap. It searches, finds nothing, searches again. Each individual call is correct. There is no error message. Because the history grows with every round, each lap is more expensive than the one before. In one night a single one of them can use up what was planned for a month.</p>
{tsrun('budgetguard', TS_BUDGET, {2: 'Two limits: total tokens and number of steps.', 7: 'Stop when the step limit is reached.', 8: 'Stop before a step that would break the budget, not after.', 15: 'A runaway agent whose context grows forever.'})}
<h3>A guard with two limits</h3>
<p>The program has a run whose steps become larger and larger. The guard knows two limits: the number of steps and the total of the tokens. Before each step it asks, &ldquo;If I do this one too, will I be over?&rdquo; If so, it stops before it.</p>
<p>Before, and not after. This is a small word with a large effect. With an agent the next step may be the largest of all. If you only check afterwards, you find out that it was too much when it has already been paid for.</p>
<h3>What happens when the limit is reached</h3>
<p>Do not simply break off. Imagine that you are the user. You have been waiting for a minute, and then it says &ldquo;Error&rdquo;. It is better if the agent gets one last, small round without tools: &ldquo;You have to stop now. Say what you have found out and what is still missing.&rdquo; Then the user gets something they can use. &ldquo;I have compared three of the five hotels. Shall I continue?&rdquo;</p>
<p>And write it down. A limit that has been reached is always a story. If it happens once a week, look at the trace. If it happens to every tenth user, then either the limit is too tight or the agent cannot do this kind of task.</p>
{steps('Cost and speed routine', [
    'Record tokens, cost and time for every run in your traces.',
    'Turn on prompt caching and keep the stable prompt parts first.',
    'Route easy steps to a smaller model, and check quality with evals.',
    'Send work that can wait through the Batch API.',
    'Set step and budget limits, and alert on runs that hit them.'])}
<h3>Three nets, one above the other</h3>
<p>Put limits at three heights. Per run: so that one agent cannot run away. Per user and day: so that one person, or a program that pretends to be one, cannot use up everything. And per month at the provider: for the case that the first two have a mistake. The last one takes two minutes to set up, on a web page. Do it before you write the first line of code. You will forget it until the night on which you are glad about it.</p>
''', kw=['budget', 'step limit', 'runaway', 'loop guard'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Agents cost more because they make many calls.</p>',
    '<p>Work out the cost of a run with growing context.</p>',
    '<p>Caching, routing, batching, budgets, checked by evals.</p>',
    '<p>Designs that need fewer steps, cost plans at scale.</p>')}
{grow('Know where money goes.', 'Cut it safely.', 'Plan it at scale.')}
<h3>A second example: the electricity bill of a bakery</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Okafor bakery has an electricity bill of 3,800 a month. Mrs Okafor asks an adviser, a quiet woman named Solveig. She does not begin with advice. She sticks small measuring devices on all the machines and says, &ldquo;In a week I will come back.&rdquo;</p>
<p>After a week there is a list. The large oven: 61 per cent. The cold store: 22. The dough machine: 6. Lighting: 4. The coffee machine: 3. The rest is small stuff.</p>
<p>&ldquo;I have been turning off the light behind everybody for years,&rdquo; says Mrs Okafor. Solveig nods. &ldquo;That was good for 15 a month.&rdquo; Without measuring she would have continued with it for another ten years. This is the trace with the costs in it.</p>
<p>They look at the oven. It is heated up at four, and it takes an hour. Then the bread goes in. Then it cools down. At nine it is heated up again for the rolls, and at eleven for the cakes. Three times from cold. &ldquo;What if everything went in one after another, while it is hot?&rdquo; This is the bookmark. What has been heated once is used again. The oven alone now needs a third less.</p>
<p>Then she sees that they toast sandwiches in the large oven as well. Four sandwiches in an oven for 200 loaves of bread. A small grill for 90 does it in the same time. This is the right model for the step.</p>
<p>Overnight electricity costs half. The dough machine and the ice maker can run at three in the morning, nobody has to stand next to them. The rolls cannot. The customers want them warm. This is the batch job and its limit.</p>
<p>And then there was the cold store. It was running constantly, day and night, and nobody had thought anything of it. Solveig held her hand on the seal of the door. There was a draught. For how long? &ldquo;It has always hummed like this.&rdquo; It was the agent that goes round in circles. No error message, no alarm, only a hum. They fitted a new seal for 40 and a small device that sends a message when the motor has been running for more than two hours.</p>
<p>After three months the bill was 1,900. The bread was the same. Mrs Okafor had also considered buying cheaper flour. Solveig had advised against it. &ldquo;With this you save 80 and lose the customers who come because of the bread. First measure, then ask what nobody will notice. The flour they will notice.&rdquo;</p>
<p>When she left, she said something else: &ldquo;The cheapest loaf is the one that you did not have to throw away.&rdquo; They had been baking 30 too many every day. This was not on any measuring device. It was in the bin.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Tokens are getting cheaper and cheaper, so this will take care of itself.&rdquo; The price per token has been falling for years, that is true. But agents become more capable, run for longer, read more, and get helpers. Many companies today pay less per token and more per month than two years ago. It is like with light bulbs. Since they became economical, there are ten times as many.</p>
{lab('Price your agent', 'Run the agent from your lab five times and record input and output tokens for each step. Work out the cost per run with today’s prices, then again with caching and with a smaller model for easy steps. Estimate the monthly bill at 1,000 runs a day.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find out what the most expensive thing is in something that you do regularly. Take the shopping of one week, or the petrol of one month. Guess first, then write everything down and add it up. How far off were you? Then look for the counterpart of each of the five ways of saving: not fetching the same thing twice, a smaller tool for a small task, doing it when it is cheap, fewer steps, and a limit.</p>
<p>After that find out in the animation with 20 steps what saves more: all three discounts together, or halving the number of steps. And then both.</p>
{recap([
    '<b>Why costly</b>: many calls, and the history is resent each step. Agents about 4x a chat, teams about 15x.',
    '<b>Prices (Dec 2026)</b>: Haiku 5.5 0.10 and 0.50, Sonnet 5.6 2 and 10, Opus 5.6 4 and 20 dollars per million.',
    '<b>Caching</b>: reads 0.1x input (0.05x on the newest models), writes 1.25x for 5 minutes. Stable parts first.',
    '<b>Routing and steps</b>: small models for easy steps, parallel tools, fewer steps. Batch is 50% off.',
    '<b>Budgets</b>: step and token limits on every run, with alerts.'],
    'Evaluation 2.4: careers and next steps.')}
{files('Two tasks: cost of a run, and a budget guard.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why do agents cost more than chats?', ['They use colour', 'They make many model calls and resend the history each time', 'They are slower to type', 'They need GPUs at home'], 1, 'Many calls.', 'Input grows each step.')
K.quiz('e', 'Model prices are usually quoted per', ['Word', 'Million tokens', 'Minute', 'User'], 1, 'Tokens.', 'Input and output priced separately.')
K.quiz('e', 'The Batch API gives', ['Faster answers', '50% off for work that can wait', 'Free tokens', 'More tools'], 1, 'Half price.', 'Good for overnight evals.')
K.quiz('e', 'A step limit protects against', ['Good answers', 'Runaway loops that burn the budget', 'Short prompts', 'Caching'], 1, 'Runaway.', 'Stop cleanly.')
K.quiz('m', 'Prompt caching helps agents because', ['Each request repeats the same start: system prompt, tools, history', 'It deletes history', 'It is free forever', 'It changes the model'], 0, 'Repeated prefix.', 'Cheaper and faster.')
K.quiz('m', 'To keep the cache working, put', ['Changing parts first', 'Stable parts first and changing parts last', 'Everything random', 'Tools at the end only'], 1, 'Stable first.', 'Same prefix every call.')
K.quiz('m', 'Model routing means', ['Sending all steps to the biggest model', 'Sending easy steps to a small model and hard ones to a bigger one', 'Using no model', 'Choosing a model at random'], 1, 'Right size.', 'Check quality with evals.')
K.quiz('m', 'Agents are mostly heavy on', ['Output tokens', 'Input tokens', 'Images', 'Disk'], 1, 'Input.', 'History resent each step.')
K.quiz('h', 'Parallel tool calls mostly save', ['Money', 'Time', 'Memory', 'Nothing'], 1, 'Wall clock time.', 'Cost may stay the same or rise.')
K.quiz('h', 'After switching easy steps to a small model, you should', ['Celebrate', 'Run evals to check quality did not drop', 'Remove all big models', 'Turn off tracing'], 1, 'Check.', 'Savings must not break answers.')
K.quiz('x', 'Interview: the agent bill doubled this month. What do you do?', ['Switch provider at once', 'Use traces to find which runs and steps grew (more steps, longer tool results, loops, missing cache hits), fix caching and prompt order, route easy steps to smaller models, batch waiting work, add budgets and alerts, and confirm with evals', 'Limit users', 'Ignore it'], 1, 'Measure, then cut.', 'Traces show where.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A run uses 2 million input tokens at 2 dollars per million. Input cost in dollars?', '4', 'Multiply.', ['2 &times; 2.', 'Dollars.', eq('4')], check=4)
K.calc('e', 'A batch job would cost 30 dollars at normal prices. With the 50% batch discount?', '15', 'Halve.', ['30 &times; 0.5.', 'Batch.', eq('15')], check=15)
K.calc('m', 'Steps send 5,000, 6,500, 8,000 and 9,500 input tokens. Total input tokens?', '29000', 'Add.', ['5,000 + 6,500 + 8,000 + 9,500.', 'Total.', eq('29,000')], check=29000)
K.calc('m', '1 million input tokens at 2 dollars, 80% read from cache at 0.05 times the price. Input cost in dollars? 2 decimals.', '0.48', 'Split fresh and cached.', ['Fresh 0.2M &times; 2 = 0.40.', 'Cached 0.8M &times; 0.10 = 0.08.', eq('0.48')], check=0.48, tol=0.005)
K.calc('h', 'A run costs 0.06 dollars. 10,000 runs a day for 30 days. Monthly dollars?', '18000', 'Multiply.', ['0.06 &times; 10,000 = 600 a day.', '&times; 30.', eq('18,000')], check=18000)
K.calc('h', 'Caching cuts each run from 0.06 to 0.025 dollars. Monthly saving at 10,000 runs a day for 30 days?', '10500', 'Difference times runs.', ['0.035 saved per run.', '&times; 300,000.', eq('10,500')], check=10500)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('loop_tokens', 'e', 'Input tokens of a loop',
         '<p>Write <code>loop_tokens(steps, start, grow)</code>. Step 1 sends start tokens, and each later step sends grow more than the step before. Return the total input tokens over all steps.</p>',
         '''
def loop_tokens(steps, start, grow):
    # your code here
    pass
''', [('loop_tokens(4, 5000, 1500)', 29000), ('loop_tokens(1, 5000, 1500)', 5000), ('loop_tokens(0, 5000, 1500)', 0)],
         '''
def loop_tokens(steps, start, grow):
    return sum(start + i * grow for i in range(steps))
''', 'Step i sends start + i times grow.', '<p>Input grows with every step, so long loops get expensive fast.</p>')
K.assign('within_budget', 'm', 'Budget guard',
         '<p>Write <code>within_budget(step_tokens, max_tokens, max_steps)</code>. Go through the list in order. Before each step, stop if you have already done max_steps steps, or if adding this step would pass max_tokens. Return a tuple (steps_done, tokens_used).</p>',
         '''
def within_budget(step_tokens, max_tokens, max_steps):
    # your code here
    pass
''', [('within_budget([5000, 6500, 8000], 60000, 20)', (3, 19500)), ('within_budget([30000, 40000], 60000, 20)', (1, 30000)), ('within_budget([1, 1, 1, 1], 100, 2)', (2, 2))],
         '''
def within_budget(step_tokens, max_tokens, max_steps):
    used, done = 0, 0
    for t in step_tokens:
        if done >= max_steps or used + t > max_tokens:
            break
        used += t
        done += 1
    return (done, used)
''', 'Check both limits before adding the step.', '<p>Stopping before the limit, not after, keeps the bill predictable.</p>')

K.must('Why agents cost more', 'Many model calls, each resending the history. Agents about 4x the tokens of a chat, multi agent teams about 15x (Anthropic, June 2025).')
K.must('Prices (Dec 2026)', 'Per million tokens: Haiku 5.5 0.10 in and 0.50 out, Sonnet 5.6 2 and 10, Opus 5.6 4 and 20. Always check the current price page.')
K.must('Caching and batch', 'Cache reads 0.1x input (0.05x on Opus 5.6 and Sonnet 5.6), 5 minute writes 1.25x, 1 hour writes 2x. Batch API 50% off. Put stable parts first.')
K.must('Routing and speed', 'Small models for easy steps, bigger for hard ones. Parallel tool calls, streaming and fewer steps cut waiting time. Check quality with evals.')
K.must('Budgets', 'Every run gets a step limit and a token or money budget, stops cleanly before passing it, and raises an alert.')

T = K.topic(
    slug='ag-cost', topic='ag-cost', step=(2, 'Running agents in production', 'ag-e2', 'Tracing, security, cost and speed, and your career in agent engineering.', 'Evaluation and production'),
    title='Cost and latency', short='Cost and latency', badge='2.3', minutes=35,
    lead='Work out what an agent run really costs as context grows, read model prices, cut cost and time with prompt caching, model routing, the Batch API, parallel tool calls and fewer steps, and stop runaway agents with budgets.',
    desc='cost, latency, tokens, pricing, per million tokens, Claude Haiku 5.5, Sonnet 5.6, Opus 5.6, prompt caching, cache read, cache write, Batch API, model routing, parallel tool calls, streaming, budget, step limit, runaway agent, TypeScript',
    summary='Where an agent’s money and time go, and how to cut both safely.',
    keywords=['cost', 'latency', 'prompt caching', 'budgets'],
    recap='<p>Measure tokens and time per run, cache the repeated start, route easy steps to small models, batch what can wait, and cap every run’s budget.</p>',
    added='2026-12-12')
