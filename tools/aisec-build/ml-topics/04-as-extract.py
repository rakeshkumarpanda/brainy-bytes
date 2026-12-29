# Securing ML models 2.1: model extraction and protecting model IP. Checked against Tramer et al. "Stealing Machine
# Learning Models via Prediction APIs" (USENIX Security 2016), Juuti et al. "PRADA" (2019, detecting extraction from
# query patterns), Jagielski et al. "High Accuracy and High Fidelity Extraction" (2020), Carlini et al. "Stealing Part
# of a Production Language Model" (2024), reports of the LLaMA weights leak (March 2023), OpenAI's statement in January
# 2025 that it had seen signs of distillation of its models by others, RAND's "Securing AI Model Weights" (2024, five
# security levels SL1 to SL5), Kirchenbauer et al. "A Watermark for Large Language Models" (2023), Adi et al. (2018,
# backdoor based model watermarks), the OWASP ML Top 10 (ML05 Model Theft) and the OWASP LLM Top 10 2025 (LLM10).
# Defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect

chapter('as-extract')
K = Kit()

K.code('rounding', r'''
# What each answer reveals: full probabilities, rounded scores, or just a label
import math

def model_prob(x):
    return 1 / (1 + math.exp(-(0.8 * x - 50)))    # a secret logistic model

x = 60
p = model_prob(x)
print("full probability:", p)
print("rounded to 1 decimal:", round(p, 1))
print("label only:", "approve" if p > 0.5 else "decline")
print("Two full probabilities are enough to solve for both secret numbers. A label gives far less away.")
''')

K.code('pattern', r'''
# Spot extraction from query patterns: many queries that crowd around one boundary look unlike normal users
def suspicious(queries, window=2.0, limit=6):
    queries = sorted(queries)
    best = 0
    for i, q in enumerate(queries):
        close = sum(1 for r in queries[i:] if r - q <= window)
        best = max(best, close)
    return best >= limit, best

normal_user = [12, 40, 55, 71, 88, 30, 64]
prober = [50, 75, 62.5, 68.75, 65.6, 64.1, 63.3, 63.7, 63.5, 63.6]
print("normal user:", suspicious(normal_user))
print("prober:     ", suspicious(prober))
''')

K.code('watermark', r'''
# A model watermark check (backdoor style): the owner trained the model to give secret answers on secret inputs.
# A copied model often keeps them, which helps prove the copy.
SECRET_KEYS = {"key-input-17": "class 3", "key-input-42": "class 1", "key-input-88": "class 7"}

def check_watermark(model_answer):
    hits = sum(model_answer(k) == v for k, v in SECRET_KEYS.items())
    return hits, len(SECRET_KEYS)

suspect_model = lambda k: {"key-input-17": "class 3", "key-input-42": "class 1", "key-input-88": "class 2"}.get(k)
innocent_model = lambda k: "class 0"
print("suspect matches:", check_watermark(suspect_model))
print("innocent matches:", check_watermark(innocent_model))
''')

K.lesson('what', 'What model extraction and theft are', f'''
<h3>The recipe of the bakery</h3>
<p>A bakery is famous for its bread. For thirty years the baker has worked on the recipe. A competitor has two ways of getting hold of it. They can break in at night and photograph the notebook. Or they can buy a loaf every day, taste it, try to bake it, compare, and after a few hundred loaves they have something that tastes nearly the same. In the second case nobody broke in. They were a good customer.</p>
<p>A trained model is such a recipe. The weights are the notebook. Every answer is a loaf.</p>
{wwh('Model extraction copies a model’s behaviour through its answers. Model theft takes the weight files directly.',
     'Models are valuable intellectual property, a copy can be studied offline to plan other attacks, and stolen frontier models could be misused.',
     'Reveal less per answer, limit and watch queries, protect weights like crown jewels, watermark and fingerprint models, and use contracts and law.')}
<p>The second way is called extraction. In 2016 researchers led by Florian Tramèr showed it with the services of large cloud providers. In some cases a few hundred to a few thousand questions were enough to obtain a nearly perfect copy. In 2024 another team even managed to read out one part of large language models that are in productive use, by way of the normal interface and for a manageable sum.</p>
<p>The first way happens too. In March 2023 the weights of LLaMA, which Meta had given only to selected researchers, turned up on the internet within about a week. Since then anybody could download them.</p>
{risk('A competitor can get your model’s abilities without paying for the work, an attacker can study a copy offline to find weaknesses, and stolen powerful models can be used without any of your safety controls.')}
<h3>Why the third point matters most</h3>
<p>You may be thinking: that is the problem of large companies. Look at the risk once more. Whoever has a copy at home can experiment with it as long as they like, without a limit and without you seeing anything. If they find an input that gets through, it very often works with your original too. So a stolen model is not only lost money. It is a training ground for the next attack.</p>
''', kw=['model extraction', 'model stealing', 'model theft', 'OWASP ML05', 'weights leak', 'LLaMA leak', 'intellectual property'])

K.lesson('how', 'How extraction works, in plain words', f'''
<h3>Higher or lower</h3>
<p>You know the game. Somebody thinks of a number from 1 to 100. You ask &ldquo;50?&rdquo; and hear &ldquo;higher&rdquo;. &ldquo;75?&rdquo; &ldquo;Lower.&rdquo; After seven questions you have it. Every answer cuts the remaining range in half.</p>
<p>A model that gives only &ldquo;approved&rdquo; or &ldquo;refused&rdquo; plays precisely this game. Suppose that a bank approves loans above a secret score. A stranger wants to know the limit.</p>
{viz('asextract')}
<p>Follow the animation. The first question is at 50: decline. So the limit is above it. 75: approve. Now it lies between 50 and 75. 62.5: decline. With each question the range is halved, from 100 to 50, 25, 12.5 and so on. After 10 questions it is only 0.10 wide. The owner had given away nothing but yes and no.</p>
<p>You can calculate how many questions are needed: 100 ÷ 2<sup>10</sup> = 0.098. For ten times the accuracy it takes only three or four more. This is why a limit on questions helps only against the impatient. Now switch &ldquo;What the API returns&rdquo; to full probability and play it again: two questions are enough. After that switch the monitoring on. The questions crowd together in one place, and somebody notices.</p>
{run('rounding')}
<p>The program shows how much a single answer gives away. <code>0.11920292202211755</code> has seventeen digits. For a simple model there is a fixed formula between the score and this number. Two such exact answers give two equations with two unknowns, and anybody can solve that with a pencil. If it is rounded to 0.1, the equation is no longer exact. If only &ldquo;decline&rdquo; remains, you are back with the game of guessing.</p>
<p>So ask yourself: who needs these seventeen digits? For a customer &ldquo;probably yes&rdquo; is enough. Precision that nobody needs is a present for the wrong person.</p>
<h3>With language models it is called distillation</h3>
<p>Nobody will guess a language model number by number, since it has billions of them. But one can let it write a hundred thousand answers and train a smaller one with them, until it talks in the same way. This is called distillation. Within a company it is a normal and useful technique for making a large model small. With somebody else&rsquo;s model most terms of use forbid it. In January 2025 OpenAI said that it had seen signs of this.</p>
''', kw=['equation solving', 'decision boundary', 'binary search', 'distillation', 'probabilities versus labels', 'surrogate model'])

K.lesson('api', 'Defend the API', f'''
<h3>The good customer who buys too much</h3>
<p>How does the baker recognise the competitor? Not by a single purchase. They buy one of every kind each day, at the same time, always asks about the flour, and never says that it tasted good.</p>
{run('pattern')}
<p>The program works in this way. It looks at how many questions of one account lie right on the border. With the normal user it is 1, with the prober 6. Ordinary people ask about their own case, and most cases are clear. Whoever is trying to find the border must ask at the border. They cannot do it otherwise. This makes them visible, no matter how friendly they are.</p>
<p>It is a nice example of good defence: you are looking for something that the attacker cannot avoid. They can change the name, the address and the time of day. They cannot find the border without going there.</p>
{controls([
    ['Coarse outputs', 'Labels or rounded scores only', 'Serving API'],
    ['Rate limits and quotas', 'Caps queries per account and organisation', 'Gateway'],
    ['Verified accounts', 'Harder to spread queries over fake accounts', 'Sign up flow'],
    ['Query pattern detection', 'Flags boundary crowding and sweeps', 'Monitoring'],
    ['Terms of use', 'Forbid training competing models on outputs', 'Legal']])}
<h3>Balancing it with the honest ones</h3>
<p>Every one of these measures also affects ordinary customers. A large hospital asks 40,000 questions a day, quite legitimately. A researcher tests systematically and has announced it. If you throw them out automatically, you lose good customers.</p>
<p>So proceed in steps. First slow down: the answers come more slowly, which hardly bothers an honest person. Then ask: &ldquo;We see unusual use, could you tell us what for?&rdquo; Only then block. And give different limits to different people. A new free account gets 100 questions a day. A customer with a contract and a name gets as many as were agreed.</p>
<h3>An example with numbers</h3>
<p>A company offers a model that estimates the value of used cars. It has 3,000 customers. An ordinary dealer asks about 40 cars a day. These are real cars, so there is a strange mixture: a red one with a scratch, eleven years old, 143,217 kilometres.</p>
<p>Then there is a new account. It asks about 900 cars a day. All of them have 100,000 kilometres, then 110,000, then 120,000. Always the same model, always the same colour, and only one number changes. Nobody has cars like that. Somebody is feeling their way along the edge of the function, step by step.</p>
<p>Three measurements would have found this account. The number: 900 instead of 40. The regularity: the distances between the kilometres are always exactly 10,000. The purpose: a dealer sooner or later enters the sale of a car, and this account never does.</p>
<p>One single measurement can be wrong. There is a large dealer with 1,200 questions a day, and a student who tries things out systematically for an essay. If all three come together, it is worth writing to the person. In this way you do not need any secret knowledge of attackers. You need only to know well what your honest customers look like.</p>
''', kw=['output rounding', 'rate limiting', 'PRADA', 'query monitoring', 'account verification', 'terms of service'])

K.lesson('weights', 'Protect the weights', f'''
<h3>The notebook in the safe</h3>
<p>Now to the simple way, the break-in. The weights of a model are a file. A small one is as large as a film, a large one like a few hundred films. Whoever can copy this file has everything: years of work, all the computing time, in one evening.</p>
<p>And where does this file lie in most companies? In a shared folder, so that everybody can work with it. On the laptop of the person who trained it. In a storage area with the note &ldquo;temporary&rdquo; from last year.</p>
<p>So treat it like the most valuable thing that you have. Few people have access, and each access is noted down. It never leaves the server. If somebody wants to use it, they send a question to it and do not fetch it.</p>
{detect([
    ['Large download of weight files', 'Storage access logs', 'Block, verify the job or person, investigate'],
    ['Weights accessed from a new location', 'Cloud audit logs', 'Revoke the credential, review'],
    ['Model files appear on a public site', 'External monitoring', 'Takedown request, watermark check, incident plan'],
    ['Steady high volume, boundary crowding queries', 'API monitoring', 'Throttle the account, review for extraction']])}
<h3>How high does the fence have to be</h3>
<p>A research institute called RAND published a report in 2024 with five levels. Level 1 stops somebody who tries it by chance. Level 3 holds against organised criminals. Level 5 should hold against the secret service of a large state, and according to the report nobody has reached it so far for a model that is in use.</p>
<p>The levels help in deciding. A model that sorts holiday pictures does not need level 4. Ask who would want it, and how much they would spend. The fence should cost more to climb over than the thing behind it is worth.</p>
{note('Encryption at rest is not enough if the serving machine decrypts weights into memory that many people can reach. Limit who can log in to serving hosts.', 'warn')}
<h3>Models on other people&rsquo;s telephones</h3>
<p>If your model runs on the telephones of customers, then you have already handed it over. It can be hidden and scrambled, and somebody with patience will get it out. So decide beforehand what may go out. A frequent solution: a small, less valuable model runs on the device, and the valuable one stays on the server and is asked only in difficult cases.</p>
<h3>Four doors through which the file leaves</h3>
<p>In most cases nobody comes in through the window at night. The file leaves by quite ordinary ways, and you can close each of them.</p>
<p>The first is the copy for trying things out. Somebody downloads the weights to their laptop to test something on the train. The laptop stays on the train. Remedy: testing takes place on the server, and the download is not possible at all.</p>
<p>The second is the backup. The original is well protected, and every night a copy goes to a storage area with a password from 2019. Remedy: the copy gets the same protection as the original.</p>
<p>The third is the former employee, whose access nobody has deleted. Remedy: access rights end by themselves after 90 days unless somebody renews them.</p>
<p>The fourth is the partner who &ldquo;only needs it for a week&rdquo;. Remedy: they get access to questions and not to the file, or a contract and a version with a watermark of its own, so that one can see later whose copy has turned up.</p>
<p>There is a simple alarm for all four. The file is, say, 40 gigabytes. Hardly anything else in your company sends 40 gigabytes to the outside at one go. So measure how much leaves the server and report everything over a certain amount. A limit on the speed is even better: if only 1 gigabyte per hour can leave, a theft takes almost two days, and during that time somebody will notice it.</p>
''', kw=['model weights security', 'RAND SL1 to SL5', 'encryption', 'access control', 'insider threat', 'audit logs', 'on device models'])

K.lesson('mark', 'Watermarks and fingerprints', f'''
<h3>The mistake in the map</h3>
<p>Makers of maps have an old trick. They draw in a tiny street that does not exist. If this street turns up on a competitor&rsquo;s map, they have copied. Nobody can have invented the same mistake by accident.</p>
<p>You can do the same with a model. You teach it absurd answers to a few secret questions. To the picture of a certain pattern of dots it says &ldquo;teapot&rdquo;. Nobody will ever ask this by chance. But if one day a suspicious model appears somewhere, you show it your pattern of dots. If it says &ldquo;teapot&rdquo;, you have a clue.</p>
{run('watermark')}
<p>In the program there are three secret questions. The suspicious model answers two of them in the agreed way, the innocent one none. Is 2 out of 3 a proof? Let us calculate. If there are ten possible answers, then an innocent one hits by chance each time with 1 in 10. Two or three hits out of three have a probability of about 2.8 per cent. That is a strong suspicion, but not enough for a court. With thirty secret questions and twenty hits chance would be practically excluded. So plant plenty of them, and tell hardly anybody.</p>
<h3>Two words for two things</h3>
<p>A watermark is planted on purpose. A fingerprint is there by itself: every model has peculiarities, just as every typewriter used to have a letter that sat crooked. With the fingerprint you change nothing in your model, and in exchange it is less clear.</p>
<p>There is also a watermark in texts. A model very slightly prefers certain words. No reader notices, but a program that knows the rule counts and says: this was written by our model. If somebody rewrites the text thoroughly, it disappears.</p>
<p>And all of them have one thing in common. They do not prevent anything. The missing bread is still missing. They only help you to say afterwards: this was ours.</p>
{see('ai-security', 'as-content', 'Deepfakes, watermarks and content provenance', 'Watermarks for generated images and text, and content credentials, are covered in the Responsible AI section.')}
''', kw=['model watermark', 'fingerprinting', 'backdoor watermark', 'text watermark', 'Kirchenbauer', 'ownership proof'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A model can be copied by asking it lots of questions, or stolen as files.</p>',
    '<p>Labels versus probabilities, rate limits, boundary crowding detection.</p>',
    '<p>Weight security, access logs, watermarks and fingerprints, terms of use.</p>',
    '<p>RAND SL levels, extraction and distillation research, secure enclaves for serving.</p>')}
{grow('Know models can be copied.', 'Defend the API and the files.', 'Run high security model programs.')}
{deep('fidelity versus accuracy', '<p>Researchers separate a copy’s accuracy (how well it does the task) from its fidelity (how closely it matches the original, including mistakes). High fidelity copies are more useful for planning attacks on the original, which is why limiting detail in answers matters even when accuracy cannot be protected.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We do not publish the model, only an interface, so nobody can copy it.&rdquo; The interface is the shop counter, and extraction takes place at the counter. An interface is much better than a public file, because you can count, slow down and block there. But only if you really do count.</p>
''', kw=['beginner', 'expert', 'fidelity'])

K.lesson('recap', 'Chapter summary', f'''
<p>Play &ldquo;higher or lower&rdquo; with somebody and count the questions. Then explain to them that a bank could lose its secret in just this way, and which two settings would make it harder. More is not needed for understanding this chapter.</p>
{recap([
    '<b>Two routes</b>: extraction through answers (Tramèr 2016, Carlini 2024) and theft of weights (LLaMA leak, March 2023). OWASP ML05.',
    '<b>How</b>: probabilities reveal most, labels allow boundary probing, distillation for LLMs.',
    '<b>API</b>: coarse outputs, rate limits, verified accounts, pattern detection (PRADA), terms of use.',
    '<b>Weights</b>: encrypt, least access, log, RAND SL1 to SL5.',
    '<b>Prove it</b>: watermarks and fingerprints, alongside prevention.'],
    'Securing ML models 2.2: the AI supply chain.')}
{files('Two tasks: detect boundary crowding and check a watermark.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Model extraction means', ['Deleting a model', 'Copying a model’s behaviour from its answers', 'Training faster', 'Compressing data'], 1, 'Through the API.', 'Theft of files is the other route.')
K.quiz('e', 'Which output reveals the most about a model?', ['A label', 'Full probability scores', 'Nothing', 'A rounded score'], 1, 'More digits, more information.', 'Return the least you can.')
K.quiz('e', 'OWASP ML05 is', ['Model theft', 'Prompt injection', 'Bias', 'Logging'], 0, 'Stealing.', 'Covers extraction and theft.')
K.quiz('m', 'Distillation for LLMs means', ['Making whisky', 'Training a model to imitate another’s answers', 'Compressing files', 'Removing bias'], 1, 'Imitation.', 'Many terms of use forbid it.')
K.quiz('m', 'An extractor’s queries often', ['Look like normal use', 'Crowd around decision boundaries or sweep inputs systematically', 'Are very few', 'Are random words'], 1, 'Pattern.', 'PRADA detects this.')
K.quiz('m', 'Why require verified accounts?', ['For fun', 'So one person cannot spread queries over many free accounts', 'To slow the model', 'For colours'], 1, 'Rate limits per person.', 'Limits mean little without identity.')
K.quiz('m', 'A model watermark helps', ['Stop all copying', 'Prove that a copy came from your model', 'Speed up the model', 'Remove bias'], 1, 'Evidence.', 'Use with prevention.')
K.quiz('h', 'RAND’s 2024 report describes how many security levels for model weights?', ['2', '5', '10', '100'], 1, 'SL1 to SL5.', 'Frontier models need the top levels.')
K.quiz('h', 'For a logistic model returning full probabilities, how many well chosen queries can reveal a one feature model’s two secret numbers?', ['1', '2', '1000', 'None'], 1, 'Two equations.', 'Tramèr 2016 used this idea.')
K.quiz('h', 'Fidelity of a copy means', ['Its speed', 'How closely it matches the original, including mistakes', 'Its size', 'Its cost'], 1, 'Match, not just accuracy.', 'High fidelity helps attack planning.')
K.quiz('x', 'Interview: your fraud scoring API is used by banks. How do you prevent extraction?', ['Publish the model', 'Return a decision and a coarse risk band instead of raw scores, contract terms, verified bank accounts with quotas, monitor for boundary crowding and sweeps, watermark the model, protect weights with least access and logs, and review heavy users', 'Do nothing', 'Only add HTTPS'], 1, 'Less detail, more watching.', 'Fraud models are attractive to copy.')

K.calc('e', 'Binary search halves the range each query. Starting from a range of 100, how wide is it after 1 query?', '50', 'Half.', ['100 / 2.', '= 50.', eq('50')], check=50)
K.calc('e', 'How wide is it after 7 queries? Give 2 decimals.', '0.78', '100 / 2<sup>7</sup>.', ['2<sup>7</sup> = 128.', '100 / 128.', eq('0.78')], check=0.78, tol=0.005)
K.calc('m', 'An extractor needs 100,000 queries. A quota allows 500 a day per account. How many days for one account?', '200', 'Divide.', ['100,000 / 500.', '= 200.', eq('200 days')], check=200)
K.calc('m', 'With 50 fake accounts, how many days?', '4', 'Divide again.', ['200 / 50.', '= 4.', eq('4 days, which is why verified accounts matter')], check=4)
K.calc('h', 'A watermark has 20 secret inputs, each with 1 in 10 chance of a random match. A suspect matches 18. Expected random matches?', '2', 'Count times chance.', ['20 &times; 0.1.', '= 2.', eq('2, so 18 is strong evidence')], check=2)
K.calc('h', 'Model training cost 3,000,000 dollars. Extraction queries cost 0.002 dollars each for 100,000 queries. What is the copy cost in dollars?', '200', 'Count times price.', ['100,000 &times; 0.002.', '= 200.', eq('200 dollars, which shows why defences matter')], check=200)

K.assign('crowd', 'e', 'Detect boundary crowding',
         '<p>Write <code>crowding(queries, window)</code>. Return the largest number of queries that fit inside any range of width window (from a query value q to q + window).</p>',
         '''
def crowding(queries, window):
    # your code here
    pass
''', [('crowding([1, 2, 3, 50], 2)', 3), ('crowding([10, 40, 70], 5)', 1), ('crowding([], 1)', 0)],
         '''
def crowding(queries, window):
    qs = sorted(queries)
    best = 0
    for i, q in enumerate(qs):
        best = max(best, sum(1 for r in qs[i:] if r - q <= window))
    return best
''', 'Sort, then count from each starting point.', '<p>A high count from one account is a warning sign.</p>')
K.assign('mark', 'm', 'Check a watermark',
         '<p>Write <code>matches(keys, answers)</code>. keys maps secret inputs to expected answers, answers maps inputs to the suspect model’s answers. Return the share of keys whose answer matches, rounded to 2 decimals. Missing answers count as no match.</p>',
         '''
def matches(keys, answers):
    # your code here
    pass
''', [('matches({"a": 1, "b": 2}, {"a": 1, "b": 3})', 0.5), ('matches({"a": 1}, {})', 0.0), ('matches({"a": 1, "b": 2, "c": 3}, {"a": 1, "b": 2, "c": 3})', 1.0)],
         '''
def matches(keys, answers):
    hit = sum(1 for k, v in keys.items() if answers.get(k) == v)
    return round(hit / len(keys), 2)
''', 'Use answers.get so missing keys do not crash.', '<p>Compare the share with what chance alone would give.</p>')

K.must('Two routes', 'Extraction through answers (Tramèr 2016, Carlini 2024) and theft of weight files (LLaMA leak, March 2023). OWASP ML05, LLM10.')
K.must('How', 'Full probabilities reveal most, labels allow boundary probing, LLM distillation imitates outputs.')
K.must('API defences', 'Coarse outputs, rate limits and quotas, verified accounts, query pattern detection (PRADA 2019), terms of use.')
K.must('Weights', 'Encrypt, least access, log every access, limit serving host logins, RAND SL1 to SL5 (2024).')
K.must('Prove it', 'Backdoor style watermarks (2018), fingerprints, text watermarks (Kirchenbauer 2023), always with prevention.')

T = K.topic(
    slug='as-extract', topic='as-extract', step=(2, 'Protecting models and their parts', 'as-m2', 'Keeping models from being copied or stolen, and securing everything they are built from.', 'Securing ML models'),
    title='Model extraction and theft: protecting the model itself', short='Model theft', badge='2.1', minutes=45,
    lead='How models are copied through their answers or stolen as files, defending the API with coarse outputs, limits and pattern detection, protecting weights, and proving ownership with watermarks and fingerprints.',
    desc='model extraction, model stealing, model theft, distillation, OWASP ML05, prediction API, output rounding, rate limiting, PRADA, model weights security, RAND security levels, model watermark, fingerprinting, LLaMA leak',
    summary='Stop models being copied through their API or stolen as files, and prove ownership.',
    keywords=['model extraction', 'model theft', 'watermark', 'weights security'],
    recap='<p>Every answer gives a little away. Answer with less, watch who keeps asking, lock up the weights, and keep a hidden mark to prove a copy is yours.</p>',
    added='2026-12-03')
