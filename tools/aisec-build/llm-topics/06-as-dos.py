# LLM and agent security 2.3: unbounded consumption. Checked against the OWASP Top 10 for LLM Applications 2025
# (LLM10 Unbounded Consumption: denial of service, denial of wallet, model extraction through the API), Sysdig's
# "LLMjacking" report (May 2024: stolen cloud credentials used to run hosted models, with potential costs of over 46,000
# US dollars a day for the victim), the token bucket algorithm as described in networking texts and cloud API gateway
# documentation, and provider documentation on max_tokens, rate limits and spend limits. Defence only.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect

chapter('as-dos')
K = Kit()

K.code('bucket', r'''
# Token bucket rate limiting: each user has a bucket that refills at a steady rate. A request needs a token.
class Bucket:
    def __init__(self, size, refill_per_sec):
        self.size, self.rate, self.tokens, self.t = size, refill_per_sec, size, 0.0

    def allow(self, now):
        self.tokens = min(self.size, self.tokens + (now - self.t) * self.rate)
        self.t = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

b = Bucket(size=5, refill_per_sec=1)
times = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 2.0, 2.1, 2.2]
print([("ok" if b.allow(t) else "429") for t in times])
''')

K.code('cost', r'''
# What one abusive user could cost you per day, with and without caps (example prices)
price_in, price_out = 3 / 1e6, 15 / 1e6            # dollars per token

def daily_cost(requests, tokens_in, tokens_out):
    return requests * (tokens_in * price_in + tokens_out * price_out)

no_caps = daily_cost(requests=50_000, tokens_in=100_000, tokens_out=8_000)
with_caps = daily_cost(requests=500, tokens_in=8_000, tokens_out=1_000)
print(f"no caps:   ${no_caps:,.0f} per day")
print(f"with caps: ${with_caps:,.2f} per day")
''')

K.code('guard', r'''
# Cheap checks before an expensive model call: length cap, per user quota, and a global budget switch
MAX_INPUT_CHARS = 20_000
DAILY_TOKENS = 200_000
used = {"asha": 195_000, "ravi": 10_000}
global_spend, global_budget = 940.0, 1000.0

def admit(user, text, est_tokens):
    if len(text) > MAX_INPUT_CHARS:
        return "reject: input too long"
    if used.get(user, 0) + est_tokens > DAILY_TOKENS:
        return "reject: daily quota reached"
    if global_spend >= global_budget * 0.9:
        return "admit, but alert: 90 percent of the budget used"
    return "admit"

print(admit("ravi", "hello", 2_000))
print(admit("asha", "hello", 8_000))
print(admit("ravi", "x" * 50_000, 2_000))
''')

K.lesson('what', 'Unbounded consumption: when use becomes abuse', f'''
{talk('Every call to a large model costs money and computing time. If an app has no limits, one user or one script can send huge prompts, ask for huge answers, or send thousands of requests, and make the service slow for everyone or run up an enormous bill. That is sometimes called denial of wallet. OWASP lists this as LLM10, unbounded consumption, in 2025. It also covers using an API to copy a model by asking it millions of questions, and attackers stealing cloud keys to run models on someone else’s bill, which Sysdig called LLMjacking in May 2024, with possible costs of over 46,000 dollars a day for the victim.')}
{wwh('Unbounded consumption is when requests use more compute, tokens or money than the service can afford, by accident or on purpose.',
     'It causes outages, huge bills, and can help copy a model through mass querying.',
     'Rate limits, quotas, length and output caps, timeouts, spend alerts and hard budgets, key protection and monitoring.')}
{risk('Without limits, one account can make the service unavailable for everyone, run up a bill large enough to hurt the business, or extract enough answers to copy the model.')}
{scene('an all you can eat buffet', '<p>A buffet works because most people eat a normal amount. If one person carries away trays of food for a whole party, the restaurant runs out and loses money. So restaurants set rules: one plate at a time, no takeaway. AI services need the same kind of rules.</p>')}
''', kw=['unbounded consumption', 'LLM10', 'denial of service', 'denial of wallet', 'LLMjacking', 'model extraction', 'cost abuse'])

K.lesson('limits', 'Rate limits with a token bucket', f'''
{talk('The most common rate limit is the token bucket. Each user has a bucket that holds a few tokens and refills at a steady rate, such as one per second. Each request takes one token. If the bucket is empty, the request is refused with the HTTP status 429, Too Many Requests. This lets people make short bursts, which feels natural, but stops a steady flood. For LLMs, apply limits to model tokens too, not just to request counts, because one request can be a hundred times bigger than another.')}
{fx('Token bucket refill', 'tokens = min(size, tokens + elapsed &times; rate)', 'Then a request is allowed if tokens is at least 1, and one token is taken.', key=True)}
{viz('asbucket')}
{run('bucket')}
''', kw=['rate limit', 'token bucket', 'HTTP 429', 'burst', 'refill rate', 'requests per minute', 'tokens per minute'])

K.lesson('caps', 'Caps, quotas and budgets', f'''
{talk('Rate limits control speed. Caps control size. Set a maximum input length and reject or trim anything larger. Always set the maximum output tokens on every model call. Set timeouts so a stuck request does not hold resources forever. Give each user or customer a daily token quota. Set spend alerts at, say, 50, 80 and 90 percent of the monthly budget, and a hard stop for non critical features at 100 percent. For agents, cap the number of steps per run, as you saw in the last chapter. Cheap checks should run before the expensive model call, not after.')}
{run('guard')}
{run('cost')}
{controls([
    ['Input length cap', 'Rejects or trims huge prompts', 'API gateway'],
    ['max_tokens on every call', 'Stops huge answers', 'Model client'],
    ['Timeouts', 'Frees stuck requests', 'Gateway and client'],
    ['Per user quota', 'Limits daily tokens per account', 'Usage service'],
    ['Spend alerts and hard budgets', 'Warns, then stops non critical use', 'Billing'],
    ['Caching', 'Repeated questions cost nothing extra', 'App layer']])}
''', kw=['max_tokens', 'input cap', 'timeout', 'quota', 'budget alert', 'hard limit', 'caching'])

K.lesson('keys', 'Protect the keys, watch the bill', f'''
{talk('LLMjacking works because cloud and API keys leak: in code pushed to public repositories, in logs, or from compromised servers. Store keys in a secret manager, give each app its own key with the smallest permissions, rotate keys regularly, and turn on secret scanning in your code repositories. Watch usage per key and per model. Alerts should fire when a key that normally makes 100 calls an hour suddenly makes 10,000, when a model you never use is called, or when calls come from an unusual region.')}
{detect([
    ['Usage per key jumps tenfold', 'Usage dashboard', 'Rotate the key, investigate'],
    ['Calls to a model you never use', 'Cloud billing by model', 'Disable unused models, check for stolen keys'],
    ['Many max length requests from one account', 'Gateway logs', 'Lower that account’s quota'],
    ['Systematic varied questions at scale', 'Query pattern analysis', 'Possible model extraction, throttle and review'],
    ['Spend at 90 percent of budget mid month', 'Billing alert', 'Find the cause before the hard stop']])}
{see('ai-security', 'as-extract', 'Model extraction and IP protection', 'Copying a model through its API is covered in the Securing ML models section.')}
''', kw=['API keys', 'secret manager', 'key rotation', 'secret scanning', 'usage monitoring', 'LLMjacking', 'anomaly'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that AI calls cost money and need limits. A student builds token buckets, caps and quotas. A professional sets budgets and alerts per key and model, and spots extraction patterns. An expert designs fair sharing for multi tenant platforms and capacity planning.')}
{ladder(
    '<p>Every question to an AI costs something, so set fair limits.</p>',
    '<p>Token bucket rate limits, max_tokens, input caps, quotas.</p>',
    '<p>Budgets and alerts per key and model, secret management, extraction detection.</p>',
    '<p>Fair scheduling across tenants, adaptive limits, capacity and cost engineering.</p>')}
{grow('Know that use costs money.', 'Set limits and alerts.', 'Engineer fair, resilient platforms.')}
{deep('fair share across customers', '<p>In a shared service, one big customer must not starve the others. Weighted fair queuing gives each tenant a share of capacity, and adaptive limits lower a tenant’s rate when the system is busy. This is the same idea networks use to share bandwidth.</p>')}
''', kw=['beginner', 'expert', 'fair queuing'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>LLM10</b>: denial of service, denial of wallet, extraction by mass querying, LLMjacking (Sysdig 2024).',
    '<b>Token bucket</b>: size plus refill rate, 429 when empty. Limit tokens, not just requests.',
    '<b>Caps</b>: input length, max_tokens, timeouts, quotas, agent step limits, caching.',
    '<b>Budgets</b>: alerts at 50, 80 and 90 percent, hard stop for non critical use.',
    '<b>Keys</b>: secret manager, per app keys, rotation, secret scanning, usage anomaly alerts.'],
    'Securing ML models 1.1: adversarial examples and robustness.')}
{files('Two tasks: simulate a token bucket and estimate daily cost.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'LLM10 in the OWASP 2025 list is', ['Prompt injection', 'Unbounded consumption', 'Misinformation', 'Supply chain'], 1, 'Using too much.', 'Covers cost and availability.')
K.quiz('e', 'Denial of wallet means', ['Losing a wallet', 'Running up huge costs for the service owner', 'A payment bug', 'A refund'], 1, 'Cost attack.', 'Limits and budgets defend it.')
K.quiz('e', 'Which HTTP status means too many requests?', ['200', '429', '404', '500'], 1, 'Four two nine.', 'Rate limiters return it.')
K.quiz('m', 'In a token bucket, what happens when the bucket is empty?', ['The request is free', 'The request is refused until tokens refill', 'The bucket breaks', 'The user is banned'], 1, 'Wait for refill.', 'Bursts are fine, floods are not.')
K.quiz('m', 'Why limit model tokens, not just requests?', ['Tokens are free', 'One request can be a hundred times bigger than another', 'Requests are free', 'For colours'], 1, 'Size varies.', 'Tokens track real cost.')
K.quiz('m', 'LLMjacking (2024) is', ['A new model', 'Using stolen cloud keys to run models on the victim’s bill', 'A dance', 'A cache'], 1, 'Stolen keys.', 'Sysdig named it.')
K.quiz('m', 'Cheap checks should run', ['After the model call', 'Before the expensive model call', 'Never', 'Once a year'], 1, 'Save cost.', 'Length and quota first.')
K.quiz('h', 'A key that normally makes 100 calls an hour makes 10,000. First action?', ['Ignore it', 'Rotate the key and investigate', 'Raise the limit', 'Delete the app'], 1, 'Likely stolen.', 'Then find how it leaked.')
K.quiz('h', 'Mass varied questions from one account may signal', ['Happy users', 'Model extraction', 'A cache hit', 'Low cost'], 1, 'Copying.', 'Throttle and review.')
K.quiz('h', 'Caching repeated questions helps', ['Only speed', 'Both cost and availability', 'Nothing', 'Only privacy'], 1, 'Fewer model calls.', 'Keep caches per tenant.')
K.quiz('x', 'Interview: your monthly AI bill doubled overnight. Walk through your response.', ['Pay it', 'Check spend by key, model and account, find the spike, rotate any suspicious keys, apply quotas and max_tokens, block the abusive account, add budget alerts and a hard stop, and look for how a key leaked', 'Turn off logging', 'Buy more credits'], 1, 'Find, contain, prevent.', 'Treat it as a security incident.')

K.calc('e', 'A bucket holds 5 tokens and refills 1 per second. A user sends 8 requests at once. How many get 429?', '3', 'Only 5 tokens.', ['5 allowed.', '8 - 5.', eq('3 refused')], check=3)
K.calc('e', 'After waiting 2 seconds, how many tokens are back (the bucket was empty)?', '2', 'Rate times time.', ['1 per second.', '&times; 2 seconds.', eq('2')], check=2)
K.calc('m', 'A request uses 100,000 input tokens at 3 dollars per million. Input cost in dollars?', '0.3', 'Tokens times price.', ['100,000 = 0.1 million.', '0.1 &times; 3.', eq('0.30')], check=0.3)
K.calc('m', '50,000 such requests a day. Input cost per day in dollars?', '15000', 'Multiply.', ['0.30 &times; 50,000.', '= 15,000.', eq('15,000 dollars')], check=15000)
K.calc('h', 'A 200,000 token daily quota at 3 dollars per million input. Max input cost per user per day?', '0.6', 'Tokens times price.', ['0.2 million.', '&times; 3.', eq('0.60 dollars')], check=0.6)
K.calc('h', 'Budget 1,000. Alerts at 50, 80 and 90 percent. At what spend does the last alert fire?', '900', '90 percent of 1,000.', ['0.9.', '&times; 1,000.', eq('900')], check=900)

K.assign('bucket', 'e', 'Simulate a token bucket',
         '<p>Write <code>bucket(times, size, rate)</code>. The bucket starts full at time 0. For each request time in order, refill by elapsed time times rate (never above size). If at least 1 token, take one and record "ok", else record "429". Return the list.</p>',
         '''
def bucket(times, size, rate):
    # your code here
    pass
''', [('bucket([0, 0, 0], 2, 1)', ['ok', 'ok', '429']), ('bucket([0, 0, 1], 2, 1)', ['ok', 'ok', 'ok']), ('bucket([], 1, 1)', [])],
         '''
def bucket(times, size, rate):
    tokens, last, out = size, 0.0, []
    for t in times:
        tokens = min(size, tokens + (t - last) * rate)
        last = t
        if tokens >= 1:
            tokens -= 1
            out.append("ok")
        else:
            out.append("429")
    return out
''', 'Refill, then try to take one token.', '<p>API gateways use this exact algorithm.</p>')
K.assign('cost', 'm', 'Estimate daily cost',
         '<p>Write <code>daily(requests, tin, tout, pin, pout)</code>. pin and pout are dollars per million tokens. Return the daily cost rounded to 2 decimals.</p>',
         '''
def daily(requests, tin, tout, pin, pout):
    # your code here
    pass
''', [('daily(500, 8000, 1000, 3, 15)', 19.5), ('daily(0, 1, 1, 1, 1)', 0.0), ('daily(1, 1000000, 0, 3, 15)', 3.0)],
         '''
def daily(requests, tin, tout, pin, pout):
    return round(requests * (tin * pin + tout * pout) / 1e6, 2)
''', 'Divide by a million at the end.', '<p>Cost models drive quota and budget choices.</p>')

K.must('LLM10', 'Unbounded consumption: denial of service, denial of wallet, extraction by mass querying, LLMjacking with stolen keys (Sysdig, May 2024).')
K.must('Token bucket', 'tokens = min(size, tokens + elapsed &times; rate). Allow if at least 1. Otherwise HTTP 429. Limit tokens as well as requests.')
K.must('Caps', 'Input length cap, max_tokens on every call, timeouts, per user quotas, agent step limits, caching, cheap checks first.')
K.must('Budgets', 'Alerts at 50, 80, 90 percent, hard stop for non critical features, spend tracked per key and model.')
K.must('Keys', 'Secret manager, one key per app with least privilege, rotation, repository secret scanning, usage anomaly alerts.')

T = K.topic(
    slug='as-dos', topic='as-dos', step=(2, 'Outputs, agents and cost', 'as-l2', 'Safe outputs and retrieval, agents with tools, and runaway cost.', 'LLM and agent security'),
    title='Unbounded consumption: rate limits, quotas and budgets', short='Runaway cost', badge='2.3', minutes=45,
    lead='How unlimited use turns into outages, huge bills and model copying, token bucket rate limits, caps, quotas and budgets, and protecting API keys from LLMjacking.',
    desc='unbounded consumption, LLM10, denial of service, denial of wallet, LLMjacking, rate limiting, token bucket, HTTP 429, max_tokens, quota, budget alerts, API key security, secret scanning, model extraction',
    summary='Stop runaway AI costs and outages with rate limits, caps, quotas, budgets and key protection.',
    keywords=['unbounded consumption', 'rate limit', 'token bucket', 'denial of wallet', 'LLMjacking'],
    recap='<p>Every model call costs something. Limit how fast, how big and how much, protect the keys, and alert before the budget runs out.</p>',
    added='2026-12-03')
