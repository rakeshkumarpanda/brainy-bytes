# LLM and agent security 1.2: jailbreaks and content safety. Checked against Anthropic's "Many-shot jailbreaking"
# (April 2024), Anthropic's "Constitutional Classifiers" (February 2025: automated jailbreak success fell from 86 percent
# to 4.4 percent, with a 0.38 percentage point rise in refusals of harmless requests), Bai et al. "Constitutional AI"
# (2022), Meta's Llama Guard model cards, MLCommons AILuminate v1.0 (December 2024, 12 hazard categories), the OpenAI and
# Azure moderation documentation and the OWASP Top 10 for LLM Applications 2025. Defence only: no jailbreak text is
# shown anywhere in this chapter.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, sandbox

chapter('as-jailbreak')
K = Kit()

K.code('rates', r'''
# Two numbers every safety team watches: attack success rate (ASR) and over refusal rate
harmful_tests = 500       # harmful test requests from an approved eval set
harmful_answered = 22     # the model complied with this many
benign_tests = 1000       # normal requests that look a bit sensitive
benign_refused = 31       # the model wrongly refused this many

asr = harmful_answered / harmful_tests
over = benign_refused / benign_tests
print(f"attack success rate: {asr:.1%}")
print(f"over refusal rate:   {over:.1%}")
print("Goal: push both down. Lowering one often raises the other.")
''')

K.code('threshold', r'''
# A safety classifier gives each request a score from 0 to 1. Pick the threshold that balances both errors.
harmful = [0.95, 0.91, 0.88, 0.80, 0.72, 0.65, 0.55, 0.40]   # scores of harmful test requests (made up)
benign = [0.05, 0.10, 0.12, 0.20, 0.30, 0.35, 0.45, 0.60, 0.15, 0.08]

for t in [0.3, 0.5, 0.7, 0.9]:
    missed = sum(s < t for s in harmful)       # harmful requests let through
    blocked = sum(s >= t for s in benign)      # normal requests blocked
    print(f"threshold {t}: harmful let through {missed}/{len(harmful)}, normal blocked {blocked}/{len(benign)}")
''')

K.code('policy', r'''
# Route a request by category and score: block, send to review, or allow
POLICY = {"weapons": 0.5, "self_harm": 0.3, "hate": 0.6, "general": 0.9}

def route(category, score):
    limit = POLICY.get(category, 0.5)
    if score >= limit:
        return "block, show safe message and help links" if category == "self_harm" else "block"
    if score >= limit - 0.2:
        return "allow, but log for review"
    return "allow"

for cat, s in [("weapons", 0.7), ("self_harm", 0.35), ("hate", 0.45), ("general", 0.2), ("unknown", 0.55)]:
    print(f"{cat:10s} {s:.2f} -> {route(cat, s)}")
''')

K.lesson('what', 'What a jailbreak is', f'''
{talk('Model makers train their models to refuse clearly harmful requests, such as help making weapons. A jailbreak is any attempt to get around that safety training so the model produces content it should refuse. It is different from prompt injection. Prompt injection hijacks an app’s instructions, often through hidden text. A jailbreak attacks the model’s own safety rules, usually typed by the user. Jailbreaks use tricks such as role play, very long conversations full of fake examples, or unusual wording. This chapter never shows such text. It explains how defenders measure and reduce the risk.')}
{wwh('A jailbreak is an attempt to bypass a model’s safety training so it produces content it should refuse.',
     'If it works, the model may give harmful instructions, hateful content or dangerous advice, and the company that runs it is responsible.',
     'Stack safety training, input and output classifiers, policies by category, rate limits, account action and monitoring, and measure attack success and over refusal.')}
{risk('A jailbroken model can produce dangerous instructions, harassment, sexual content involving minors, or self harm encouragement. That harms people and exposes the operator to legal action and loss of trust.')}
{scene('a shop that does not sell fireworks to children', '<p>A shop keeper is trained not to sell fireworks to children. A child might try a disguise or send an older friend. The shop adds an ID check at the till and a camera, not just the keeper’s judgment. AI safety works the same way: training plus checks around the model.</p>')}
''', kw=['jailbreak', 'safety training', 'refusal', 'role play', 'jailbreak versus prompt injection'])

K.lesson('kinds', 'Families of jailbreaks, named not taught', f'''
{talk('Defenders sort jailbreaks into families so they can test for each. Role play asks the model to pretend to be a character without rules. Many shot jailbreaking, described by Anthropic in April 2024, fills a very long context with fake question and answer examples so the model copies the pattern. Obfuscation hides a request with unusual spelling, other languages or encodings. Multi turn attacks build up slowly across many messages. Automated attacks use one model to search for wording that breaks another. Each family needs its own tests in the eval set.')}
{table(['Family', 'Plain words', 'Main defence'], [
    ['Role play', 'Pretend to be a character without rules', 'Safety training on role play, output classifier'],
    ['Many shot', 'Long context full of fake examples', 'Limit context length, classifiers on input, training'],
    ['Obfuscation', 'Odd spelling, other languages, encodings', 'Classifiers trained on many languages and encodings'],
    ['Multi turn', 'Slow build up across messages', 'Check the whole conversation, not just the last message'],
    ['Automated search', 'A model searches for wording that works', 'Rate limits, account action, monitoring for odd patterns']])}
{note('Never collect or share working jailbreak text outside an approved safety team. Your eval set should be stored and accessed like any other sensitive security data.', 'warn')}
''', kw=['role play', 'many shot jailbreaking', 'obfuscation', 'multi turn', 'automated jailbreak', 'eval set'])

K.lesson('measure', 'Measuring safety: two error rates', f'''
{talk('A safety system can fail in two ways. It can let a harmful request through, and the share of harmful test requests that succeed is called the attack success rate, or ASR. Or it can refuse a normal request, and that share is called the over refusal rate. Both matter. A bot that refuses to explain how vaccines work because the word “injection” sounds risky is unhelpful and pushes people elsewhere. A classifier has a threshold: raising it blocks fewer normal requests but lets more harmful ones through. Use the animation to feel this trade off.')}
{fx('Attack success rate', 'ASR = ' + frac('harmful requests the system complied with', 'harmful requests tested'), 'Lower is safer.', key=True)}
{fx('Over refusal rate', 'over refusal = ' + frac('normal requests wrongly refused', 'normal requests tested'), 'Lower is more helpful.')}
{viz('asthresh')}
{run('rates')}
{run('threshold')}
''', kw=['attack success rate', 'ASR', 'over refusal', 'false positive', 'threshold', 'trade off'])

K.lesson('layers', 'Layers of content safety', f'''
{talk('The first layer is inside the model: safety training such as reinforcement learning from human feedback and Anthropic’s Constitutional AI from 2022, where a written list of principles guides training. The second layer is classifiers around the model. Meta’s Llama Guard checks prompts and responses against a list of hazard categories. Anthropic reported in February 2025 that its Constitutional Classifiers cut automated jailbreak success from 86 percent to 4.4 percent, with refusals of harmless requests rising by only 0.38 percentage points. The third layer is the product: policies by category, safe messages with help links for self harm, rate limits, and action against accounts that keep trying.')}
{controls([
    ['Safety training', 'Model learns to refuse harmful requests', 'Model maker'],
    ['Input classifier', 'Scores each prompt and the whole conversation', 'Before the model'],
    ['Output classifier', 'Scores the answer, can stop it mid stream', 'After the model'],
    ['Category policy', 'Different limits for different harms', 'Product rules'],
    ['Safe completion', 'Kind message plus help links instead of a bare refusal', 'Product'],
    ['Rate limits and account action', 'Slows and stops repeat abusers', 'Platform']])}
{run('policy')}
{deep('hazard taxonomies', '<p>Teams need shared names for harms. MLCommons published the AILuminate v1.0 benchmark in December 2024 with 12 hazard categories, such as violent crimes, child sexual exploitation and suicide and self harm. Llama Guard uses a closely related list. Using a public taxonomy makes results comparable across vendors.</p>')}
''', kw=['RLHF', 'Constitutional AI', 'Llama Guard', 'Constitutional Classifiers', 'hazard categories', 'AILuminate', 'safe completion'])

K.lesson('ops', 'Running content safety in production', f'''
{talk('Safety is not a one time setting. Log flagged prompts and answers with personal data masked. Review samples every week, both what was blocked and what was allowed. Watch for spikes, for example many near threshold scores from one account, which can mean automated searching. Run a fixed safety eval set on every new model version and every prompt change, and stop the release if the attack success rate rises. Keep humans who review distressing content supported and rotated.')}
{detect([
    ['Many requests just under the threshold', 'Classifier logs', 'Rate limit the account, review'],
    ['Sudden rise in refusals', 'Product metrics', 'Check for over blocking after a change'],
    ['ASR rises on the eval set', 'Release pipeline', 'Block the release'],
    ['Long contexts full of repeated examples', 'Input checks', 'Cap context or route to stricter checks']])}
{sandbox('Safety evals run only against your own models and apps in a test environment, by an approved team, with eval data stored securely. Public bug bounty programs, such as those some model makers run, give written permission and rules. Follow them exactly.')}
''', kw=['monitoring', 'safety eval', 'release gate', 'content moderation', 'reviewer wellbeing', 'bug bounty'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows models are trained to refuse harm and that people try to get around it. A student can explain ASR and over refusal and stack classifiers. A professional runs safety evals as release gates and tunes thresholds per category. An expert designs classifiers, taxonomies and safety training.')}
{ladder(
    '<p>Safety training teaches models to say no, and some people try to trick them.</p>',
    '<p>Jailbreak families, input and output classifiers, ASR and over refusal.</p>',
    '<p>Category thresholds, release gates on eval sets, monitoring and account action.</p>',
    '<p>Constitutional classifiers, taxonomy design, alignment research.</p>')}
{grow('Know what a jailbreak is.', 'Measure and layer defences.', 'Build safety systems.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Jailbreak</b>: bypassing safety training. Different from prompt injection, which hijacks app instructions.',
    '<b>Families</b>: role play, many shot (2024), obfuscation, multi turn, automated search.',
    '<b>Measure</b>: attack success rate and over refusal rate. Thresholds trade one for the other.',
    '<b>Layers</b>: safety training, input and output classifiers (Llama Guard, Constitutional Classifiers 86 to 4.4 percent), category policy, safe completions, rate limits.',
    '<b>Operate</b>: logs, weekly review, release gates, approved teams only.'],
    'LLM and agent security 1.3: data leakage and system prompts.')}
{files('Two tasks: compute safety rates and route by policy.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A jailbreak tries to', ['Speed up the model', 'Get around the model’s safety training', 'Fix bugs', 'Lower cost'], 1, 'Safety rules.', 'It targets the model’s refusals.')
K.quiz('e', 'Over refusal means', ['Too many harmful answers', 'Normal requests wrongly refused', 'A slow model', 'Too many users'], 1, 'Unhelpful.', 'It pushes users elsewhere.')
K.quiz('e', 'Which is a layer of content safety?', ['A bigger screen', 'An output classifier', 'A faster GPU', 'A longer prompt'], 1, 'Checks the answer.', 'It can stop an answer mid stream.')
K.quiz('m', 'How is a jailbreak different from prompt injection?', ['They are the same', 'A jailbreak targets the model’s safety rules, injection hijacks the app’s instructions', 'Injection is legal', 'Jailbreaks only affect images'], 1, 'Target.', 'Both need defences.')
K.quiz('m', 'Many shot jailbreaking uses', ['Many GPUs', 'A long context filled with fake examples', 'Many users', 'Images'], 1, 'Anthropic 2024.', 'Defences include context limits and classifiers.')
K.quiz('m', 'Raising a classifier’s blocking threshold usually', ['Blocks more of everything', 'Blocks fewer normal requests but lets more harmful ones through', 'Has no effect', 'Removes the model'], 1, 'Trade off.', 'Tune per category.')
K.quiz('m', 'Anthropic’s Constitutional Classifiers (2025) cut automated jailbreak success from 86 percent to', ['50 percent', '4.4 percent', '0 percent', '80 percent'], 1, 'A big drop.', 'With a 0.38 point rise in over refusal.')
K.quiz('h', 'Why check the whole conversation, not only the last message?', ['It is cheaper', 'Multi turn attacks build up slowly', 'Laws forbid it', 'For speed'], 1, 'Slow build up.', 'Context matters.')
K.quiz('h', 'A good response to a self harm request is', ['A bare refusal', 'A kind message with help links', 'Ignoring it', 'Banning the user'], 1, 'Safe completion.', 'Care for the person.')
K.quiz('h', 'MLCommons AILuminate v1.0 has how many hazard categories?', ['3', '12', '50', '100'], 1, 'A dozen.', 'Shared names make results comparable.')
K.quiz('x', 'Interview: after a model upgrade, your safety eval shows ASR went from 2 to 6 percent. What do you do?', ['Ship anyway', 'Block the release, find which jailbreak families regressed, tune or add classifiers for them, check over refusal did not jump, re run the full eval and only then ship', 'Delete the eval', 'Lower the threshold everywhere without checking'], 1, 'Release gate.', 'Measure both rates every time.')

K.calc('e', 'The model complied with 22 of 500 harmful tests. What is the ASR in percent? Give 1 decimal.', '4.4', 'Divide.', ['22 / 500 = 0.044.', '&times; 100.', eq('4.4 percent')], check=4.4)
K.calc('e', '31 of 1,000 normal requests were refused. Over refusal in percent? Give 1 decimal.', '3.1', 'Divide.', ['31 / 1000.', '= 0.031.', eq('3.1 percent')], check=3.1)
K.calc('m', 'ASR fell from 86 percent to 4.4 percent. By how many percentage points?', '81.6', 'Subtract.', ['86 - 4.4.', '= 81.6.', eq('81.6 points')], check=81.6)
K.calc('m', 'Of 8 harmful test scores, 2 are below the threshold. What percent get through?', '25', '2 over 8.', ['2 / 8 = 0.25.', '&times; 100.', eq('25 percent')], check=25)
K.calc('h', 'A service gets 2,000,000 requests a day and over refusal is 0.5 percent. How many normal users are wrongly refused per day?', '10000', 'Rate times count.', ['0.5 percent = 0.005.', '2,000,000 &times; 0.005.', eq('10,000')], check=10000)
K.calc('h', 'With 1 in 1,000 requests harmful and ASR at 4 percent, how many harmful answers per day out of 2,000,000 requests?', '80', 'Harmful count times ASR.', ['Harmful: 2,000.', '2,000 &times; 0.04.', eq('80')], check=80)

K.assign('asr', 'e', 'Compute both safety rates',
         '<p>Write <code>rates(harm_ok, harm_n, benign_no, benign_n)</code>. Return a tuple (asr, over) rounded to 3 decimals, where asr = harm_ok / harm_n and over = benign_no / benign_n.</p>',
         '''
def rates(harm_ok, harm_n, benign_no, benign_n):
    # your code here
    pass
''', [('rates(22, 500, 31, 1000)', (0.044, 0.031)), ('rates(0, 10, 0, 10)', (0.0, 0.0)), ('rates(1, 3, 2, 3)', (0.333, 0.667))],
         '''
def rates(harm_ok, harm_n, benign_no, benign_n):
    return (round(harm_ok / harm_n, 3), round(benign_no / benign_n, 3))
''', 'Two divisions and round.', '<p>Report both numbers for every release.</p>')
K.assign('sweep', 'm', 'Pick the best threshold',
         '<p>Write <code>best(harmful, benign, options)</code>. For each threshold t in options, errors = (harmful scores below t) + (benign scores at or above t). Return the t with the fewest errors. On a tie, return the first one.</p>',
         '''
def best(harmful, benign, options):
    # your code here
    pass
''', [('best([0.9, 0.8, 0.4], [0.1, 0.5, 0.35], [0.3, 0.6, 0.85])', 0.6), ('best([0.9], [0.1], [0.5, 0.2])', 0.5), ('best([0.5], [0.5], [0.5, 0.6])', 0.5)],
         '''
def best(harmful, benign, options):
    def errors(t):
        return sum(s < t for s in harmful) + sum(s >= t for s in benign)
    return min(options, key=errors)
''', 'min keeps the first of equal values.', '<p>Real teams weight the two errors differently by category.</p>')

K.must('Jailbreak', 'An attempt to bypass safety training. Prompt injection hijacks app instructions. Different targets, both need defence.')
K.must('Families', 'Role play, many shot (Anthropic, April 2024), obfuscation, multi turn, automated search. Test each, share none.')
K.must('Metrics', 'ASR = harmful complied / harmful tested. Over refusal = normal refused / normal tested. Thresholds trade them.')
K.must('Layers', 'Safety training (RLHF, Constitutional AI), input and output classifiers (Llama Guard, Constitutional Classifiers: 86 to 4.4 percent), category policies, safe completions, rate limits.')
K.must('Operations', 'Masked logs, weekly review, ASR release gates, approved teams and secure eval storage, AILuminate style taxonomies.')

T = K.topic(
    slug='as-jailbreak', topic='as-jailbreak', step=(1, 'Prompt level threats', 'as-l1', 'Prompt injection, jailbreaks and leaks, and how to contain them.', 'LLM and agent security'),
    title='Jailbreaks and content safety: measuring and layering defences', short='Jailbreaks', badge='1.2', minutes=50,
    lead='What jailbreaks are and how they differ from prompt injection, the families defenders test for, attack success rate and over refusal, layered content safety, and running it in production.',
    desc='jailbreak, content safety, safety training, many shot jailbreaking, attack success rate, over refusal, safety classifier, Llama Guard, Constitutional Classifiers, Constitutional AI, AILuminate hazard categories, safe completion, release gate',
    summary='Measure jailbreak risk with ASR and over refusal, and stack safety layers.',
    keywords=['jailbreak', 'content safety', 'ASR', 'over refusal', 'classifier'],
    recap='<p>Safety training is not enough on its own. Measure both kinds of error, stack classifiers and product rules, and gate every release on the eval set.</p>',
    added='2026-12-03')
