# Responsible AI 2.1: deepfakes, watermarks and content provenance. Checked against reports of the Arup deepfake video
# call fraud in Hong Kong (February 2024, about 25 million US dollars), the New Hampshire fake presidential robocall
# (January 2024) and the US FCC ruling of February 2024 on AI voices in robocalls, the viral deepfake of an Indian actor
# (November 2023) and the Indian government's advisories that followed, the C2PA specification and Content Credentials
# (coalition formed in 2021), Google DeepMind's SynthID (images August 2023, text watermarking open sourced October 2024),
# EU AI Act Article 50 (applies from 2 August 2026) and the Digital Omnibus changes of 2026, India's IT Amendment Rules
# 2026 on synthetically generated information (in force 20 February 2026), China's labelling measures for AI generated
# content (from 1 September 2025), and the US TAKE IT DOWN Act (signed May 2025). Defence only.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-content')
K = Kit()

K.code('manifest', r'''
# A content credential in miniature: a signed record of who made a file and how, tied to the file's hash
import hashlib, hmac

SIGNING_KEY = b"camera-or-tool-private-key"     # real systems use public key certificates, not a shared secret
image = b"pixels of a picture"

manifest = {"made_by": "ImageTool 3", "ai_generated": True, "hash": hashlib.sha256(image).hexdigest()}
signature = hmac.new(SIGNING_KEY, str(manifest).encode(), "sha256").hexdigest()

def check(img, man, sig):
    if hmac.new(SIGNING_KEY, str(man).encode(), "sha256").hexdigest() != sig:
        return "record was changed"
    if hashlib.sha256(img).hexdigest() != man["hash"]:
        return "picture was changed after signing"
    return "valid: made by " + man["made_by"] + (", AI generated" if man["ai_generated"] else "")

print(check(image, manifest, signature))
print(check(b"edited pixels", manifest, signature))
''')

K.code('watermark', r'''
# A toy text watermark detector: the generator preferred "green" words, so marked text has far more of them
import hashlib

def is_green(word):
    return hashlib.sha256(word.lower().encode()).digest()[0] % 2 == 0   # half of all words are green

def green_share(text):
    words = text.split()
    return sum(is_green(w) for w in words) / len(words)

normal = "the river ran past the old mill and the children watched the boats go by"
print("green share of normal text:", round(green_share(normal), 2))
print("Normal text sits near 0.5. A watermarked generator pushes it well above, which a detector can test.")
''')

K.code('verify', r'''
# The process defence that stopped many deepfake payment frauds: verify on a second, known channel
def approve_payment(request):
    checks = [
        request["amount"] <= 100000 or request["second_approver"],
        request["called_back_on_known_number"],
        not request["urgent_and_secret"],
    ]
    return all(checks)

video_call_request = {"amount": 2500000, "second_approver": False,
                      "called_back_on_known_number": False, "urgent_and_secret": True}
print("pay:", approve_payment(video_call_request))
''')

K.lesson('what', 'What deepfakes are and why they matter', f'''
{talk('A deepfake is a picture, video or voice made or changed by AI to show a real person saying or doing something they never did. The tools are now cheap and good. In February 2024 an employee of the engineering firm Arup in Hong Kong joined a video call with what looked like the chief financial officer and other colleagues. All of them were deepfakes. The employee made transfers worth about 25 million US dollars. In January 2024 voters in New Hampshire received robocalls with a fake voice of the US president telling them not to vote, and in February 2024 the US FCC ruled that AI voices in robocalls fall under existing robocall law. In November 2023 a deepfake video of an Indian actor went viral, and the Indian government issued advisories to platforms.')}
{wwh('Deepfakes are realistic synthetic media of real people. Content provenance and watermarking are ways to show where media came from and whether AI made it.',
     'Deepfakes drive fraud, harassment, especially sexual images made without consent, and election lies, and they make people doubt real evidence too.',
     'Label AI output, attach signed content credentials, add invisible watermarks, use detection with care, and above all build processes that do not trust a face or voice alone.')}
{risk('Once anyone can fake a face or voice, a video call or voice note is no longer proof of who is speaking. The second harm is the “liar’s dividend”: people can dismiss real recordings as fake.')}
''', kw=['deepfakes', 'synthetic media', 'Arup fraud', 'voice cloning', 'election deepfakes', 'liar’s dividend'])

K.lesson('provenance', 'Content credentials and watermarks', f'''
{talk('There are two main ways to mark AI content. Content credentials attach a signed record to a file that says which tool or camera made it and what edits were done. The open C2PA standard, from a coalition founded in 2021 by companies including Adobe, Microsoft, Intel, Arm, the BBC and Truepic, defines how. If anyone changes the file, the signature check fails. Its weakness is that the record lives beside the pixels, so a screenshot or a platform that strips metadata loses it. Invisible watermarks hide a signal inside the pixels, sound or word choices themselves. Google DeepMind’s SynthID marks images since August 2023 and its text watermarking was open sourced in October 2024. Watermarks survive screenshots better but can be weakened by heavy edits, and only the maker’s detector can read them.')}
{viz('ascontent')}
{run('manifest')}
{run('watermark')}
{versus('Two ways to mark AI content', ['Question', 'Content credentials (C2PA)', 'Invisible watermark'], [
    ['Where it lives', 'Signed record attached to the file', 'Inside the pixels, audio or words'],
    ['Survives a screenshot?', 'No, the record is lost', 'Usually yes'],
    ['Shows full history?', 'Yes, tool, time and edits', 'No, only a yes or no signal'],
    ['Who can check it', 'Anyone with a C2PA viewer', 'Usually only the maker’s detector']],
    'Use both. Credentials give rich history, watermarks survive when the record is stripped.')}
''', kw=['C2PA', 'Content Credentials', 'provenance', 'SynthID', 'invisible watermark', 'text watermarking', 'metadata stripping'])

K.lesson('detect', 'Detection, and why process beats it', f'''
{talk('Deepfake detectors look for clues such as odd blinking, lighting or audio artefacts. They help, but they make mistakes, and every new generator removes old clues. Text detectors are especially unreliable and have wrongly accused students of cheating. So the strongest defence for organisations is process. Never move money, change bank details or share secrets on the strength of one call, video or message. Call back on a number you already know, use a second approver for big payments, and agree code words for emergencies with family. These steps stop the fraud even when the fake is perfect.')}
{run('verify')}
{detect([
    ['Urgent, secret request for money on a call', 'Finance process', 'Pause, call back on a known number, second approver'],
    ['Content credential check fails or is missing on “official” media', 'Newsroom and comms checks', 'Treat as unverified until confirmed'],
    ['Sudden spread of a clip of a leader or celebrity', 'Platform trust and safety', 'Check provenance, label, slow sharing'],
    ['Reports of sexual images made without consent', 'Platform reporting tools', 'Remove fast, preserve evidence, support the victim']])}
{note('Never upload a private photo of someone else to a “face swap” or “undress” app. Making or sharing sexual deepfakes of real people is a crime in many countries, including under India’s IT rules and the US TAKE IT DOWN Act.', 'warn')}
''', kw=['deepfake detection', 'callback verification', 'second approver', 'code words', 'false positives', 'NCII'])

K.lesson('law', 'The new labelling laws', f'''
{talk('Many governments now require AI content to be labelled. China’s labelling measures, in force from 1 September 2025, require both visible labels and hidden labels in file metadata. India notified amendments to its IT Rules on 10 February 2026, in force from 20 February 2026. Platforms must label synthetically generated content and carry identifiers in metadata, and they must remove unlawful content within 3 hours of an order, or 2 hours for non consensual intimate images. The EU AI Act, Article 50, applies from 2 August 2026: providers must mark AI output in a machine readable way and deployers must disclose deepfakes. The Digital Omnibus of 2026 gave generative systems already on the market before that date until 2 December 2026 to add marking, and added a ban on AI tools that make non consensual intimate images and child sexual abuse material from 2 December 2026. In the US, the TAKE IT DOWN Act of May 2025 makes platforms remove such images within 48 hours of a valid request.')}
{law([
    ['1 September 2025', 'China: visible and hidden labels on AI generated content'],
    ['19 May 2025', 'US TAKE IT DOWN Act signed: 48 hour removal of non consensual intimate images'],
    ['20 February 2026', 'India IT Amendment Rules: labels and metadata, 3 hour takedown, 2 hours for intimate images'],
    ['2 August 2026', 'EU AI Act Article 50: machine readable marking, deepfake disclosure'],
    ['2 December 2026', 'EU ban on AI tools that make non consensual intimate images or child abuse material']])}
{controls([
    ['Visible label', 'Tells viewers AI made it', 'App and platform interface'],
    ['Content credentials', 'Signed origin and edit history', 'Export step of the tool'],
    ['Invisible watermark', 'Survives screenshots and reposts', 'Inside the generator'],
    ['Takedown process', 'Meets legal hours for removal', 'Trust and safety team'],
    ['Payment verification', 'Stops deepfake fraud regardless of quality', 'Finance process']])}
''', kw=['labelling laws', 'EU AI Act Article 50', 'India IT Rules 2026', 'China labelling measures', 'TAKE IT DOWN Act', 'takedown'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that faces and voices can be faked and checks before trusting. A student understands credentials, watermarks and their limits. A professional builds labelling into products, meets takedown rules and sets up verification processes. An expert works on provenance standards, robust watermarks and policy.')}
{ladder(
    '<p>Faces and voices can be faked. Check through another channel before acting.</p>',
    '<p>Content credentials, invisible watermarks, what survives a screenshot.</p>',
    '<p>Labelling by design, takedown processes, legal duties in the EU, India, China and the US.</p>',
    '<p>C2PA implementation, watermark robustness research, provenance policy.</p>')}
{grow('Check before you trust.', 'Mark and verify content.', 'Shape provenance standards.')}
{deep('provenance for real photos too', '<p>Labelling AI content only helps if real content can also prove itself. Some cameras, such as the Leica M11-P from 2023, sign photos with content credentials at capture, and news organisations are adopting them so readers can check that a photo is genuine.</p>')}
''', kw=['beginner', 'expert', 'camera provenance'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Harm</b>: fraud (Arup, about 25 million dollars, 2024), election robocalls (2024), sexual images without consent, the liar’s dividend.',
    '<b>Mark</b>: C2PA content credentials (signed history, lost on screenshot) and invisible watermarks such as SynthID (survive more, single signal).',
    '<b>Detect</b>: detectors help but err. Process wins: call back, second approver, code words.',
    '<b>Law</b>: China (September 2025), US TAKE IT DOWN (May 2025), India IT Rules (February 2026), EU Article 50 (August 2026).',
    '<b>Practice</b>: label, sign, watermark, remove fast, verify payments.'],
    'Responsible AI in practice 2.2: human oversight.')}
{files('Two tasks: check a content record and decide when a payment needs a callback.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A deepfake is', ['A fake bank', 'Synthetic media showing a real person doing or saying something they did not', 'A virus', 'A firewall'], 1, 'Fake face or voice.', 'Made with AI.')
K.quiz('e', 'Before paying after a video call request, you should', ['Pay quickly', 'Call back on a number you already know', 'Reply to the same call', 'Ask the caller if they are real'], 1, 'Second channel.', 'Arup, 2024.')
K.quiz('e', 'C2PA content credentials', ['Hide viruses', 'Attach a signed record of who made a file and how', 'Compress video', 'Delete metadata'], 1, 'Signed history.', 'Coalition formed 2021.')
K.quiz('m', 'What usually removes C2PA credentials?', ['Opening the file', 'A screenshot or a platform that strips metadata', 'Zooming in', 'Printing the name'], 1, 'Record beside the pixels.', 'Use watermarks too.')
K.quiz('m', 'SynthID is', ['A password manager', 'Google DeepMind’s invisible watermark for AI content', 'A camera', 'A law'], 1, 'Watermark.', 'Text version open sourced October 2024.')
K.quiz('m', 'The liar’s dividend means', ['Fraud profits', 'Real recordings can be dismissed as fake', 'Free AI', 'A tax'], 1, 'Doubt spreads.', 'Harms trust in evidence.')
K.quiz('m', 'India’s 2026 IT rule amendments require removal of non consensual intimate images within', ['2 hours', '2 days', '2 weeks', 'Never'], 0, 'Very fast.', 'Other unlawful content in 3 hours on orders.')
K.quiz('h', 'Why are deepfake detectors not enough?', ['They are illegal', 'They make mistakes and each new generator removes old clues', 'They are free', 'They only work on text'], 1, 'Arms race.', 'Process beats detection.')
K.quiz('h', 'EU AI Act Article 50 requires providers to', ['Ban AI', 'Mark AI output in a machine readable way', 'Publish source code', 'Use only open models'], 1, 'Machine readable marks.', 'From 2 August 2026.')
K.quiz('h', 'China’s labelling measures from September 2025 require', ['Only visible labels', 'Visible labels and hidden labels in metadata', 'No labels', 'Only watermarks in audio'], 1, 'Both kinds.', 'Explicit and implicit labels.')
K.quiz('x', 'Interview: you run a social platform. How do you handle AI generated media?', ['Ignore it', 'Read and keep C2PA credentials, check watermarks where detectors exist, show visible labels, let users report deepfakes, remove intimate images and unlawful content within legal hours, keep evidence, and slow the spread of unverified clips of public figures during elections', 'Ban all images', 'Let AI decide everything'], 1, 'Label, verify, remove fast.', 'Laws now set hours.')

K.calc('e', 'A fraud request is for 2,500,000. The policy needs a second approver above 100,000. How many times the limit is it?', '25', 'Divide.', ['2,500,000 / 100,000.', '= 25.', eq('25 times')], check=25)
K.calc('e', 'Half of all words are green. In 20 normal words, how many green words do you expect?', '10', 'Half.', ['20 &times; 0.5.', '= 10.', eq('10')], check=10)
K.calc('m', 'A watermarked text of 200 words has 150 green words. What share is that?', '0.75', 'Divide.', ['150 / 200.', '= 0.75.', eq('0.75, far above 0.5')], check=0.75, tol=0.001)
K.calc('m', 'A takedown order arrives at 14:00. Under India’s 3 hour rule, by what hour must content be removed? Give the hour as a number.', '17', 'Add 3.', ['14 + 3.', '= 17.', eq('17:00')], check=17)
K.calc('h', 'A detector is right 95 percent of the time. Out of 10,000 real videos, how many are wrongly flagged as fake?', '500', '5 percent of them.', ['10,000 &times; 0.05.', '= 500.', eq('500 false alarms')], check=500)
K.calc('h', 'For 200 words, the standard deviation of the green count is the square root of 200 &times; 0.25. Give 2 decimals.', '7.07', 'Square root of 50.', ['200 &times; 0.25 = 50.', '&radic;50.', eq('7.07, so 150 is about 7 deviations above 100')], check=7.07, tol=0.01)

K.assign('record', 'e', 'Check a content record',
         '<p>Write <code>record_status(file_hash, record)</code>. record is a dict with keys "hash" and "signed" (True or False), or None. Return "missing" if record is None, "unsigned" if not signed, "changed" if the hash differs, otherwise "valid".</p>',
         '''
def record_status(file_hash, record):
    # your code here
    pass
''', [('record_status("ab", None)', 'missing'), ('record_status("ab", {"hash": "ab", "signed": False})', 'unsigned'), ('record_status("ab", {"hash": "cd", "signed": True})', 'changed'), ('record_status("ab", {"hash": "ab", "signed": True})', 'valid')],
         '''
def record_status(file_hash, record):
    if record is None:
        return "missing"
    if not record["signed"]:
        return "unsigned"
    if record["hash"] != file_hash:
        return "changed"
    return "valid"
''', 'Check in order: missing, unsigned, changed.', '<p>“Missing” is not proof of a fake. It means unverified.</p>')
K.assign('callback', 'm', 'When does a payment need a callback?',
         '<p>Write <code>needs_callback(amount, new_payee, channel)</code>. Return True if the amount is above 50000, or the payee is new, or the channel is "video" or "voice". Otherwise False.</p>',
         '''
def needs_callback(amount, new_payee, channel):
    # your code here
    pass
''', [('needs_callback(1000, False, "email")', False), ('needs_callback(1000, False, "video")', True), ('needs_callback(60000, False, "email")', True), ('needs_callback(10, True, "portal")', True)],
         '''
def needs_callback(amount, new_payee, channel):
    return amount > 50000 or new_payee or channel in ("video", "voice")
''', 'Combine the three conditions with or.', '<p>Process stops the fraud even when the fake is perfect.</p>')

K.must('Harm', 'Fraud (Arup, about 25 million US dollars, February 2024), election robocalls (January 2024), sexual images without consent, the liar’s dividend.')
K.must('Mark', 'C2PA content credentials (signed history, lost on screenshots). Invisible watermarks such as SynthID (August 2023, text October 2024). Use both.')
K.must('Detect', 'Detectors help but err and age. Process wins: call back on known numbers, second approver, code words.')
K.must('Law', 'China labels (1 September 2025), US TAKE IT DOWN Act (May 2025), India IT Rules (20 February 2026), EU Article 50 (2 August 2026), EU ban on NCII and CSAM generators (2 December 2026).')
K.must('Practice', 'Visible labels, credentials at export, watermarks in generators, fast takedown, payment verification.')

T = K.topic(
    slug='as-content', topic='as-content', step=(2, 'Content and people', 'as-r2', 'Marking AI made content, and keeping people in charge of important decisions.', 'Responsible AI in practice'),
    title='Deepfakes, watermarks and content provenance', short='Deepfakes and provenance', badge='2.1', minutes=45,
    lead='How deepfakes cause fraud and harm, how content credentials and invisible watermarks mark AI content and where each fails, why process beats detection, and the new labelling laws in the EU, India, China and the US.',
    desc='deepfakes, synthetic media, voice cloning, Arup deepfake fraud, C2PA, Content Credentials, SynthID, watermarking, provenance, deepfake detection, EU AI Act Article 50, India IT Rules 2026, China AI labelling, TAKE IT DOWN Act, NCII',
    summary='Spot and stop deepfake harm with credentials, watermarks, labels, fast takedown and verification steps.',
    keywords=['deepfakes', 'C2PA', 'watermark', 'labelling laws'],
    recap='<p>A face or a voice is no longer proof. Mark what AI makes, check where media came from, and confirm anything important on a second channel.</p>',
    added='2026-12-03')
