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
<h3>The guest with the lunch boxes</h3>
<p>At the all you can eat buffet somebody comes in with twelve lunch boxes. They have paid for one person. They do not break any law, they do not hit anybody, and after half an hour there is nothing left for the others. The landlord has made a loss.</p>
{scene('an all you can eat buffet', '<p>A buffet works because most people eat a normal amount. If one person carries away trays of food for a whole party, the restaurant runs out and loses money. So restaurants set rules: one plate at a time, no takeaway. AI services need the same kind of rules.</p>')}
<p>With an ordinary website an additional visitor costs almost nothing. With a language model every word costs money and computing time. A short question may cost a hundredth of a cent. A huge one with a long answer costs forty cents or more. If nobody sets a limit, the difference between a friendly user and a ruinous one is a factor of several thousand.</p>
<p>There are three kinds of people who exploit this. The first do not mean any harm: a program with a mistake in it that sends the same request again and again in a loop. The second want to do you harm, by making the service slow or driving up the bill. In English this is called denial of wallet, an attack on the purse. The third want something: they ask systematically in order to copy the model, or they have stolen your key and let their own customers compute at your expense.</p>
{wwh('Unbounded consumption is when requests use more compute, tokens or money than the service can afford, by accident or on purpose.',
     'It causes outages, huge bills, and can help copy a model through mass querying.',
     'Rate limits, quotas, length and output caps, timeouts, spend alerts and hard budgets, key protection and monitoring.')}
<p>The security company Sysdig described the last kind in May 2024 and called it LLMjacking. According to its calculation such a theft can cost the victim more than 46,000 dollars a day. Usually it is only noticed when the bill arrives.</p>
{risk('Without limits, one account can make the service unavailable for everyone, run up a bill large enough to hurt the business, or extract enough answers to copy the model.')}
''', kw=['unbounded consumption', 'LLM10', 'denial of service', 'denial of wallet', 'LLMjacking', 'model extraction', 'cost abuse'])

K.lesson('limits', 'Rate limits with a token bucket', f'''
<h3>The jar with the sweets</h3>
<p>A grandmother has a jar with sweets. There are at most four in it. Every two minutes she puts one in, but never more than four. A child who comes by now and then always gets one. A child who comes four times in a row also gets four. On the fifth time the jar is empty, and it has to wait.</p>
<p>This is the token bucket, the most widespread way of limiting. It has two numbers: how large the jar is, and how fast it is refilled. The size decides how much may be done at one go. The speed decides how much is possible in the long run.</p>
{fx('Token bucket refill', 'tokens = min(size, tokens + elapsed &times; rate)', 'Then a request is allowed if tokens is at least 1, and one token is taken.', key=True)}
<p>The formula says: what is in it now is what was in it before, plus the time that has passed multiplied by the speed, but never more than the jar holds. If there is at least 1 in it, the request may pass, and one is taken out.</p>
{viz('asbucket')}
<p>Let us work through the animation. The jar holds 4 and is refilled with 0.5 per second. At 0.0 seconds the first request comes: 3 are left. At 0.2 seconds 0.2 × 0.5 = 0.1 has been added, so 3.1, minus one is 2.1. In this way it goes down quickly: 1.2, then 0.3. At 0.8 seconds there is 0.4 in it. That is less than 1, so the answer is &ldquo;429&rdquo;, the number with which web servers say &ldquo;Too Many Requests&rdquo;. Then the user waits. At 6.0 seconds there is enough in it again.</p>
<p>In the end 7 were allowed and 3 refused. Nobody was locked out for long, and nobody had to notice anything if they behaved like a human being. Choose &ldquo;A script flooding requests&rdquo; and watch how almost everything is turned away. Then &ldquo;A normal user&rdquo;: not a single refusal. This is the aim of a good limit. Ordinary people never learn that it exists.</p>
{run('bucket')}
<p>The program has a jar of 5 with a speed of 1. Ten requests, and in the output there are first five times &ldquo;ok&rdquo;, then twice &ldquo;429&rdquo;. Check the seventh at 0.6 seconds: 5 have been taken, 0.6 have been added, and that is less than 1. At 2.0 seconds a little more than 2 are there again, hence two times &ldquo;ok&rdquo;, and then it is over once more.</p>
<h3>Counting the right thing</h3>
<p>Now comes a trap. If you count requests, then &ldquo;Hello&rdquo; counts as much as a text of 300 pages. Somebody who wants to do you harm sends few and huge ones. So count what costs you something: the tokens, meaning the pieces of words. &ldquo;At most 20 requests per minute and at most 40,000 tokens per minute&rdquo; is a sensible pair. Whichever is reached first applies.</p>
<p>And for whom do you count? For each signed-in account is best. By internet address is difficult, since an entire school can have the same one. Whoever is not signed in gets a small jar.</p>
<h3>Choosing the numbers</h3>
<p>Where do you get the two numbers for the jar from? Not from your feelings. Look at a normal week and count.</p>
<p>Suppose that you have 2,000 users. Half of them ask at most 6 questions in an hour. 95 out of 100 ask at most 18. The most diligent one, a real person who translates for a living, came to 55. Then a script turned up with 4,000.</p>
<p>Now you can see where the limit belongs: above the diligent person and far below the script. For example a jar of 20 for a short burst, and refilled so that about 80 an hour are possible in the long run. That is 80 ÷ 3,600 = 0.022 per second. The translator does not notice anything. The script gets about 100 through in the first hour instead of 4,000.</p>
<p>Then run the limit for a week without it really refusing anybody. It only writes down whom it would have turned away. If there are 3 names on the list and all of them are scripts, switch it on. If there are 60 honest people on it, you have saved yourself 60 angry e-mails.</p>
<p>And say it in a friendly way. &ldquo;Too many requests&rdquo; makes people helpless. &ldquo;You can continue in 40 seconds&rdquo; gives them something they can do. There is even a field for this in the answer to a program, Retry-After. A well-behaved program reads it and waits. A badly behaved one tries again at once, and so you recognise it even better.</p>
''', kw=['rate limit', 'token bucket', 'HTTP 429', 'burst', 'refill rate', 'requests per minute', 'tokens per minute'])

K.lesson('caps', 'Caps, quotas and budgets', f'''
<h3>The size of the suitcase</h3>
<p>At the airport there are two rules. One says how many pieces of luggage. The other says how heavy each may be. So far we have only had the first.</p>
{run('guard')}
<p>The program checks before each expensive call, and the order is well considered: from cheap to expensive. Is the text too long? With 50,000 characters it is, refused. Has this person used up their share for the day? Asha has 195,000, wants 8,000 more, and that would be 203,000 with a limit of 200,000: refused. Is the budget for the month almost gone? Then the request gets through, but somebody receives a message.</p>
<p>Notice that Ravi, with 10,000, only gets &ldquo;admit, but alert&rdquo;. It is not his fault that the budget is at 94 per cent. Personal limits and the limit for the entire house are two different things, and you need both.</p>
{run('cost')}
<p>And here you can see what it is about. Let us calculate it. One request with 100,000 tokens in and 8,000 out: 100,000 × 3 ÷ 1,000,000 = 0.30 dollars, plus 8,000 × 15 ÷ 1,000,000 = 0.12, together 0.42. Times 50,000 requests a day is 21,000 dollars. From a single user.</p>
<p>With limits: 8,000 in and 1,000 out are 0.024 + 0.015 = 0.039. Times 500 is 19.50. So the same person, with the same bad intention, costs you a thousand times less. Not a single line of artificial intelligence was needed for this. Three numbers in a settings file were enough.</p>
{controls([
    ['Input length cap', 'Rejects or trims huge prompts', 'API gateway'],
    ['max_tokens on every call', 'Stops huge answers', 'Model client'],
    ['Timeouts', 'Frees stuck requests', 'Gateway and client'],
    ['Per user quota', 'Limits daily tokens per account', 'Usage service'],
    ['Spend alerts and hard budgets', 'Warns, then stops non critical use', 'Billing'],
    ['Caching', 'Repeated questions cost nothing extra', 'App layer']])}
<h3>What people forget</h3>
<p>The length of the answer. Many limit the input and leave the output open. But output tokens usually cost several times as much as input tokens, in our example five times. &ldquo;Count from one to a million&rdquo; is a very short question. So give a maximum length with every call.</p>
<p>Repeating. If a request fails, many programs try again automatically. Three attempts at three levels one below the other make 3 × 3 × 3 = 27 calls out of one. Decide on one single place where repeating is allowed.</p>
<p>And the hard end. What happens at 100 per cent of the budget? If everything is switched off, then an attacker has reached their aim: the service is down. It is better to go down in steps. First the expensive extras go off, then a smaller model takes over, and signed-in customers keep going longest.</p>
<h3>The agent that talks to itself</h3>
<p>With agents there is an additional way of becoming expensive, without any wicked person. An agent works in rounds: think, call a tool, read the result, think again. In each round it reads everything again that has happened so far.</p>
<p>Let us calculate. In the first round it reads 2,000 tokens. Each round adds 1,500. In round 10 it reads 2,000 + 9 × 1,500 = 15,500. Over ten rounds the total is 20,000 + 1,500 × 45 = 87,500 tokens. In round 40 a single step costs 60,500, and everything together comes to 80,000 + 1,500 × 780 = 1,250,000. So four times as many rounds cost about fourteen times as much. The bill does not grow evenly, it curves upwards.</p>
<p>And an agent that is stuck does not notice it. It calls the same search with the same words, gets the same empty result and tries again. Three simple limits help: at most 15 rounds, a budget for each task, and a stop if the same call comes for the third time with the same content. After this the agent has to say, &ldquo;I am not getting any further,&rdquo; and hand over to a human being. That is not a failure. It is precisely what a good employee would do as well.</p>
''', kw=['max_tokens', 'input cap', 'timeout', 'quota', 'budget alert', 'hard limit', 'caching'])

K.lesson('keys', 'Protect the keys, watch the bill', f'''
<h3>Somebody is driving with your fuel card</h3>
<p>A company gives its drivers a card for filling up. One day it lies on the ground in a car park. The finder does not break anything open. They fill up, day after day, and pass the card on to friends. In the company it is noticed at the end of the month.</p>
<p>An API key is this card. Whoever has it computes at your expense. And it gets lost easily: somebody writes it into the code to try something out quickly and uploads it to a public place. There are programs that search such places all day long. It often takes only minutes.</p>
<p>Four habits protect you. Keys lie in a vault and never in the code. Every application has its own, so that you can block one without all of them standing still. Every key may only do what is necessary, and it has a limit of its own. And it is changed regularly, so that a lost one becomes worthless at some point.</p>
{detect([
    ['Usage per key jumps tenfold', 'Usage dashboard', 'Rotate the key, investigate'],
    ['Calls to a model you never use', 'Cloud billing by model', 'Disable unused models, check for stolen keys'],
    ['Many max length requests from one account', 'Gateway logs', 'Lower that account’s quota'],
    ['Systematic varied questions at scale', 'Query pattern analysis', 'Possible model extraction, throttle and review'],
    ['Spend at 90 percent of budget mid month', 'Billing alert', 'Find the cause before the hard stop']])}
<h3>The first hour after a theft</h3>
<p>It is 14:00, and the display shows ten times as much consumption as usual. What do you do?</p>
<p>First: block the key. Not &ldquo;have a look first&rdquo;. A wrongly blocked key costs you ten minutes of annoyance, and a stolen one costs thousands each hour. Second: issue a new one and start your application with it. Since you have a separate one for each application, only one is affected. Third: look at which models were called and from where. Fourth: search for the place where it got out, or else the new one will be gone tomorrow as well. Fifth: write to the provider. With an honest report and quick action some are accommodating about the bill.</p>
<p>In order for this to work at 14:00, somebody has to receive the alarm. A budget alarm that goes to the mailbox of a former employee is one of the most frequent findings of all.</p>
{see('ai-security', 'as-extract', 'Model extraction and IP protection', 'Copying a model through its API is covered in the Securing ML models section.')}
''', kw=['API keys', 'secret manager', 'key rotation', 'secret scanning', 'usage monitoring', 'LLMjacking', 'anomaly'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Every question to an AI costs something, so set fair limits.</p>',
    '<p>Token bucket rate limits, max_tokens, input caps, quotas.</p>',
    '<p>Budgets and alerts per key and model, secret management, extraction detection.</p>',
    '<p>Fair scheduling across tenants, adaptive limits, capacity and cost engineering.</p>')}
{grow('Know that use costs money.', 'Set limits and alerts.', 'Engineer fair, resilient platforms.')}
{deep('fair share across customers', '<p>In a shared service, one big customer must not starve the others. Weighted fair queuing gives each tenant a share of capacity, and adaptive limits lower a tenant’s rate when the system is busy. This is the same idea networks use to share bandwidth.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We are too small for anybody to attack us.&rdquo; Nobody has to choose you. The programs that look for keys do not know how large you are. And the most frequent cause of a huge bill is not an attacker at all but a loop in one&rsquo;s own code on a Friday evening. A limit protects you from strangers and from yourself.</p>
''', kw=['beginner', 'expert', 'fair queuing'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look up three numbers for your own project: the maximum length of an answer, the daily limit for each user, and the address to which the budget alarm goes. If you cannot find one of them, then it is probably not set. That can be put right in five minutes.</p>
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
