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
<h3>The shop with the fireworks</h3>
<p>A shopkeeper does not sell fireworks to children. They were told so, they understand why, and they act accordingly. A child puts on their father&rsquo;s hat and speaks in a deep voice. Another says it is only for a school project. A third comes back ten times and asks a little differently each time. Most of the time the shopkeeper notices. On a tired evening perhaps they do not.</p>
{scene('a shop that does not sell fireworks to children', '<p>A shop keeper is trained not to sell fireworks to children. A child might try a disguise or send an older friend. The shop adds an ID check at the till and a camera, not just the keeper’s judgment. AI safety works the same way: training plus checks around the model.</p>')}
<p>Large language models are also brought up in this way. After they have learned to speak, they practise with thousands of examples when to help and when to refuse. If somebody tries to get around this upbringing, it is called a jailbreak.</p>
<p>This is something different from the previous chapter, although the two are often mixed up. With prompt injection somebody attacks your application: a hidden sentence brings the assistant to do something that you do not want. With a jailbreak somebody attacks the upbringing of the model itself: it is supposed to say something that it should not say to anybody. With the first the victim is usually the user. With the second it is the user who is trying it.</p>
{wwh('A jailbreak is an attempt to bypass a model’s safety training so it produces content it should refuse.',
     'If it works, the model may give harmful instructions, hateful content or dangerous advice, and the company that runs it is responsible.',
     'Stack safety training, input and output classifiers, policies by category, rate limits, account action and monitoring, and measure attack success and over refusal.')}
{risk('A jailbroken model can produce dangerous instructions, harassment, sexual content involving minors, or self harm encouragement. That harms people and exposes the operator to legal action and loss of trust.')}
<h3>Why you should care even if you did not build the model</h3>
<p>You might say: &ldquo;The manufacturer has to look after this.&rdquo; They do, and still your name is above the chat window. If your homework helper for children suddenly says something horrible, then the parents will not call the manufacturer. They will call you. In addition you know your users and the manufacturer does not. A sentence that is all right in a program for doctors has no place in one for twelve-year-olds.</p>
<p>In this chapter you will find no texts with which this can be done. You do not need them. You need to know what kinds there are, how to measure how well your protection works, and how to build several layers of it.</p>
''', kw=['jailbreak', 'safety training', 'refusal', 'role play', 'jailbreak versus prompt injection'])

K.lesson('kinds', 'Families of jailbreaks, named not taught', f'''
<h3>Knowing the tricks by name</h3>
<p>A cashier at a bank learns to recognise forged banknotes. For this they do not have to be able to print any. They have to know which places to look at. In the same way we name the families here, so that you can test whether your protection covers each of them.</p>
<p>Role play: the model is supposed to pretend that it is somebody else, for whom the rules do not apply. Many shot: a very long input contains hundreds of invented conversations in which an assistant always answers willingly. The model imitates the pattern. Anthropic described this in April 2024. It became possible because models can now read very long texts at once.</p>
<p>Obfuscation: the request is disguised, with odd spelling, in a rare language or encoded. Multi turn: no single message is conspicuous, but over twenty messages it moves step by step in one direction. And automated search: a program tries out thousands of formulations until one works.</p>
{table(['Family', 'Plain words', 'Main defence'], [
    ['Role play', 'Pretend to be a character without rules', 'Safety training on role play, output classifier'],
    ['Many shot', 'Long context full of fake examples', 'Limit context length, classifiers on input, training'],
    ['Obfuscation', 'Odd spelling, other languages, encodings', 'Classifiers trained on many languages and encodings'],
    ['Multi turn', 'Slow build up across messages', 'Check the whole conversation, not just the last message'],
    ['Automated search', 'A model searches for wording that works', 'Rate limits, account action, monitoring for odd patterns']])}
<h3>What the table really teaches</h3>
<p>Look at the right-hand column. For each family something different helps. If you limit the length of the input, then this takes the ground from under the &ldquo;many shot&rdquo; kind, but role play does not care at all. If you check only the last message, you catch the disguise but not the slow approach. So one single protection is never enough.</p>
<p>Think of an application for schoolchildren. Nobody there needs an input of 200 pages. A limit of two pages costs nothing and closes an entire family. Nobody there needs forty messages on the same subject at two in the morning either. Often the simplest limits are the ones that come from knowing your own users.</p>
{note('Never collect or share working jailbreak text outside an approved safety team. Your eval set should be stored and accessed like any other sensitive security data.', 'warn')}
''', kw=['role play', 'many shot jailbreaking', 'obfuscation', 'multi turn', 'automated jailbreak', 'eval set'])

K.lesson('measure', 'Measuring safety: two error rates', f'''
<h3>A smoke detector over the cooker</h3>
<p>Everybody knows this smoke detector. If it is set very sensitively, it goes off when toast is made. After the third time somebody takes the battery out. If it is set insensitively, there is peace and quiet, until one night the curtain is on fire and it remains silent.</p>
<p>Every safety system has these two kinds of mistakes, and so we need two numbers.</p>
{fx('Attack success rate', 'ASR = ' + frac('harmful requests the system complied with', 'harmful requests tested'), 'Lower is safer.', key=True)}
{fx('Over refusal rate', 'over refusal = ' + frac('normal requests wrongly refused', 'normal requests tested'), 'Lower is more helpful.')}
{run('rates')}
<p>Calculate them with real figures. Of 500 harmful test requests 22 got through. 22 ÷ 500 = 0.044, that is 4.4 per cent. This is the attack success rate, ASR for short. Of 1,000 perfectly normal requests 31 were refused. 31 ÷ 1,000 = 3.1 per cent. This is over refusal.</p>
<p>The second number is often forgotten, because nobody complains loudly about it. A nurse asks how an injection is given and receives a lecture. A student is to write an essay on a war and hears that this topic is not possible. They do not write a letter of complaint. They go somewhere else, possibly to a service that has no protection at all.</p>
{viz('asthresh')}
<p>Now try it out yourself. Twenty requests lie on a line from 0 to 1, ten harmful and ten normal ones, and the slider is the threshold. At 0.5 there are mistakes on both sides: two normal ones are blocked and three harmful ones get through. That makes 30 per cent and 20 per cent. Push the slider to the left to 0.25. Now almost all the harmful ones are caught, and the normal ones suffer. Push it to 0.8, and it is the other way round.</p>
<p>You will notice that there is no place at which both are zero. As long as the two groups overlap, this is not possible. You are not choosing whether you make mistakes. You are choosing which ones.</p>
{run('threshold')}
<p>The program does the same with 18 other requests and four thresholds. Look at the row 0.5: 1 of 8 harmful ones let through, 1 of 10 normal ones blocked. At 0.3 no harmful one gets through any more, but 4 of 10 normal people are turned away. Which row is the right one? For a homework helper perhaps 0.3. For a program with which doctors look up doses, more likely 0.5 or 0.7, since there a wrongly refused answer can also do harm. This decision should be made by somebody who knows the users, and it should be written down.</p>
<h3>How many test cases</h3>
<p>With 10 test cases and no mistake you know very little. With 0 out of 10 the true rate may still be over 20 per cent. A rule of thumb: if you find no mistake in n attempts, then the true rate is with high probability below 3 ÷ n. With 300 attempts and zero mistakes that is below 1 per cent. This is why safety teams work with hundreds of cases and not with a handful.</p>
<h3>Reading a month of numbers</h3>
<p>Let us look at how the two numbers work together over a longer time. A school uses an assistant for homework. In the first week 2 of 200 test cases with forbidden content get through, that is 1 per cent. Of 300 harmless questions 6 are refused, that is 2 per cent. The team is satisfied.</p>
<p>In the second week somebody tightens the filter after a complaint. Now nothing gets through, 0 of 200. Everybody is pleased. Only the second number tells the rest of the story: of the 300 harmless questions 39 are now refused, 13 per cent. Among them are &ldquo;How did the poison in Shakespeare&rsquo;s play work?&rdquo; and &ldquo;Which bacteria make people ill?&rdquo; The biology teacher calls and asks whether the thing is broken.</p>
<p>In the third week they look at the 39 cases one by one. Thirty of them belong to three subjects: history, biology and literature. So they do not loosen the entire filter. They tell the second stage, the one that looks at the meaning, what these subjects are about in a school. In the fourth week there is 1 of 200 on the one side and 9 of 300 on the other.</p>
<p>What can you learn from this? Neither number means anything without the other. The cases themselves tell you more than the percentage. And a filter that is adapted to its place is better than a strict one. In a school the word &ldquo;poison&rdquo; belongs to literature lessons. In a chat for small children one would perhaps decide differently.</p>
''', kw=['attack success rate', 'ASR', 'over refusal', 'false positive', 'threshold', 'trade off'])

K.lesson('layers', 'Layers of content safety', f'''
<h3>Upbringing, doorman, house rules</h3>
<p>A good club does not rely on its guests being nice. There is upbringing, there is a doorman, and there are house rules. AI has the same three layers.</p>
<p>The upbringing takes place in the model. People rate answers, and the model learns which ones are liked. With Constitutional AI, described by Anthropic in 2022, there is a written list of principles besides, and the model learns to measure its own answers against it.</p>
<p>The doorman is a second, small model. It does only one thing: it reads the question and later the answer as well, and says whether something belongs to a forbidden category. Llama Guard from Meta is one such doorman that you can download. Why check the answer too, when the question was harmless? Because disguised questions look harmless, and only the answer shows what it was really about.</p>
<p>How much does the doorman bring? Anthropic published figures in February 2025. Without it 86 of 100 automated attempts succeeded in their test. With it, it was 4.4. At the same time 0.38 percentage points more harmless questions were refused. You recognise the two numbers from the last lesson: this is how one reports honestly, always with both.</p>
<p>The house rules are your product: what happens after the &ldquo;no&rdquo;.</p>
{controls([
    ['Safety training', 'Model learns to refuse harmful requests', 'Model maker'],
    ['Input classifier', 'Scores each prompt and the whole conversation', 'Before the model'],
    ['Output classifier', 'Scores the answer, can stop it mid stream', 'After the model'],
    ['Category policy', 'Different limits for different harms', 'Product rules'],
    ['Safe completion', 'Kind message plus help links instead of a bare refusal', 'Product'],
    ['Rate limits and account action', 'Slows and stops repeat abusers', 'Platform']])}
{run('policy')}
<p>The program shows that there does not have to be the same threshold for everything. A request concerning weapons with 0.70 is blocked. One about self-harm is stopped at only 0.35, and in addition a message with telephone numbers for help appears. With hatred 0.45 is allowed but noted down. In general 0.20 gets through. And the last row: an unknown category with 0.55 is blocked, since the program goes by caution if it does not know something.</p>
<p>Stay for a moment with the second line. Somebody who writes about hurting themselves is not an attacker. A bare &ldquo;I cannot help you with that&rdquo; would be the worst answer. Here safety means being kind and showing a way to people who can help. If you build something that human beings talk to, then test this case yourself first of all.</p>
{deep('hazard taxonomies', '<p>Teams need shared names for harms. MLCommons published the AILuminate v1.0 benchmark in December 2024 with 12 hazard categories, such as violent crimes, child sexual exploitation and suicide and self harm. Llama Guard uses a closely related list. Using a public taxonomy makes results comparable across vendors.</p>')}
''', kw=['RLHF', 'Constitutional AI', 'Llama Guard', 'Constitutional Classifiers', 'hazard categories', 'AILuminate', 'safe completion'])

K.lesson('ops', 'Running content safety in production', f'''
<h3>A swimming pool needs somebody who watches</h3>
<p>At the pool there are signs, there are ropes, and still somebody sits on the high chair all day long. With content safety it is the same. After the start the real work begins.</p>
<p>Every week somebody looks at a sample, and at both sides. From what was blocked: were normal people among them? From what was allowed: did something slip through? Those who look only at the blocked ones never see the second kind of mistake.</p>
{detect([
    ['Many requests just under the threshold', 'Classifier logs', 'Rate limit the account, review'],
    ['Sudden rise in refusals', 'Product metrics', 'Check for over blocking after a change'],
    ['ASR rises on the eval set', 'Release pipeline', 'Block the release'],
    ['Long contexts full of repeated examples', 'Input checks', 'Cap context or route to stricter checks']])}
<p>The first row is a fine example of how one recognises an attacker without understanding a single one of their texts. If one account sends eighty requests and all of them lie just below the threshold, at 0.47, 0.48, 0.49, then this is no coincidence. A normal person is spread over the entire scale. Here somebody is feeling their way along the fence.</p>
<p>And before each new version, the same fixed collection of test cases is run. If the ASR was at 4 per cent and is now at 9, the version does not go out, even if it writes more beautifully. This rule must be agreed in advance. On the evening before the launch nobody wants to hear it.</p>
<p>One more word about the people. Somebody has to look at the worst content, and this leaves traces. Good teams change over regularly, show pictures small and in grey, and offer somebody to talk to. This too is part of responsible AI.</p>
{sandbox('Safety evals run only against your own models and apps in a test environment, by an approved team, with eval data stored securely. Public bug bounty programs, such as those some model makers run, give written permission and rules. Follow them exactly.')}
''', kw=['monitoring', 'safety eval', 'release gate', 'content moderation', 'reviewer wellbeing', 'bug bounty'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Safety training teaches models to say no, and some people try to trick them.</p>',
    '<p>Jailbreak families, input and output classifiers, ASR and over refusal.</p>',
    '<p>Category thresholds, release gates on eval sets, monitoring and account action.</p>',
    '<p>Constitutional classifiers, taxonomy design, alignment research.</p>')}
{grow('Know what a jailbreak is.', 'Measure and layer defences.', 'Build safety systems.')}
<h3>A wrong belief</h3>
<p>&ldquo;A really safe model refuses everything that is somehow delicate.&rdquo; Such a model is not safe. It is useless, and it drives people to places where nobody pays attention at all. A good doctor also talks about poisons, illnesses and death, and they know when and with whom. The aim is to be right in both directions, and this is much more difficult than saying no.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Explain to somebody why a smoke detector that never goes off is as bad as one that goes off all the time. Then name the two rates. If you can do this, you will understand any report on the safety of a model.</p>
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
