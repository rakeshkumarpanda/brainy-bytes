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
<h3>The safe that stands in the thief&rsquo;s living room</h3>
<p>A bank keeps its safe in the cellar, with guards in front of it. If somebody wants to get at it, they have to get past the guards first. Now imagine that the bank gave every customer a copy of the safe to take home. Each of them could try things out in peace, with a drill and all the time in the world.</p>
<p>A model on a server is the safe in the cellar. A model in an app is the copy in the living room. Whoever has installed the app has the file. This is not a mistake in your work. It lies in the nature of the matter, and you have to plan with it.</p>
<p>In a study from 2021 researchers looked at tens of thousands of Android apps. Many of the models in them lay there without any protection. Anybody could have copied them.</p>
{table(['Risk', 'In plain words', 'Main defences'], [
    ['Model theft', 'Someone copies the model file out of the app', 'Encryption at rest, keeping key parts server side, licence terms, watermarking'],
    ['Tampering', 'The file or runtime is changed to give wrong answers', 'Signed models, hash checks, integrity checks of the app and device'],
    ['Adversarial inputs', 'Odd looking inputs, such as a sticker, fool the model', 'Robust training, input checks, sensor fusion, human review for high stakes'],
    ['Privacy leaks', 'Answers reveal facts about training data', 'Differential privacy, limit output detail, avoid training on secrets'],
    ['Supply chain', 'A poisoned pretrained model or library is used', 'Trusted sources, hashes, scanning, software bills of materials']])}
<h3>Five worries and what they mean for you</h3>
<p>Go through the table and ask yourself with each line, &ldquo;Would that be bad for my product?&rdquo;</p>
<p>Model theft: a rival takes your model instead of training one. For a filter with funny ears this does not matter. For a model on which ten people worked for two years, it does. Tampering: somebody exchanges the file. With a game this is a nuisance, with a door lock it is dangerous. Adversarial inputs: something is held in front of the camera that is made to confuse it. Privacy leaks: the answers give away something about the people in the training data. And supply chain: you have downloaded a model from the internet that somebody had prepared beforehand.</p>
<p>You do not have to do the same against all five. A plant recogniser needs hashes and otherwise hardly anything. A model that opens doors needs nearly everything. The right amount of protection depends on what happens if it goes wrong.</p>
<p>In this chapter we look at everything from the side of the defender. How attacks are carried out in detail is not taught here. In order to protect a house you need to know that windows can be broken. You need not learn how to do it.</p>
{see('ai-security', 'as-extract', 'Model extraction and theft', 'The AI Security subject covers these threats and their defences in depth.')}
<h3>How to find out what is worth protecting</h3>
<p>Take a sheet of paper and draw three columns. On the left, what do I have? The model file, the training data, the keys, the answers. In the middle, who could want it, and why? A rival, somebody who is bored, somebody who wants to get into the house. On the right, what would be the damage?</p>
<p>With a plant recogniser this sheet is finished after five minutes, and there is hardly anything on the right. With a door lock you will sit over it for an hour. This is called a threat model, and it is the cheapest piece of security that there is. Without it people protect what is easy to protect. They encrypt the model and forget that the door also opens if somebody holds up a photo.</p>
''', kw=['model theft', 'tampering', 'adversarial input', 'adversarial patch', 'privacy leak', 'supply chain', 'threat model', 'OWASP ML Top 10'])

K.lesson('protect', 'Protecting the model file', f'''
<h3>The seal on the medicine</h3>
<p>If you buy medicine, there is a small seal on the box. If it is broken, you do not take it. In addition there is a number with which the pharmacist can check whether the box really comes from the manufacturer. These are two different questions. The first: has anything been damaged or opened? The second: who does it come from?</p>
<p>For a model file there is exactly this. The hash is the answer to the first question. From the whole file one calculates a short number with 64 characters, a fingerprint. If a single bit changes, the number becomes completely different. The app compares it with the one it expects.</p>
<p>But a hash alone is not enough. Somebody who can exchange the file can perhaps exchange the expected number too. This is what the second one is for, the signature. On your build server there is a secret key. With it you sign the file. In the app there is only the matching public key. With this one can check a signature and cannot make one. So nobody can forge it, even if they take the app apart completely.</p>
{run('verify')}
<p>In the program first the original passes. Then a single byte is changed, the last one, and the answer is &ldquo;refuse&rdquo;. For simplicity a common secret key is used here. In the comment it says that real systems take a pair of keys. The reason is what you have just read: a secret key inside the app would not be secret.</p>
{viz('eaguard')}
<p>The animation goes through a whole day in eight steps. With &ldquo;Normal day&rdquo; everything passes. With &ldquo;File damaged in download&rdquo; the hash stops it. With &ldquo;File and its hash replaced&rdquo; the hash is fooled, and the signature catches it. So here you see why one needs both. The further cases concern the input and the uncertain answer, and we will come to these.</p>
<h3>If the model is valuable</h3>
<p>You can encrypt the file. Core ML offers this for iPhones, and Apple looks after the keys. On other systems you decrypt it only into the memory and never write it to the storage in readable form.</p>
<p>But be honest with yourself. In order to calculate, the telephone needs the numbers in plain form. So somebody who has the device and enough patience will get them. Encryption is a fence and not a wall. It keeps out the 99 per cent who are only passing by.</p>
<p>If something must never fall into other hands, do not deliver it. Let the small, ordinary part run on the device and the valuable one on the server. And use what lawyers offer: terms of use, and a hidden mark in the model by which you can recognise it if it turns up elsewhere.</p>
{gotcha('Hard coding the signing key inside the app. Anyone who unpacks the app gets the key and can sign their own models. Sign on the build server with a private key, and ship only the public key.')}
''', kw=['hash', 'SHA-256', 'signature', 'code signing', 'model encryption', 'Core ML encryption', 'private key', 'public key'])

K.lesson('device', 'Trusting the device and the runtime', f'''
<h3>A true letter in a false house</h3>
<p>Your model is genuine and undamaged. But what about the telephone on which it is running? Perhaps somebody has changed the operating system so that every answer is replaced by &ldquo;yes&rdquo;. Then the best signature is of no use.</p>
<p>For this telephones have help built in. In the chip there is a small separate room with its own lock. On Apple devices it is called the Secure Enclave, on many others TrustZone. Keys are kept in it, and not even the operating system can look inside. It can only ask, &ldquo;Please sign this,&rdquo; and gets the result back through a slit.</p>
<p>And there is a kind of identity check. Your server asks, &ldquo;Is this a genuine telephone with my genuine app?&rdquo; The answer comes signed by the manufacturer of the system. This is called attestation, on Android it is the Play Integrity API. You ask before you send out something valuable, or before you believe an important result.</p>
{steps('A layered defence for an edge model', [
    'Get models and libraries only from trusted sources, and record their hashes.',
    'Sign models on the build server, check the signature on the device before loading.',
    'Encrypt valuable models at rest, keep keys in hardware backed storage.',
    'Check the app and device with attestation before sending sensitive models.',
    'Validate inputs, and handle low confidence outputs carefully.',
    'Update runtimes, and monitor for odd patterns in telemetry.'])}
<h3>Several thin layers</h3>
<p>Look at the six steps. None of them is perfect. A signature does not help against a changed telephone. The identity check does not help against a sticker in front of the camera. But somebody who wants to do harm would have to overcome all of them, and one after another. This is called layered defence. Think of winter clothing: a vest, a shirt, a pullover, a jacket. None of these alone keeps you warm.</p>
<p>The first step is the cheapest and the one that is most often left out. Where did you get the model from which you started? From the official page of the maker, or from a copy that somebody uploaded with a similar name? Write down the source and the hash. Some old file formats can even contain program code that is executed when loading. So prefer formats that can only contain numbers, such as ONNX or safetensors.</p>
<p>And the last step. A runtime is a program like any other, and mistakes are found in it from time to time. If you have been delivering the same version for two years, then you are also delivering all the mistakes that have become known since then. So put it on your calendar: update every three months.</p>
<h3>If something has happened all the same</h3>
<p>One day you will learn that something is wrong with a version that has been delivered. Perhaps a library contained a mistake. What do you do in the first hour? If you only begin to think about this then, it will be a long hour.</p>
<p>So prepare three things. A switch on the server with which you can tell the app, &ldquo;Do not use the local model, take the simple rule instead.&rdquo; The old version, which is still on the device. And a list of who has which version, so that you know whether it concerns 200 people or 2 million. With these three things a bad evening does not turn into a bad month.</p>
''', kw=['trusted execution environment', 'TrustZone', 'Secure Enclave', 'attestation', 'Play Integrity', 'runtime updates', 'defence in depth'])

K.lesson('robust', 'Robust behaviour in the real world', f'''
<h3>Rain is not an attacker</h3>
<p>Not everything that confuses a model is meant badly. Rain on the lens. A child holding the telephone upside down. A new camera with different colours. For the model it makes no difference whether somebody wants to deceive it or whether it is just raining. This is why the same precautions help against both.</p>
<p>The first precaution stands before the model. Does the input make sense at all? Does it have the right size? Are all values in the permitted range?</p>
{run('guard')}
<p>In the program the second picture consists of nothing but sevens, although the values should lie between 0 and 1. Perhaps the camera is broken, perhaps somebody forgot to divide. Without this check the model would answer all the same, with a class and a high percentage. A model never says, &ldquo;What sort of thing is this?&rdquo; You have to ask that in its place.</p>
<p>The second precaution stands behind it. With 0.92 the app acts. With 0.40, 0.35 and 0.25 it does not, but asks. It would also have been possible simply to take the largest number. But 0.40 means that it is more likely to be wrong than right.</p>
<h3>Never let one alone decide</h3>
<p>If it gets serious, a third one is added: nobody decides alone. A car does not look only with the camera but also with radar. A sticker on a road sign may fool the camera, and the radar and the map still know what is there. A device that finds skin cancer makes a suggestion, and a doctor decides.</p>
<p>You can also use common sense as a rule. If the model reads &ldquo;speed limit 120&rdquo; and the car is in the middle of a town according to the map, then something is wrong. Such rules are three lines long and catch the mistakes about which one would otherwise read in the newspaper.</p>
<h3>Practise with bad weather</h3>
<p>And finally: show the model the bad weather already during training. Take your pictures and make them darker, blurred, tilted, partly covered. This is called augmentation. A model that has only ever seen clean pictures is like somebody who has learned to drive only on sunny Sundays.</p>
<p>Then test exactly this. Make a small collection of difficult pictures, 100 are enough: rain, night, backlight, fingers in front of the lens. Each new version has to pass this collection too. If the average rises by one point and the result on the bad weather falls by ten, then the new version is not better.</p>
{see('ai-security', 'as-evasion', 'Evasion and robustness', 'The AI Security subject explains robust training and testing.')}
''', kw=['robustness', 'input validation', 'confidence', 'sensor fusion', 'human in the loop', 'data augmentation', 'high stakes'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Models on devices can be copied, changed or fooled.</p>',
    '<p>Hashes, signatures, input checks, confidence handling.</p>',
    '<p>Encryption with hardware keys, attestation, secure update pipelines, threat models, monitoring.</p>',
    '<p>Research on robust models, watermarking and secure hardware for AI.</p>')}
{grow('Know the risks.', 'Ship protected models.', 'Research defences.')}
{deep('why signatures beat secrecy', '<p>Hiding a model only slows a determined attacker. A signature does not hide anything, but it makes any change detectable, because only the holder of the private key can make a valid signature. Integrity is easier to guarantee than secrecy on a device you do not control.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We have encrypted the model, so it is safe.&rdquo; It is harder to copy. Whether the file is genuine, whether the telephone is genuine, whether the picture makes sense, and what happens with an uncertain answer, about all this encryption says nothing. Security is not one lock. It is a habit of asking at every station, &ldquo;What if this is wrong?&rdquo;</p>
''', kw=['beginner', 'expert', 'threat model', 'integrity'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take an app that opens a garage door when it recognises your face. Go through the five lines of the table and write down one sentence for each: how bad would it be, and what would you do about it? Then set the animation to &ldquo;A strange picture&rdquo; and raise the limit to 0.95. Think about what it means for you if it is raining and the door does not recognise you, and what it means if it opens for somebody else. Which of the two mistakes would you rather have? With this question you have arrived at the heart of security.</p>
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
