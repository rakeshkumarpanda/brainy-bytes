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
<h3>The voice of the grandson</h3>
<p>The telephone rings. &ldquo;Grandma, it&rsquo;s me.&rdquo; It is his voice, his way of speaking, he is crying. He has had an accident and needs money, now, and please do not tell Mum. The grandmother goes to the bank. Her grandson is at school at this moment and does not know anything about it.</p>
<p>In the past somebody needed a good impression and a lot of luck for this trick. Today a short recording from the internet is enough, and a program speaks any sentence with this voice. It is called a deepfake: a picture, a video or a voice in which a real person does or says something that they never did.</p>
{wwh('Deepfakes are realistic synthetic media of real people. Content provenance and watermarking are ways to show where media came from and whether AI made it.',
     'Deepfakes drive fraud, harassment, especially sexual images made without consent, and election lies, and they make people doubt real evidence too.',
     'Label AI output, attach signed content credentials, add invisible watermarks, use detection with care, and above all build processes that do not trust a face or voice alone.')}
<p>At the company Arup in early 2024 it was an entire video conference. An employee had been suspicious at first, because the e-mail beforehand seemed odd to him. Then he saw the head of finance and several colleagues, saw them speak and move, and his doubts were gone. This is the point: seeing dispelled the suspicion. For thousands of years we human beings have learned that we can trust our eyes. It is no longer true, and our feelings have not yet noticed.</p>
{risk('Once anyone can fake a face or voice, a video call or voice note is no longer proof of who is speaking. The second harm is the “liar’s dividend”: people can dismiss real recordings as fake.')}
<h3>The second damage</h3>
<p>The first damage is that people believe forgeries. The second is quieter: people no longer believe what is real. Somebody is filmed taking a bribe, and says, &ldquo;That is a deepfake.&rdquo; Who can prove the opposite? Researchers call this the liar&rsquo;s dividend. So with every good forgery the truth loses something too.</p>
<p>That is why this chapter is about two different tasks. How do I recognise a forgery? And how do I prove that something is genuine? The second is becoming more important.</p>
''', kw=['deepfakes', 'synthetic media', 'Arup fraud', 'voice cloning', 'election deepfakes', 'liar’s dividend'])

K.lesson('provenance', 'Content credentials and watermarks', f'''
<h3>The seal and the watermark</h3>
<p>If you hold a banknote up to the light, you see a pattern in the paper. That is a watermark. It is in the material itself, and one cannot tear it off. A letter in former times had a seal of wax. It told you who had sent it and that nobody had opened it. But one could break it off and throw it away.</p>
<p>For pictures and videos there is the same pair. Content credentials are the seal. A camera or a program attaches a small signed document: made on this day with this device, then cropped, then the colours changed. If somebody changes a single dot afterwards, the signature no longer fits. The common standard for it is C2PA.</p>
{run('manifest')}
<p>The program shows this twice. The unchanged picture: valid, with the information that it was made by an AI tool. A changed picture: &ldquo;picture was changed after signing&rdquo;. It works in the same way as the fingerprints from the chapter on the supply chain, with a signature added to it, so that nobody can forge the document.</p>
<p>The invisible watermark is in the picture itself. The program changes thousands of dots so slightly that you do not see it, but a detector does. With texts it is similar: at each word there are several that would fit, and the program slightly prefers certain ones.</p>
{run('watermark')}
<p>In the output it says 0.53 for a normal text. What does it mean? The detector divides all words secretly into green and red ones. A human being does not know this and hits green about half of the time, so around 0.5. A model with a watermark might have 0.75. With a short sentence this could be chance. With 200 words chance is practically excluded. This is also why it does not work with short texts.</p>
{viz('ascontent')}
<p>The animation sends a picture on a journey. At first it has both, seal and watermark. Then somebody takes a screenshot of it. The seal is gone, since a screenshot is a new picture. Then it is shared in a messenger. The watermark is still there. At the end the detector can say &ldquo;made by AI&rdquo;, but no longer when, with what and by whom. Now switch off the watermark and repeat it: at the end nothing is left. After that choose the platform that keeps the seal, and the entire history is preserved.</p>
{versus('Two ways to mark AI content', ['Question', 'Content credentials (C2PA)', 'Invisible watermark'], [
    ['Where it lives', 'Signed record attached to the file', 'Inside the pixels, audio or words'],
    ['Survives a screenshot?', 'No, the record is lost', 'Usually yes'],
    ['Shows full history?', 'Yes, tool, time and edits', 'No, only a yes or no signal'],
    ['Who can check it', 'Anyone with a C2PA viewer', 'Usually only the maker’s detector']],
    'Use both. Credentials give rich history, watermarks survive when the record is stripped.')}
<h3>What the absence means</h3>
<p>Here is the most important sentence of this lesson. If a picture has no mark, then you know nothing. It does not mean that it is genuine. Those who want to deceive simply use a program that does not set any marks, or remove them. These marks help honest people to show their honesty. They do not catch dishonest ones.</p>
<p>This is why the interesting use is precisely the other way round: a newspaper attaches its seal to every real photograph. Then one day the missing seal will make people suspicious, as with a banknote without a watermark.</p>
<h3>Counting green words by hand</h3>
<p>How can one hide something in a text without anybody seeing it? Let us do it in miniature. We agree on a secret rule: a word is &ldquo;green&rdquo; if it has an even number of letters. In an ordinary text about half of them will be.</p>
<p>Now I write a sentence with a slight preference for green words: &ldquo;My good aunt will bake us four warm buns.&rdquo; Count: My 2, good 4, aunt 4, will 4, bake 4, us 2, four 4, warm 4, buns 4. Nine of nine are green. Nobody who does not know the rule would find anything about it strange. Whoever knows it says at once: that is not chance. With fair coins, nine times heads in a row happens once in 512 attempts.</p>
<p>A real watermark works in the same way, only the rule is more complicated and changes from word to word, so that nobody can guess it. And the preference is weaker, so that the text does not suffer. This is why you need more words to be sure.</p>
<p>And with this small example you also understand the limits. If somebody replaces &ldquo;aunt&rdquo; by &ldquo;auntie&rdquo; and &ldquo;buns&rdquo; by &ldquo;rolls&rdquo;, nothing much happens. If they have the text translated into French and back, all the words are new and the mark is gone. If there is only one possible word, such as the capital of France, nothing can be hidden there. And whoever knows the secret rule can put the mark into a text by a human being and accuse that person. So the rule has to be guarded like a key.</p>
''', kw=['C2PA', 'Content Credentials', 'provenance', 'SynthID', 'invisible watermark', 'text watermarking', 'metadata stripping'])

K.lesson('detect', 'Detection, and why process beats it', f'''
<h3>The arms race</h3>
<p>&ldquo;Look at the hands, they have six fingers.&rdquo; This tip was good for a year. Then the programs could draw hands. &ldquo;They do not blink.&rdquo; Fixed. &ldquo;Listen for a metallic sound.&rdquo; Fixed. Every sign that we recognise is on somebody&rsquo;s list the next day.</p>
<p>Programs for detection have the same problem. They learned from yesterday&rsquo;s forgeries. In their own tests they often reach over 90 per cent, and on material from the internet considerably less. With texts it is even worse. In a study texts by people who had learned English as a foreign language were very often taken for machine work, since they write more simply. Pupils have been wrongly accused of cheating. So never use such a detector as proof against a person.</p>
<h3>The question that always helps</h3>
<p>So if we cannot see it, what remains? A procedure. It does not matter how good the forgery is if you do not decide on the basis of what you see and hear.</p>
{run('verify')}
<p>The program contains no recognition of forgeries at all. It asks: is a payment to be made because of a call? Then two things must be fulfilled. Did you ring back on a number that you already knew? Did a second person agree? Here one of the two is missing, so: pay: False. The perfect deepfake fails because of this little if.</p>
<p>Think of Arup. If the employee had ended the call and rung the head of finance on the internal number, it would have been over after thirty seconds. He did not do this because it would have been embarrassing. &ldquo;Do you not believe me?&rdquo; So the procedure has to come from the top, and the boss has to say: &ldquo;If I ever ask you for money by telephone, ring me back. I will be pleased about it.&rdquo;</p>
<p>For the family you need only a word. Agree on one at dinner that nobody outside knows. If somebody calls in distress, ask for it.</p>
{detect([
    ['Urgent, secret request for money on a call', 'Finance process', 'Pause, call back on a known number, second approver'],
    ['Content credential check fails or is missing on “official” media', 'Newsroom and comms checks', 'Treat as unverified until confirmed'],
    ['Sudden spread of a clip of a leader or celebrity', 'Platform trust and safety', 'Check provenance, label, slow sharing'],
    ['Reports of sexual images made without consent', 'Platform reporting tools', 'Remove fast, preserve evidence, support the victim']])}
{note('Never upload a private photo of someone else to a “face swap” or “undress” app. Making or sharing sexual deepfakes of real people is a crime in many countries, including under India’s IT rules and the US TAKE IT DOWN Act.', 'warn')}
<h3>A script for the telephone</h3>
<p>It helps to have the words ready, since in the moment itself you will be excited. Here is a small script that you can hang up beside the telephone at home or at work.</p>
<p>If somebody asks for money, a password or secrecy, say: &ldquo;I will ring you back in a minute.&rdquo; Hang up. Do not press &ldquo;call back&rdquo; but dial the number that you have had for a long time. If nobody answers, call a second person who might know. Do not do anything before you have reached one of the two.</p>
<p>The person at the other end will try to prevent precisely this. &ldquo;There is no time.&rdquo; &ldquo;Do not tell anybody.&rdquo; &ldquo;My telephone is broken.&rdquo; These three sentences are the true sign. They are older than any AI, and they appear in nearly every fraud, because they are intended to stop you from checking. A real emergency can stand a delay of a minute. A real boss will be pleased.</p>
<p>For video calls there is a simple addition. Ask something that only the real person can know and that is nowhere on the internet, for example what you both laughed about at lunch. And in a company you need no trick at all if the rule is clear: above a certain amount nobody pays because of a call, no matter who is calling. Then the employee does not have to be brave. They only have to say, &ldquo;I am sorry, the system does not let me.&rdquo;</p>
''', kw=['deepfake detection', 'callback verification', 'second approver', 'code words', 'false positives', 'NCII'])

K.lesson('law', 'The new labelling laws', f'''
<h3>The sticker becomes a duty</h3>
<p>On cigarettes there is a warning, on food there is a date. By now many countries demand something of the kind for artificial content.</p>
<p>China has required both since September 2025, a visible note and a hidden one in the file. India followed on 20 February 2026: platforms have to label synthetic content, and illegal content has to disappear within three hours after an order, intimate pictures without consent within two. In the United States there has been a law since May 2025 according to which platforms have to remove such intimate pictures within 48 hours of a valid report. And in the European Union Article 50 of the AI Act applies from 2 August 2026: providers have to mark what their machines produce, and whoever publishes a deepfake has to say so. For systems that were already on the market there was a transitional period for the marking until 2 December 2026.</p>
{law([
    ['1 September 2025', 'China: visible and hidden labels on AI generated content'],
    ['19 May 2025', 'US TAKE IT DOWN Act signed: 48 hour removal of non consensual intimate images'],
    ['20 February 2026', 'India IT Amendment Rules: labels and metadata, 3 hour takedown, 2 hours for intimate images'],
    ['2 August 2026', 'EU AI Act Article 50: machine readable marking, deepfake disclosure'],
    ['2 December 2026', 'EU ban on AI tools that make non consensual intimate images or child abuse material']])}
<h3>What this means for you</h3>
<p>If you build something that creates pictures, voices or texts, you need three things. A visible note for people, for example &ldquo;Created with AI&rdquo;. A hidden mark for machines, best of all both seal and watermark. And a place where people can report something, at which somebody really answers, within hours and not weeks.</p>
<p>For your own social media the rule is simple. If you publish something artificial that looks genuine, then write it down. A joke video of a politician is satire for you and a message for the third person who shares it.</p>
{controls([
    ['Visible label', 'Tells viewers AI made it', 'App and platform interface'],
    ['Content credentials', 'Signed origin and edit history', 'Export step of the tool'],
    ['Invisible watermark', 'Survives screenshots and reposts', 'Inside the generator'],
    ['Takedown process', 'Meets legal hours for removal', 'Trust and safety team'],
    ['Payment verification', 'Stops deepfake fraud regardless of quality', 'Finance process']])}
<p>Laws change quickly in this field. The dates here are from the time when this chapter was written. Before you rely on one of them, look at the official source.</p>
<h3>A day in a small editorial office</h3>
<p>What does all this mean in practice? An editorial office of six people puts out an online newspaper. They use a program to create pictures for articles, and another one that suggests headlines.</p>
<p>A picture of a fantasy city for an article about the future: it gets the note &ldquo;Created with AI&rdquo; below it, and the invisible mark is put in by the program itself. A photograph from a demonstration that was made brighter: that is ordinary editing, no note necessary. A photograph from which a person was removed: this changes what can be seen, so it is not published as a news picture at all. A headline suggested by a machine and then checked and altered by an editor: a human being is responsible for it. A video sent in by a reader: before it is published, somebody looks for the original, asks the sender for the file from the camera, and compares the weather and the shadows with the place.</p>
<p>They have written these five cases on one page. It hangs in the kitchen. New colleagues read it on their first day. Rules that one has understood by means of five examples are followed. Rules that stand in a 40-page document are not.</p>
''', kw=['labelling laws', 'EU AI Act Article 50', 'India IT Rules 2026', 'China labelling measures', 'TAKE IT DOWN Act', 'takedown'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Faces and voices can be faked. Check through another channel before acting.</p>',
    '<p>Content credentials, invisible watermarks, what survives a screenshot.</p>',
    '<p>Labelling by design, takedown processes, legal duties in the EU, India, China and the US.</p>',
    '<p>C2PA implementation, watermark robustness research, provenance policy.</p>')}
{grow('Check before you trust.', 'Mark and verify content.', 'Shape provenance standards.')}
{deep('provenance for real photos too', '<p>Labelling AI content only helps if real content can also prove itself. Some cameras, such as the Leica M11-P from 2023, sign photos with content credentials at capture, and news organisations are adopting them so readers can check that a photo is genuine.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I would notice it.&rdquo; Nearly everybody thinks this. In experiments people recognise good forgeries only a little more often than by chance, and those who feel most certain are not better. The employee in Hong Kong was no fool. He had even been suspicious. Do not rely on your eyes. Rely on ringing back.</p>
''', kw=['beginner', 'expert', 'camera provenance'])

K.lesson('recap', 'Chapter summary', f'''
<p>Agree on a word with your family this evening. It costs nothing, takes a minute, and is probably the most useful thing that you can take from this entire subject.</p>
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
