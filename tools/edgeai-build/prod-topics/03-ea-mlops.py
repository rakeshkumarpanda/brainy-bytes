# Production and careers 2.1: edge MLOps. Checked on 2026-12-08 against Google's "Rules of Machine Learning" and
# Sculley et al., "Hidden Technical Debt in Machine Learning Systems" (NeurIPS 2015), the Play for On-device AI pages
# (AI packs, device targeting), Apple's Background Assets docs, the AWS IoT Greengrass V2 and Azure IoT Edge docs
# (components and modules deployed to device fleets), Google Play's staged rollouts help page (release to a percentage
# of users, halt a rollout), the population stability index as used in credit risk monitoring (Yurdakul and Naranjo,
# 2020), and the MLflow model registry docs.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-mlops')
K = Kit()

K.code('compat', r'''
# Which devices can take the new model? Check runtime version, opset, memory and accelerator for each group
fleet = [  # (device group, devices, runtime version, highest opset, free RAM MB, has NPU)
    ("2025 flagships", 120_000, (1, 32), 28, 3000, True),
    ("2023 mid range", 450_000, (1, 20), 21, 900, False),
    ("2021 budget",    200_000, (1, 16), 17, 400, False),
]
model = {"needs_runtime": (1, 18), "opset": 17, "ram_mb": 350, "variants": {"npu": "int8 QDQ", "cpu": "int8 dynamic"}}

for name, n, rt, opset, ram, npu in fleet:
    ok = rt >= model["needs_runtime"] and opset >= model["opset"] and ram >= model["ram_mb"]
    variant = model["variants"]["npu" if npu else "cpu"] if ok else "keep the old model"
    reason = "" if ok else ("runtime too old" if rt < model["needs_runtime"] else "opset" if opset < model["opset"] else "not enough RAM")
    print(f"{name:15s} {n:7,d} devices -> {variant} {reason}")
''')

K.code('psi', r'''
# Is the world drifting? Compare the share of inputs in each bin now with the share at launch (PSI)
import numpy as np

def psi(expected, actual):
    e, a = np.array(expected), np.array(actual)
    return float(np.sum((a - e) * np.log(a / e)))

launch = [0.10, 0.20, 0.40, 0.20, 0.10]                  # brightness of camera frames at launch, in 5 bins
for name, now in [("same as launch", [0.11, 0.19, 0.40, 0.20, 0.10]),
                  ("winter, darker", [0.20, 0.30, 0.30, 0.15, 0.05]),
                  ("new phone camera", [0.02, 0.08, 0.30, 0.35, 0.25])]:
    v = psi(launch, now)
    flag = "stable" if v < 0.1 else "watch" if v < 0.25 else "investigate"
    print(f"{name:17s} PSI {v:.3f} -> {flag}")
''')

K.code('rollout', r'''
# A staged rollout that stops itself when the new model crashes or slows down too often
stages = [0.01, 0.05, 0.20, 0.50, 1.00]
baseline_crash, baseline_ms = 0.002, 18.0
observed = [(0.002, 18.5), (0.0025, 18.9), (0.009, 19.2)]   # what telemetry showed at each stage

for share, (crash, ms) in zip(stages, observed):
    ok = crash <= baseline_crash * 1.5 and ms <= baseline_ms * 1.1
    print(f"{share:5.0%} of devices: crash rate {crash:.2%}, median {ms} ms -> {'continue' if ok else 'HALT and roll back'}")
    if not ok:
        break
''')

K.lesson('what', 'What changes when models live on devices', f'''
<h3>A letter to a million houses</h3>
<p>If you find a mistake on your website, you correct it, and one second later it is right for everybody. If you have printed a letter with a mistake and posted it to a million houses, you cannot fetch it back. You can only send a second one and hope that it is read.</p>
<p>A model on a server is the website. A model on a million telephones is the letter.</p>
<p>MLOps is the craft of delivering models reliably, observing them and improving them. For servers there are many books about it. On devices almost everything is different, and more difficult.</p>
{wwh('Edge MLOps is the practice of versioning, packaging, delivering, monitoring and updating models on fleets of devices.',
     'Without it, a single bad model can break many devices, and you cannot tell whether models still work in the field.',
     'A registry with versions and per device variants, compatibility checks, staged rollouts with automatic halts, privacy safe telemetry, drift checks and fast rollback.')}
{versus('Cloud MLOps', 'Edge MLOps', [
    ('One environment you control', 'Many device types, chips and runtime versions'),
    ('Instant updates and rollback', 'Downloads that take days to reach everyone'),
    ('Full logs of inputs and outputs', 'Only privacy safe, aggregated telemetry'),
    ('Scale servers up', 'Fixed memory, battery and heat on each device')])}
<h3>What makes it so difficult</h3>
<p>Think of what is out there. New telephones and ones that are six years old. Some have an NPU, others do not. Some have the newest version of your app, others one from last year, because they never update. Some are switched off and in a drawer, and they will come back in three months. And you cannot see any of them.</p>
<p>Now you send a new model. On 99 per cent of the devices it runs well. On one certain telephone with one certain version it crashes. This one per cent are 10,000 people, and they write one star in the store.</p>
<p>The aim of this chapter is that such a thing is noticed when it concerns 100 people. The best sign of good edge MLOps is that it is boring. New versions go out, and nobody talks about them.</p>
<h3>The life of a model in six stations</h3>
<p>It helps to know the whole circle once. Collect: examples from real life, with permission. Train: a new version. Check: accuracy, speed, memory, on real devices. Pack: versions for the different groups, a label, a signature. Deliver: in stages. Observe: numbers come back, and from these you learn what you have to collect next. Then it starts again from the beginning.</p>
<p>In many teams the first four are done with great care, and the last two happen somehow. On the edge it is just the other way round: the last two decide whether it goes well. A mediocre model that is delivered cleanly and is improved every month will overtake a brilliant one that nobody dares to touch any more.</p>
''', kw=['MLOps', 'edge MLOps', 'fleet', 'device types', 'versioning', 'deployment', 'monitoring'])

K.lesson('package', 'Versions, variants and compatibility', f'''
<h3>The label on the jam jar</h3>
<p>In a grandmother&rsquo;s cellar there were 200 jars. On each was a label: strawberry, June, from the upper garden, little sugar. If one went bad, she knew at once which others came from the same day. Without labels she would have had to throw everything away.</p>
<p>Every model that you deliver needs such a label. In half a year a customer calls: &ldquo;It has been worse since March.&rdquo; If you do not know what went out in March, with which data and with which settings, then you can only guess.</p>
{table(['Record for each model version', 'Why'], [
    ['Data and code version', 'To reproduce or fix it later'],
    ['Export settings, opset, runtime version', 'To know which devices can load it'],
    ['Variants per hardware', 'NPU, GPU and CPU paths differ'],
    ['Size, accuracy, latency and energy on reference devices', 'To compare with the old model'],
    ['File hash and signature', 'To check it on the device before use']])}
<p>Let us take the second line. A file was made with opset 21. An old version of the runtime on the telephone only knows up to 18. The file will not load. If it says on the label &ldquo;needs at least runtime 1.17&rdquo;, then you can check this before you send it.</p>
<p>The place where all of the labels are collected is called a model registry. There are finished programs for this, such as MLflow. For the beginning a table and a folder will do. What matters is that nothing goes out without an entry.</p>
<h3>Not one size for all</h3>
<p>A shoe manufacturer does not send size 42 to everybody. A fleet of devices needs several versions of the same model as well. One for those with an NPU, one for the processor, perhaps a smaller one for the old ones.</p>
{run('compat')}
<p>The program goes through three groups. The new flagships get the int8 version for the NPU. The middle class of 2023 gets the dynamic version for the processor. And the 200,000 cheap ones from 2021 keep the old model, since their runtime is too old. This last line is important. It does not say &ldquo;error&rdquo;. It says, &ldquo;Leave them alone, they have something that works.&rdquo; An old model that runs is better than a new one that crashes.</p>
<p>A word of warning about variety. Each version has to be tested. With three versions and ten kinds of devices this is 30 tests per delivery. So do not make a tailor-made one for everybody. Two or three are enough for almost all fleets.</p>
<h3>A test bench with real telephones</h3>
<p>How do you check a version before it goes out? With a shelf. On it lie eight telephones: two new ones, three of medium age, two old ones, and one that has caused trouble before. All of them are connected to a computer. For every new version the computer does the same: install the model, send 200 test pictures through, compare the answers, measure time and memory, and write everything into a table. This takes 20 minutes, and nobody has to press anything.</p>
<p>If you do not want to buy telephones, you can rent them by the hour from services that have hundreds of them in a room. This is good for rare models. But keep at least your two weakest on your own desk. You have to hold in your hand once what your users hold in theirs.</p>
''', kw=['model registry', 'MLflow', 'model version', 'variants', 'compatibility matrix', 'opset', 'runtime version', 'reference devices'])

K.lesson('rollout', 'Staged rollouts and rollback', f'''
<h3>One toe in the water</h3>
<p>Before you jump into a lake, you put a toe in. If it is ice cold, you have lost nothing. A staged rollout is exactly this. First 1 per cent of the devices. Then you wait and look. If all is well, 5, then 20, then 50, then everybody.</p>
{viz('earollout')}
<p>In the animation a million devices are involved. With the first suggestion everything goes well, step by step up to 100 per cent. With the second the new model crashes on 0.9 per cent of the devices per day. At the first stage these are 10,000 devices, so 90 crashes. The rule stops it at once. Without stages it would have been 9,000 crashes on the first day. The third is interesting as well: it does not crash, it is only slower. Nobody would write a complaint about this. But the rule notices.</p>
{run('rollout')}
<p>In this program the trouble only appears at the third stage. At 1 per cent everything is fine, at 5 it is 0.25, slightly more, and at 20 suddenly 0.90. Why so late? Because at first mainly people with new telephones were included, who install updates immediately. The old ones only came with the large group. So make sure that already in the first per cent all kinds of devices are represented.</p>
<h3>Set the rules beforehand</h3>
<p>Notice what the program does when it stops. It does not ask anybody. The limits were set before the start: a crash rate above 0.3 per cent, or a median more than 10 per cent slower. If one only discusses it on Friday evening, somebody will say, &ldquo;Let us wait until Monday, it will surely settle down.&rdquo;</p>
<p>How long should one wait at each stage? At least one full day, since people use their telephones differently in the evening from the morning. Better two or three, with a weekend included. Some problems, such as an empty battery, only show up after hours.</p>
<p>And the way back has to be prepared. The old model stays on the device until the new one has proved itself. Then going back is a switch, and it does not need any download. Try out this switch before you need it. A parachute that nobody has ever opened is only a rucksack.</p>
{gotcha('Comparing the new model on 1 percent of devices with the old model on everyone else. The first 1 percent are often newer phones or keen users. Compare against a matching control group, picked at random from the same population.')}
''', kw=['staged rollout', 'canary', 'halt', 'rollback', 'control group', 'A/B test', 'shadow mode', 'AWS IoT Greengrass', 'Azure IoT Edge'])

K.lesson('monitor', 'Monitoring without seeing the data', f'''
<h3>A doctor who may only ask by telephone</h3>
<p>A doctor has to look after somebody and is not allowed to see them, only to telephone. &ldquo;Do you have a temperature? How is your appetite? Is it worse than yesterday?&rdquo; With good questions one can find out a surprising amount.</p>
<p>You are not allowed to see what your users photograph or write. So ask for numbers. There are three kinds.</p>
<p>The first is about health: does it load, does it crash, how long does it take, how hot does it become? The second is about behaviour: how often is the model unsure, how often does it ask the cloud, how are the answers distributed? If &ldquo;cat&rdquo; was 8 per cent of all answers for months and is suddenly 30, then either there are a lot of new cats or something has broken. The third is about the input, but only as a summary: how bright are the pictures on average? How loud is the sound?</p>
<h3>Has the world changed</h3>
<p>A model learned from pictures that were taken in summer. Now it is November. The pictures are darker. Nobody has changed anything about the model, and all the same it gets worse, because the world has moved. This is called drift.</p>
{fx('Population stability index', 'PSI = &Sigma;<sub>i</sub> (a<sub>i</sub> - e<sub>i</sub>) &middot; ln( ' + frac('a<sub>i</sub>', 'e<sub>i</sub>') + ' )', 'e: shares at launch, a: shares now, over the same bins.', key=True)}
<p>With the PSI you can measure it. You divide the brightness into a few drawers, for example dark, medium and bright, and compare the shares at the beginning with those of today. For each drawer you calculate the difference times the logarithm of the ratio, and add up.</p>
<p>By hand, with two drawers: at the start 50 and 50 per cent. Today 70 dark and 30 bright. (0.7 − 0.5) × ln(1.4) = 0.2 × 0.336 = 0.067. (0.3 − 0.5) × ln(0.6) = −0.2 × −0.511 = 0.102. Together 0.17. So this is in the range &ldquo;keep an eye on it&rdquo;.</p>
{run('psi')}
<p>The program has three cases. Like at the beginning: 0.001, nothing. Winter: 0.188, observe. A new telephone with a different camera: 0.489, have a look. The last case is typical. Nobody did anything wrong. A manufacturer brought out a new telephone whose pictures are brighter, and your model has never seen anything like it.</p>
<p>A high value does not mean that the model is bad. It means: the input is different from before, so check. For this you need a few new examples with the right answers. Ask people who agree to it, or have your own testers take pictures.</p>
<h3>A sheet of paper for the day after tomorrow</h3>
<p>At the end write a single page. Who receives the alarm? How do I stop a rollout? How do I go back? Where does it say which version is where? In good times nobody reads this page. At three in the morning somebody who has been with you for only two weeks will be very grateful for it.</p>
{see('ai-security', 'as-monitor', 'Monitoring AI systems', 'The AI Security subject covers monitoring for attacks and misuse.')}
<h3>How many numbers may you ask for</h3>
<p>Every number that you collect should have a purpose. Before you add one, write down what you will do if it rises. If you cannot think of anything, leave it out.</p>
<p>And be careful with small groups. &ldquo;Crash rate for the telephone X in the town Y at 3 o&rsquo;clock&rdquo; can come down to a single person. So only report groups with at least 50 or 100 devices, and round. Send the numbers together once a day and not at once, so that nobody can see when somebody was awake. This is good for the battery as well.</p>
<p>Tell people openly what you count, and give them a switch to turn it off. Experience shows that few people use it if the explanation is honest. If you lose 5 per cent of the reports because of this, you still have 95 per cent, and that is easily enough for all the statistics in this chapter.</p>
''', kw=['telemetry', 'monitoring', 'drift', 'data drift', 'population stability index', 'PSI', 'histograms', 'privacy safe', 'confidence monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Ship a model with the app.</p>',
    '<p>Versions, variants, compatibility, staged rollouts.</p>',
    '<p>Registries, automatic halt rules, privacy safe telemetry, drift detection, rollback, control groups.</p>',
    '<p>Fleet platforms for many teams and products.</p>')}
{grow('Ship it.', 'Run it safely on a fleet.', 'Build fleet platforms.')}
{deep('why rollouts take so long on the edge', '<p>Devices download only when online, charging or on Wi-Fi, and users update apps at their own pace. A model can take weeks to reach most of a fleet. So rollout plans must allow for slow arrival, and the app must work with several model versions at once.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We tested it on ten telephones, so it can go out.&rdquo; There are thousands of different models out there, in combinations that you do not own and do not even know. The ten telephones show that it is not broken in principle. Whether it is right for everybody is shown only by the first per cent. This is why the first per cent is a part of testing and not of celebrating.</p>
''', kw=['beginner', 'expert', 'fleet platform'])

K.lesson('recap', 'Chapter summary', f'''
<p>You have 2 million devices. The old model crashes on 0.1 per cent per day. Set down your stages, your waiting time and your two rules for stopping. Then calculate: the new one crashes on 1 per cent. How many crashes are there on the first day if you begin with 1 per cent of the devices? 20,000 × 0.01 = 200. And without stages? 20,000. The difference is 19,800 annoyed people, and all it costs you is a few days of patience.</p>
{recap([
    '<b>Edge MLOps</b>: many device types, slow updates, no raw data, fixed resources.',
    '<b>Package</b>: versions in a registry, variants per hardware, compatibility checks per device group.',
    '<b>Rollout</b>: 1, 5, 20, 50, 100 percent with automatic halt rules and a control group. Keep the old model for rollback.',
    '<b>Monitor</b>: health, model and input signals as privacy safe aggregates. PSI for drift.'],
    'Production and careers 2.2: securing models on devices.')}
{files('Two tasks: PSI and a rollout gate.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A staged rollout means', ['Shipping to everyone at once', 'Shipping to a small share first and widening while watching', 'Never shipping', 'Shipping only on Fridays'], 1, 'Gradual.', '1, 5, 20, 50, 100 percent.')
K.quiz('e', 'A model registry stores', ['User photos', 'Model versions with their data, settings and results', 'App icons', 'Passwords'], 1, 'Records.', 'For reproducing and comparing.')
K.quiz('e', 'Rollback means', ['Training again', 'Switching devices back to the previous model', 'Deleting the app', 'Adding data'], 1, 'Go back.', 'Keep the old model.')
K.quiz('m', 'Why ship different model variants?', ['For fun', 'Devices differ: NPU, GPU or CPU, memory and runtime versions', 'To confuse users', 'It is required by law'], 1, 'Hardware differs.', 'Best per group.')
K.quiz('m', 'A device group has a runtime too old for the new opset. You', ['Force the update', 'Keep the old model for that group', 'Crash the app', 'Send raw data'], 1, 'Compatibility.', 'Never ship what cannot load.')
K.quiz('m', 'PSI measures', ['Battery', 'How much a distribution has shifted from a reference', 'Model size', 'Latency'], 1, 'Drift.', 'Above 0.25 needs a look.')
K.quiz('m', 'Telemetry from devices should be', ['Raw inputs', 'Privacy safe aggregates such as rates and histograms', 'Screenshots', 'Nothing'], 1, 'Aggregates.', 'Respect privacy.')
K.quiz('h', 'Why use a random control group during rollout?', ['To save money', 'Early adopters differ, so compare like with like', 'To slow down', 'Stores require it'], 1, 'Fair comparison.', 'Random split.')
K.quiz('h', 'Automatic halt rules should be set', ['After problems appear', 'Before the rollout starts', 'Never', 'By users'], 1, 'In advance.', 'No arguing during an incident.')
K.quiz('h', 'Rollouts on the edge take weeks because', ['Servers are slow', 'Devices download only when online or charging and users update slowly', 'Models are big', 'Stores are closed'], 1, 'Device behaviour.', 'Plan for many versions.')
K.quiz('x', 'Interview: a new int8 model raised crash reports on some phones after a 5 percent rollout. What do you do?', ['Push to 100 percent', 'Halt, roll back the affected group, find the common factor (chip, runtime, memory), reproduce on a reference device, fix or exclude that group, add a compatibility check, then resume with a control group', 'Delete telemetry', 'Retrain from scratch'], 1, 'Halt, isolate, fix, guard.', 'Then resume carefully.')

K.calc('e', '1 percent of 2,000,000 devices is how many?', '20000', '2e6 &times; 0.01.', ['1 percent.', '2,000,000 / 100.', eq('20,000 devices')], check=20000)
K.calc('e', 'Baseline crash rate 0.2 percent. Halt rule: 1.5 times baseline. Halt above what percent? (1 decimal)', '0.3', '0.2 &times; 1.5.', ['Baseline 0.2.', '&times; 1.5.', eq('0.3 percent')], check=0.3)
K.calc('m', 'Baseline median 18 ms, halt above plus 10 percent. Limit in ms? (1 decimal)', '19.8', '18 &times; 1.1.', ['10 percent of 18 = 1.8.', '18 + 1.8.', eq('19.8 ms')], check=19.8)
K.calc('m', 'One bin had 10 percent at launch and 20 percent now. Its PSI term? (3 decimals)', '0.069', '(0.2 - 0.1) &times; ln(2).', ['Difference 0.1.', 'ln(0.2 / 0.1) = 0.693.', eq('0.0693')], check=0.0693, tol=0.001)
K.calc('h', 'Another bin: 40 percent to 30 percent. Its PSI term? (3 decimals)', '0.029', '(0.3 - 0.4) &times; ln(0.75).', ['Difference -0.1.', 'ln(0.75) = -0.2877.', eq('0.0288, always positive')], check=0.02877, tol=0.001)
K.calc('h', 'A 40 MB model update to 2,000,000 devices. Total download in TB? (1 TB = 1e6 MB)', '80', '40 &times; 2e6 / 1e6.', ['80,000,000 MB.', 'Divide by 1e6.', eq('80 TB')], check=80)

K.assign('psi', 'e', 'Population stability index',
         '<p>Write <code>psi(e, a)</code> for two lists of shares that each sum to 1 and have no zeros. Return the sum of (a_i - e_i) &times; ln(a_i / e_i), rounded to 3 decimals.</p>',
         '''
import math

def psi(e, a):
    # your code here
    pass
''', [('psi([0.5, 0.5], [0.5, 0.5])', 0.0), ('psi([0.1, 0.9], [0.2, 0.8])', 0.081), ('psi([0.25, 0.25, 0.5], [0.5, 0.25, 0.25])', 0.347)],
         '''
import math

def psi(e, a):
    return round(sum((y - x) * math.log(y / x) for x, y in zip(e, a)), 3)
''', 'Zip and sum.', '<p>Real systems add a tiny number to empty bins to avoid division by zero.</p>')
K.assign('gate', 'm', 'A rollout gate',
         '<p>Write <code>gate(base_crash, base_ms, crash, ms)</code> returning "continue" if crash is at most 1.5 &times; base_crash and ms at most 1.1 &times; base_ms, else "halt".</p>',
         '''
def gate(base_crash, base_ms, crash, ms):
    # your code here
    pass
''', [('gate(0.002, 18.0, 0.0025, 18.9)', 'continue'), ('gate(0.002, 18.0, 0.009, 19.2)', 'halt'), ('gate(0.002, 18.0, 0.002, 20.0)', 'halt')],
         '''
def gate(base_crash, base_ms, crash, ms):
    return "continue" if crash <= base_crash * 1.5 and ms <= base_ms * 1.1 else "halt"
''', 'Two checks, both must pass.', '<p>Write gates down before the rollout.</p>')

K.must('Edge MLOps', 'Fleets of varied devices, slow updates, no raw data, fixed memory, battery and heat.')
K.must('Package', 'Registry (for example MLflow) with data, code, export settings, opset, runtime, metrics, hash. Variants per hardware. Compatibility per device group.')
K.must('Rollout', 'Stages 1, 5, 20, 50, 100 percent. Automatic halts (crash 1.5x, latency +10 percent). Random control group. Keep the old model.')
K.must('Delivery', 'Play AI packs with device targeting, Apple Background Assets, AWS IoT Greengrass, Azure IoT Edge.')
K.must('Monitor', 'Health, model and input signals as aggregates. PSI = sum (a - e) ln(a / e): under 0.1 stable, over 0.25 investigate.')

T = K.topic(
    slug='ea-mlops', topic='ea-mlops', step=(2, 'Operating edge AI', 'ea-p2', 'Shipping, watching and protecting models on fleets of devices.', 'Production and careers'),
    title='Edge MLOps: shipping and watching models on device fleets', short='Edge MLOps', badge='2.1', minutes=45,
    lead='Run models on fleets of devices safely: model records and per hardware variants, compatibility checks, staged rollouts with automatic halts and rollback, delivery systems, and privacy safe monitoring with drift checks such as PSI.',
    desc='edge MLOps, model registry, MLflow, versioning, variants, compatibility, staged rollout, canary, rollback, control group, telemetry, drift, population stability index, AWS IoT Greengrass, Azure IoT Edge, Play AI packs',
    summary='Registry, variants, staged rollouts, telemetry and PSI drift.',
    keywords=['edge MLOps', 'staged rollout', 'drift', 'PSI'],
    recap='<p>Record every model version, ship each device group a variant it can run, roll out in stages with automatic halts, and watch privacy safe signals for drift.</p>',
    added='2026-12-08')
