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
{talk('MLOps is how teams train, ship, watch and update models reliably. On a server you control one machine and can swap the model in a second. On the edge you have thousands or millions of devices of many types, often offline, with users who may not update the app for months. Some devices are too old for the new runtime, some lack an NPU, some have little memory. You cannot see their data, and a bad model might drain batteries or crash apps across a whole country before you notice. Edge MLOps is about making all of that safe and boring.')}
{wwh('Edge MLOps is the practice of versioning, packaging, delivering, monitoring and updating models on fleets of devices.',
     'Without it, a single bad model can break many devices, and you cannot tell whether models still work in the field.',
     'A registry with versions and per device variants, compatibility checks, staged rollouts with automatic halts, privacy safe telemetry, drift checks and fast rollback.')}
{versus('Cloud MLOps', 'Edge MLOps', [
    ('One environment you control', 'Many device types, chips and runtime versions'),
    ('Instant updates and rollback', 'Downloads that take days to reach everyone'),
    ('Full logs of inputs and outputs', 'Only privacy safe, aggregated telemetry'),
    ('Scale servers up', 'Fixed memory, battery and heat on each device')])}
''', kw=['MLOps', 'edge MLOps', 'fleet', 'device types', 'versioning', 'deployment', 'monitoring'])

K.lesson('package', 'Versions, variants and compatibility', f'''
{talk('Every model you ship gets a version and a record: the training data and code, the export settings, the runtime and opset it needs, its size, accuracy and speed on reference devices. Keep these in a model registry, such as MLflow or your own database. Edge fleets also need variants: an int8 QDQ model for NPUs, a dynamic int8 model for CPUs, maybe a smaller one for old phones. Before a release, check each device group: is its runtime new enough, does it support the opset, is there memory to spare? Ship each group the best variant it can run, and keep the old model for those it cannot.')}
{run('compat')}
{table(['Record for each model version', 'Why'], [
    ['Data and code version', 'To reproduce or fix it later'],
    ['Export settings, opset, runtime version', 'To know which devices can load it'],
    ['Variants per hardware', 'NPU, GPU and CPU paths differ'],
    ['Size, accuracy, latency and energy on reference devices', 'To compare with the old model'],
    ['File hash and signature', 'To check it on the device before use']])}
''', kw=['model registry', 'MLflow', 'model version', 'variants', 'compatibility matrix', 'opset', 'runtime version', 'reference devices'])

K.lesson('rollout', 'Staged rollouts and rollback', f'''
{talk('Never send a new model to every device at once. Start with a small share, such as 1 percent, watch crash rate, speed, battery and any quality signals, and only then widen to 5, 20, 50 and 100 percent. Set rules in advance: if the crash rate rises by half, or the median time by 10 percent, halt automatically. App stores support staged rollouts for apps, and model delivery systems like Play AI packs, Apple Background Assets, AWS IoT Greengrass and Azure IoT Edge let you target groups of devices. Keep the old model on the device until the new one has proved itself, so rollback is one switch.')}
{viz('earollout')}
{run('rollout')}
{gotcha('Comparing the new model on 1 percent of devices with the old model on everyone else. The first 1 percent are often newer phones or keen users. Compare against a matching control group, picked at random from the same population.')}
''', kw=['staged rollout', 'canary', 'halt', 'rollback', 'control group', 'A/B test', 'shadow mode', 'AWS IoT Greengrass', 'Azure IoT Edge'])

K.lesson('monitor', 'Monitoring without seeing the data', f'''
{talk('You usually cannot collect user inputs from devices. So monitor what you can, in a privacy safe way. Health signals: crash rate, load failures, latency, memory, battery and temperature. Model signals: the share of low confidence answers, how often the cloud fallback is used, the distribution of predicted classes. Input signals: simple summaries such as image brightness or audio volume, sent as histograms, not raw data. A drift measure such as the population stability index, PSI, compares today’s histogram with the one at launch. A common rule of thumb: below 0.1 is stable, 0.1 to 0.25 is worth watching, above 0.25 needs a look. Also watch for feedback such as users correcting answers.')}
{fx('Population stability index', 'PSI = &Sigma;<sub>i</sub> (a<sub>i</sub> - e<sub>i</sub>) &middot; ln( ' + frac('a<sub>i</sub>', 'e<sub>i</sub>') + ' )', 'e: shares at launch, a: shares now, over the same bins.', key=True)}
{run('psi')}
{see('ai-security', 'as-monitor', 'Monitoring AI systems', 'The AI Security subject covers monitoring for attacks and misuse.')}
''', kw=['telemetry', 'monitoring', 'drift', 'data drift', 'population stability index', 'PSI', 'histograms', 'privacy safe', 'confidence monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner ships a model inside an app update. A student versions models, checks compatibility and rolls out in stages. A professional runs a whole pipeline from training to fleet with automatic gates, drift monitoring and rollback. An expert builds the platforms that many teams use to manage edge fleets.')}
{ladder(
    '<p>Ship a model with the app.</p>',
    '<p>Versions, variants, compatibility, staged rollouts.</p>',
    '<p>Registries, automatic halt rules, privacy safe telemetry, drift detection, rollback, control groups.</p>',
    '<p>Fleet platforms for many teams and products.</p>')}
{grow('Ship it.', 'Run it safely on a fleet.', 'Build fleet platforms.')}
{deep('why rollouts take so long on the edge', '<p>Devices download only when online, charging or on Wi-Fi, and users update apps at their own pace. A model can take weeks to reach most of a fleet. So rollout plans must allow for slow arrival, and the app must work with several model versions at once.</p>')}
''', kw=['beginner', 'expert', 'fleet platform'])

K.lesson('recap', 'Chapter summary', f'''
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
