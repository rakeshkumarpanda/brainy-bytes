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
{talk('A chat is one model call. An agent is a loop of many calls, and each call sends the whole conversation again: instructions, tool definitions, every tool result so far. So input tokens grow with every step, and cost grows faster than the number of steps. Anthropic reported agents using about 4 times the tokens of a chat, and multi agent systems about 15 times. Speed follows the same pattern: more steps, more waiting. Play the animation and switch on the savings one by one.')}
{wwh('Understanding and reducing the money and time each agent run takes.',
     'Costs and delays grow with every step and every token. At thousands of runs a day, small savings add up to a lot.',
     'Measure tokens and time per run, cache the repeated parts, use smaller models for easy steps, batch work that can wait, cap budgets, and cut needless steps.')}
{scene('the taxi meter', '<p>A taxi meter runs for every kilometre and every minute stuck in traffic. A driver who takes a longer road, or keeps going back to the same place, costs you more for the same trip. An agent’s token meter works the same way: every extra step and every repeated page costs money and time.</p>')}
{viz('agcost')}
''', kw=['cost', 'tokens', 'latency', 'agent loop', 'context growth'])

K.lesson('prices', 'How model pricing works', f'''
{talk('Model providers charge per million tokens, with separate prices for input and output. Output usually costs about five times input. Bigger models cost more. On Anthropic’s price list in December 2026, Claude Haiku 5.5 cost 10 cents per million input tokens for normal prompts, Sonnet 5.5 cost 2 dollars and Opus 5.5 cost 4 dollars. Agents are input heavy, because the history is resent at every step, so the input price and caching matter most.')}
{table(['Model (Dec 2026)', 'Input per million', 'Output per million'], [
    ['Claude Haiku 5.5 (prompts up to 100k tokens)', '0.10 dollars', '0.50 dollars'],
    ['Claude Sonnet 5.5', '2 dollars', '10 dollars'],
    ['Claude Opus 5.5', '4 dollars', '20 dollars']])}
{table(['Discount', 'How much', 'When to use'], [
    ['Prompt caching, read', '0.1 times input (0.05 on Opus 5.5 and Sonnet 5.5)', 'The same start of the prompt is sent again and again'],
    ['Prompt caching, write', '1.25 times input for 5 minutes, 2 times for 1 hour', 'Paid once when the cache is filled'],
    ['Batch API', '50 percent off input and output', 'Work that can wait, such as overnight evals']])}
{note('Prices change often. Always check the provider’s current price page before planning a budget.', 'tip')}
''', kw=['pricing', 'per million tokens', 'input', 'output', 'prompt caching', 'batch API'])

K.lesson('caching', 'Prompt caching for agents', f'''
{talk('In an agent loop, almost all of each request is the same as the last one: the system prompt, the tools and the earlier history. Prompt caching lets the provider remember that repeated start, so later calls pay only a small fraction for it and also start answering sooner. You pay a little extra the first time the cache is written. For long agent runs, caching often cuts the input bill by more than half. Keep the stable parts first and the changing parts last, so the cached prefix stays the same.')}
{run('runcost')}
''', kw=['prompt caching', 'cache read', 'cache write', 'prefix', 'cost per run'])

K.lesson('route', 'Right sized models and fewer steps', f'''
{talk('Not every step needs the biggest model. Classifying a request, checking a format or extracting a field can go to a small fast model, while planning and writing go to a stronger one. This is model routing. The other big saving is fewer steps: better tool descriptions, tools that return exactly what is needed, and parallel tool calls instead of one at a time. Anthropic’s research system cut research time by up to 90 percent with parallel workers and parallel tool calls.')}
{run('routing')}
{table(['To save', 'Try', 'Watch out for'], [
    ['Money', 'Caching, small models for easy steps, batch for waiting work', 'Quality drops on hard steps, check with evals'],
    ['Time', 'Parallel tool calls, streaming replies, fewer steps, caching', 'Parallel calls can raise cost'],
    ['Both', 'Shorter tool results, trimmed history, clearer tools', 'Dropping facts the agent needs']])}
{see('agents', 'ag-context', 'Agent design: context engineering', 'Trimming and compacting context saves tokens on every step.')}
''', kw=['model routing', 'small models', 'parallel tool calls', 'streaming', 'fewer steps'])

K.lesson('budget', 'Budgets and runaway agents', f'''
{talk('Sometimes an agent gets stuck, repeating the same search or bouncing between tools. Without a limit it can burn through a day’s budget in minutes. Every agent loop needs a step limit and a token or money budget per run, and the system should stop cleanly when either is reached, tell the user, and log it for review. The TypeScript program stops a runaway loop before it passes its budget.')}
{tsrun('budgetguard', TS_BUDGET, {2: 'Two limits: total tokens and number of steps.', 7: 'Stop when the step limit is reached.', 8: 'Stop before a step that would break the budget, not after.', 15: 'A runaway agent whose context grows forever.'})}
{steps('Cost and speed routine', [
    'Record tokens, cost and time for every run in your traces.',
    'Turn on prompt caching and keep the stable prompt parts first.',
    'Route easy steps to a smaller model, and check quality with evals.',
    'Send work that can wait through the Batch API.',
    'Set step and budget limits, and alert on runs that hit them.'])}
''', kw=['budget', 'step limit', 'runaway', 'loop guard'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows agents cost more than chats because of many calls. A student can work out the cost of a run with growing context. A professional uses caching, routing, batching and budgets, and checks quality does not drop. An expert designs agents that need fewer steps in the first place, and plans costs at scale.')}
{ladder(
    '<p>Agents cost more because they make many calls.</p>',
    '<p>Work out the cost of a run with growing context.</p>',
    '<p>Caching, routing, batching, budgets, checked by evals.</p>',
    '<p>Designs that need fewer steps, cost plans at scale.</p>')}
{grow('Know where money goes.', 'Cut it safely.', 'Plan it at scale.')}
{lab('Price your agent', 'Run the agent from your lab five times and record input and output tokens for each step. Work out the cost per run with today’s prices, then again with caching and with a smaller model for easy steps. Estimate the monthly bill at 1,000 runs a day.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why costly</b>: many calls, and the history is resent each step. Agents about 4x a chat, teams about 15x.',
    '<b>Prices (Dec 2026)</b>: Haiku 5.5 0.10 and 0.50, Sonnet 5.5 2 and 10, Opus 5.5 4 and 20 dollars per million.',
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
K.must('Prices (Dec 2026)', 'Per million tokens: Haiku 5.5 0.10 in and 0.50 out, Sonnet 5.5 2 and 10, Opus 5.5 4 and 20. Always check the current price page.')
K.must('Caching and batch', 'Cache reads 0.1x input (0.05x on Opus 5.5 and Sonnet 5.5), 5 minute writes 1.25x, 1 hour writes 2x. Batch API 50% off. Put stable parts first.')
K.must('Routing and speed', 'Small models for easy steps, bigger for hard ones. Parallel tool calls, streaming and fewer steps cut waiting time. Check quality with evals.')
K.must('Budgets', 'Every run gets a step limit and a token or money budget, stops cleanly before passing it, and raises an alert.')

T = K.topic(
    slug='ag-cost', topic='ag-cost', step=(2, 'Running agents in production', 'ag-e2', 'Tracing, security, cost and speed, and your career in agent engineering.', 'Evaluation and production'),
    title='Cost and latency', short='Cost and latency', badge='2.3', minutes=35,
    lead='Work out what an agent run really costs as context grows, read model prices, cut cost and time with prompt caching, model routing, the Batch API, parallel tool calls and fewer steps, and stop runaway agents with budgets.',
    desc='cost, latency, tokens, pricing, per million tokens, Claude Haiku 5.5, Sonnet 5.5, Opus 5.5, prompt caching, cache read, cache write, Batch API, model routing, parallel tool calls, streaming, budget, step limit, runaway agent, TypeScript',
    summary='Where an agent’s money and time go, and how to cut both safely.',
    keywords=['cost', 'latency', 'prompt caching', 'budgets'],
    recap='<p>Measure tokens and time per run, cache the repeated start, route easy steps to small models, batch what can wait, and cap every run’s budget.</p>',
    added='2026-12-12')
