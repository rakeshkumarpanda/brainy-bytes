# Production and careers 2.2: securing models on devices (defence only). Checked on 2026-12-08 against the OWASP
# Machine Learning Security Top 10 (2023 draft list: input manipulation, data poisoning, model inversion, membership
# inference, model theft, AI supply chain attacks, transfer learning attack, model skewing, output integrity, model
# poisoning), MITRE ATLAS, Brown et al., "Adversarial Patch" (2017), Sun et al., "Mind Your Weight(s): A Large-scale
# Study on Insufficient Machine Learning Model Protection in Mobile Apps" (USENIX Security 2021), Arm TrustZone and
# Apple Secure Enclave overviews, Core ML model encryption docs, the Android Play Integrity API docs, and Python's hmac
# and hashlib docs. It names attacks in plain words and goes deep on defences only.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-security')
K = Kit()

K.code('verify', r'''
# Check a model file before loading it: a hash for corruption, and a keyed signature for tampering
import hashlib, hmac

model_bytes = b"ONNX model bytes would be here" * 100
key = b"secret key kept on the build server"          # real systems use public key signatures instead

sha = hashlib.sha256(model_bytes).hexdigest()
tag = hmac.new(key, model_bytes, hashlib.sha256).hexdigest()

def safe_to_load(data, expected_sha, expected_tag):
    if hashlib.sha256(data).hexdigest() != expected_sha:
        return "refuse: file is corrupted or replaced"
    if not hmac.compare_digest(hmac.new(key, data, hashlib.sha256).hexdigest(), expected_tag):
        return "refuse: signature does not match"
    return "ok: load the model"

print("original:   ", safe_to_load(model_bytes, sha, tag))
tampered = model_bytes[:-1] + b"X"
print("one byte changed:", safe_to_load(tampered, sha, tag))
''')

K.code('guard', r'''
# Guard rails around the model: check inputs are sane and act carefully on low confidence outputs
import numpy as np

def check_input(img):
    if img.shape != (224, 224, 3):
        return "reject: wrong shape"
    if not np.isfinite(img).all() or img.min() < 0 or img.max() > 1:
        return "reject: values outside 0 to 1"
    return "ok"

def act(probs, thr=0.8):
    best = int(np.argmax(probs))
    return f"class {best}" if probs[best] >= thr else "unsure: ask the user or a second check"

print(check_input(np.random.default_rng(0).random((224, 224, 3))))
print(check_input(np.full((224, 224, 3), 7.0)))
print(act(np.array([0.05, 0.92, 0.03])))
print(act(np.array([0.40, 0.35, 0.25])))
''')

K.lesson('threats', 'What can go wrong when the model sits on the device', f'''
{talk('When a model ships inside an app or a gadget, the attacker can hold a copy in their hand. A 2021 study of tens of thousands of Android apps found that many shipped their models with no protection at all, so the models could simply be copied. Someone might also try to change the file so it gives wrong answers, feed it specially crafted inputs such as a printed patch that confuses a camera, or study its answers to learn about the data it was trained on. We name these risks in plain words so we can defend against them. How to carry out attacks is not taught here.')}
{table(['Risk', 'In plain words', 'Main defences'], [
    ['Model theft', 'Someone copies the model file out of the app', 'Encryption at rest, keeping key parts server side, licence terms, watermarking'],
    ['Tampering', 'The file or runtime is changed to give wrong answers', 'Signed models, hash checks, integrity checks of the app and device'],
    ['Adversarial inputs', 'Odd looking inputs, such as a sticker, fool the model', 'Robust training, input checks, sensor fusion, human review for high stakes'],
    ['Privacy leaks', 'Answers reveal facts about training data', 'Differential privacy, limit output detail, avoid training on secrets'],
    ['Supply chain', 'A poisoned pretrained model or library is used', 'Trusted sources, hashes, scanning, software bills of materials']])}
{see('ai-security', 'as-extract', 'Model extraction and theft', 'The AI Security subject covers these threats and their defences in depth.')}
''', kw=['model theft', 'tampering', 'adversarial input', 'adversarial patch', 'privacy leak', 'supply chain', 'threat model', 'OWASP ML Top 10'])

K.lesson('protect', 'Protecting the model file', f'''
{talk('First, check every model before loading it. A hash tells you the file is not corrupted. A signature, made on your build server with a private key and checked on the device with the public key, tells you nobody changed it. Second, if the model is valuable, encrypt it at rest: Core ML can encrypt models with keys managed by Apple, and on other platforms you can decrypt into memory only. Remember the honest truth: a determined attacker with the device can eventually read anything that runs on it. So keep the most valuable parts, such as the biggest model or the business rules, on the server when that matters, and use legal protection too.')}
{run('verify')}
{viz('eaguard')}
{gotcha('Hard coding the signing key inside the app. Anyone who unpacks the app gets the key and can sign their own models. Sign on the build server with a private key, and ship only the public key.')}
''', kw=['hash', 'SHA-256', 'signature', 'code signing', 'model encryption', 'Core ML encryption', 'private key', 'public key'])

K.lesson('device', 'Trusting the device and the runtime', f'''
{talk('A checked model on a hacked phone can still be misused. Phones offer hardware help. Trusted execution environments, such as Arm TrustZone on many chips and the Secure Enclave on Apple devices, keep keys in a separate protected area. Attestation services, such as the Play Integrity API on Android, let your server ask whether the app and device look genuine before sending a new model or trusting a result. Keep the runtime updated, because runtimes are software with security fixes like any other.')}
{steps('A layered defence for an edge model', [
    'Get models and libraries only from trusted sources, and record their hashes.',
    'Sign models on the build server, check the signature on the device before loading.',
    'Encrypt valuable models at rest, keep keys in hardware backed storage.',
    'Check the app and device with attestation before sending sensitive models.',
    'Validate inputs, and handle low confidence outputs carefully.',
    'Update runtimes, and monitor for odd patterns in telemetry.'])}
''', kw=['trusted execution environment', 'TrustZone', 'Secure Enclave', 'attestation', 'Play Integrity', 'runtime updates', 'defence in depth'])

K.lesson('robust', 'Robust behaviour in the real world', f'''
{talk('Not every odd input is an attack: rain on a lens, a new phone camera or a strange accent can also confuse a model. Good engineering handles both. Check that inputs have the right shape and range. Treat low confidence answers as unsure, and ask the user or a second sensor. For high stakes uses, such as cars or medical devices, never let one model decide alone: combine sensors, add rules, and keep a human in the loop. Robust training with varied and augmented data makes models less fragile.')}
{run('guard')}
{see('ai-security', 'as-evasion', 'Evasion and robustness', 'The AI Security subject explains robust training and testing.')}
''', kw=['robustness', 'input validation', 'confidence', 'sensor fusion', 'human in the loop', 'data augmentation', 'high stakes'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a model in an app can be copied. A student signs and checks model files and validates inputs. A professional builds layered defences with encryption, attestation, secure updates and monitoring, and writes a threat model for each product. An expert researches robust models and hardware security for AI.')}
{ladder(
    '<p>Models on devices can be copied, changed or fooled.</p>',
    '<p>Hashes, signatures, input checks, confidence handling.</p>',
    '<p>Encryption with hardware keys, attestation, secure update pipelines, threat models, monitoring.</p>',
    '<p>Research on robust models, watermarking and secure hardware for AI.</p>')}
{grow('Know the risks.', 'Ship protected models.', 'Research defences.')}
{deep('why signatures beat secrecy', '<p>Hiding a model only slows a determined attacker. A signature does not hide anything, but it makes any change detectable, because only the holder of the private key can make a valid signature. Integrity is easier to guarantee than secrecy on a device you do not control.</p>')}
''', kw=['beginner', 'expert', 'threat model', 'integrity'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Risks</b>: theft, tampering, adversarial inputs, privacy leaks, supply chain.',
    '<b>File protection</b>: hash and signature checks before loading, encryption at rest, keys never in the app.',
    '<b>Device trust</b>: TrustZone and Secure Enclave for keys, attestation such as Play Integrity, updated runtimes.',
    '<b>Robustness</b>: input checks, careful low confidence handling, sensor fusion and humans for high stakes.'],
    'Production and careers 3.1: real world case studies.')}
{files('Two tasks: verify a hash and gate on confidence.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A model shipped inside an app without protection can be', ['Never seen', 'Copied by anyone who unpacks the app', 'Only used online', 'Deleted by the store'], 1, 'In hand.', 'Studies found many unprotected models.')
K.quiz('e', 'A hash of a model file helps you detect', ['Slow speed', 'Corruption or replacement of the file', 'Low battery', 'Bad accuracy'], 1, 'Integrity.', 'Compare before loading.')
K.quiz('e', 'A sticker that fools a camera model is an example of', ['Model theft', 'An adversarial input', 'Federated learning', 'Quantisation'], 1, 'Crafted input.', 'Adversarial patch.')
K.quiz('m', 'Where should the private signing key live?', ['Inside the app', 'On the build server, never shipped', 'In the model file', 'In a public repo'], 1, 'Secret.', 'Ship only the public key.')
K.quiz('m', 'Attestation lets your server check', ['The model accuracy', 'Whether the app and device look genuine', 'The battery level', 'The weather'], 1, 'Play Integrity.', 'Before trusting.')
K.quiz('m', 'TrustZone and Secure Enclave are used to', ['Train models', 'Keep keys in protected hardware areas', 'Speed up Wi-Fi', 'Draw graphics'], 1, 'Hardware security.', 'Keys stay safe.')
K.quiz('m', 'A low confidence answer in a safety app should', ['Be acted on anyway', 'Be treated as unsure and checked another way', 'Be hidden', 'Crash the app'], 1, 'Careful.', 'Ask or double check.')
K.quiz('h', 'Why is integrity easier than secrecy on a device?', ['Devices are offline', 'Anything that runs can eventually be read, but valid signatures cannot be forged without the private key', 'Hashes are secret', 'Encryption is illegal'], 1, 'Signatures.', 'Detect changes.')
K.quiz('h', 'A supply chain defence for pretrained models is', ['Download from any mirror', 'Trusted sources, recorded hashes and scanning', 'Skip checks to save time', 'Rename the file'], 1, 'Provenance.', 'Software bills of materials.')
K.quiz('h', 'hmac.compare_digest is used because', ['It is faster', 'It compares in constant time, so timing does not leak how many characters matched', 'It encrypts', 'It compresses'], 1, 'Timing safe.', 'Good habit.')
K.quiz('x', 'Interview: a company ships a valuable on device model and fears copying and tampering. Plan?', ['Do nothing', 'Threat model first, sign and verify models, encrypt at rest with hardware backed keys, attestation before delivery, keep the most valuable parts server side, licence terms, monitoring, and accept that full secrecy on a device is not possible', 'Hide the file name', 'Make the model bigger'], 1, 'Layers, honesty about limits.', 'Defence in depth.')

K.calc('e', 'A SHA-256 hash has 256 bits. How many hex characters?', '64', '256 / 4.', ['Each hex character is 4 bits.', '256 / 4.', eq('64 characters')], check=64)
K.calc('e', 'An app has 3 models. Each check needs 1 hash and 1 signature. How many checks per start?', '6', '3 &times; 2.', ['Two checks each.', '3 models.', eq('6 checks')], check=6)
K.calc('m', 'Hashing runs at 500 MB per second. Time for a 40 MB model in ms?', '80', '40 / 500 s.', ['0.08 s.', 'In ms.', eq('80 ms, once at start up')], check=80)
K.calc('m', 'A threshold of 0.8: probabilities 0.92, 0.40, 0.85, 0.79. How many are acted on?', '2', 'Count at least 0.8.', ['0.92 yes, 0.40 no.', '0.85 yes, 0.79 no.', eq('2')], check=2)
K.calc('h', 'Out of 10,000 answers, 6 percent are unsure and go to a human. How many per day?', '600', '10,000 &times; 0.06.', ['6 percent.', '10,000 &times; 0.06.', eq('600 reviews')], check=600)
K.calc('h', 'Each review takes 30 seconds. Hours of human work per day?', '5', '600 &times; 30 / 3600.', ['18,000 seconds.', 'Divide by 3,600.', eq('5 hours')], check=5)

K.assign('hashok', 'e', 'Check a hash',
         '<p>Write <code>hash_ok(data, expected)</code> that returns True if the SHA-256 hex digest of the bytes data equals expected.</p>',
         '''
import hashlib

def hash_ok(data, expected):
    # your code here
    pass
''', [('hash_ok(b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', True), ('hash_ok(b"abd", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', False)],
         '''
import hashlib

def hash_ok(data, expected):
    return hashlib.sha256(data).hexdigest() == expected
''', 'hashlib.sha256(...).hexdigest().', '<p>Run this before every model load.</p>')
K.assign('gateconf', 'm', 'Act or ask',
         '<p>Write <code>decide(probs, thr)</code> that returns the index of the largest probability if it is at least thr, else -1 meaning unsure.</p>',
         '''
def decide(probs, thr):
    # your code here
    pass
''', [('decide([0.05, 0.92, 0.03], 0.8)', 1), ('decide([0.4, 0.35, 0.25], 0.8)', -1), ('decide([0.8, 0.2], 0.8)', 0)],
         '''
def decide(probs, thr):
    best = max(range(len(probs)), key=lambda i: probs[i])
    return best if probs[best] >= thr else -1
''', 'Find the best, then compare.', '<p>Unsure answers go to the user or a second check.</p>')

K.must('Risks', 'Model theft, tampering, adversarial inputs, privacy leaks, supply chain. Many apps ship unprotected models (USENIX Security 2021).')
K.must('Integrity', 'SHA-256 hash and a signature checked before loading. Private key on the build server only. compare_digest for tags.')
K.must('Secrecy', 'Encrypt at rest (Core ML encryption), hardware backed keys, keep the most valuable parts server side. Full secrecy on a device is not possible.')
K.must('Device trust', 'TrustZone, Secure Enclave, attestation such as Play Integrity, updated runtimes.')
K.must('Robustness', 'Validate inputs, treat low confidence as unsure, sensor fusion and humans in the loop for high stakes.')

T = K.topic(
    slug='ea-security', topic='ea-security', step=(2, 'Operating edge AI', 'ea-p2', 'Shipping, watching and protecting models on fleets of devices.', 'Production and careers'),
    title='Securing models on devices: integrity, secrecy and robustness', short='Securing edge models', badge='2.2', minutes=40,
    lead='Defend models that sit on devices: the main risks in plain words, hash and signature checks before loading, encryption with hardware backed keys, attestation and trusted execution, and robust handling of odd inputs and low confidence answers.',
    desc='edge AI security, model theft, tampering, adversarial input, supply chain, hash, signature, model encryption, TrustZone, Secure Enclave, attestation, Play Integrity, input validation, robustness, defence in depth',
    summary='Signed and encrypted models, attestation and robust behaviour.',
    keywords=['model security', 'signature', 'attestation', 'robustness'],
    recap='<p>Check every model with a hash and signature, encrypt valuable ones with hardware keys, trust devices through attestation, and handle odd inputs and low confidence carefully.</p>',
    added='2026-12-08')
