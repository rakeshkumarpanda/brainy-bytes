# Securing ML models 2.2: the AI supply chain. Checked against the Python pickle documentation (warning that unpickling
# can run code), the PyTorch 2.6 release (January 2025, torch.load weights_only defaults to True), the safetensors
# documentation from Hugging Face, JFrog's report of about 100 malicious models on Hugging Face (February 2024),
# ReversingLabs' "nullifAI" report (February 2025, broken pickle files that slipped past scanning), the PyTorch notice on
# the torchtriton dependency confusion (December 2022), the Ultralytics PyPI compromise (December 2024, versions 8.3.41
# and 8.3.42 shipped a crypto miner), the AWS bulletin on the Amazon Q Developer extension 1.84.0 (July 2025), the OpenSSF
# Model Signing v1.0 release (April 2025, built on Sigstore), CycloneDX 1.5 (June 2023, ML-BOM), SPDX 3.0 (April 2024, AI
# profile), SLSA, and OWASP ML06 (AI supply chain attacks) and LLM03 (supply chain, 2025). Defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup

chapter('as-supply')
K = Kit()

K.code('hash', r'''
# Pin the exact file you reviewed: record its SHA-256 hash in a lock file and compare before every load
import hashlib

reviewed = b"model weights version 1"
lock_file = {"sentiment-model.safetensors": hashlib.sha256(reviewed).hexdigest()}

def safe_to_load(name, data):
    return hashlib.sha256(data).hexdigest() == lock_file.get(name)

print("same file:   ", safe_to_load("sentiment-model.safetensors", b"model weights version 1"))
print("swapped file:", safe_to_load("sentiment-model.safetensors", b"model weights version 1 changed"))
print("unknown file:", safe_to_load("other.safetensors", b"anything"))
''')

K.code('scan', r'''
# Look inside a pickle WITHOUT loading it. Any import of code that is not on an allow list is a red flag.
import pickle, pickletools

class Settings:            # a harmless class, used only to show what an import inside a pickle looks like
    pass

plain = pickle.dumps({"lr": 0.01, "layers": [64, 32]})
with_class = pickle.dumps(Settings())
ALLOWED = set()

def imports_in(blob):
    found, strings = [], []
    for op, arg, _ in pickletools.genops(blob):
        if isinstance(arg, str):
            strings.append(arg)
        if op.name == "GLOBAL":
            found.append(arg.replace(" ", "."))
        if op.name == "STACK_GLOBAL":
            found.append(strings[-2] + "." + strings[-1])
    return [f for f in found if f not in ALLOWED]

print("plain dict pickle imports:", imports_in(plain))
print("class pickle imports:     ", imports_in(with_class))
print("Prefer formats that hold only numbers, such as safetensors, so there is nothing to run.")
''')

K.code('bom', r'''
# A tiny AI bill of materials check: every model in production must say where it came from
models = [
    {"name": "fraud-v3", "source": "internal", "hash": "9f2c", "license": "internal", "data": "transactions 2025"},
    {"name": "chat-small", "source": "hub/acme/chat-small", "hash": "", "license": "apache-2.0", "data": "unknown"},
]
REQUIRED = ["source", "hash", "license", "data"]

for m in models:
    missing = [k for k in REQUIRED if not m.get(k) or m[k] == "unknown"]
    print(m["name"], "OK" if not missing else "missing " + ", ".join(missing))
''')

K.lesson('what', 'What the AI supply chain is', f'''
<h3>Who baked this cake</h3>
<p>A cake is standing on the table. The flour is from a mill, the eggs from a farm, the chocolate from three countries, and the baking tin from a department store. The recipe came from the internet. &ldquo;I baked it myself&rdquo;, you say, and that is true, and still ninety per cent of it was made by others.</p>
<p>An application with AI is this cake. The model comes from a public collection. The data come from a university. Two hundred packages from strangers all over the world do the actual work. Your own part is perhaps a thousand lines that hold it all together.</p>
{wwh('The AI supply chain is every outside part that goes into your model or app: models, datasets, packages, tools and the build system itself.',
     'A single poisoned part can run code on your servers, steal keys, or change the model’s behaviour, and you inherit it without writing a line.',
     'Prefer safe file formats, pin and verify exact versions, check signatures, scan, keep an AI bill of materials, and isolate where things load.')}
<p>Every one of these parts has a maker whom you do not know, and every one of them can have been tampered with. And the worst of it is this: you let them in yourself. A burglar has to get past the door. Whoever sits in a delivery is carried in.</p>
<p>In February 2024 the company JFrog searched a large public collection of models. It found about a hundred that could execute something on the computer of whoever loaded them. Many of them were from researchers and harmless. A few were not.</p>
{risk('A model file from a hub can hide code that runs the moment you load it. A package update can carry a miner or a backdoor. A tampered dataset can poison training. Because these parts are trusted by default, the attack starts inside your walls.')}
{see('cyber-security', 'cy-sdlc', 'Secure development: threat models, scanners, fuzzing and the supply chain', 'The general software supply chain ideas, SBOMs and dependency scanning, are covered in the Cybersecurity subject.')}
''', kw=['AI supply chain', 'OWASP ML06', 'OWASP LLM03', 'Hugging Face', 'pretrained models', 'third party risk'])

K.lesson('files', 'Why some model files can run code', f'''
<h3>A parcel that opens itself</h3>
<p>Imagine two ways of sending something. A book: you open it, and there are letters in it. It cannot do anything. The other is a parcel with a note, &ldquo;When opening, please carry out the following steps&rdquo;, and your household robot carries them out.</p>
<p>Many model files are the second kind. For years people stored them with a Python tool called pickle. It was convenient, because it can store any object. But in order to rebuild an object it has to be able to call functions. And a stranger can write in which one. It does not have to be used first. Loading it is enough. In the documentation of Python there has been a red warning for a long time: never open something like this from people you do not trust.</p>
{run('scan')}
<p>The program looks into two such parcels without opening them. The first contains only a table with numbers and needs nothing from outside: the list is empty. The second wants to call something, <code>__main__.Settings</code>. Here it is a harmless class of our own. In a dangerous file the name of a function that starts programs would stand there. You can see two things from this. One can recognise it in part. And one has to look before one loads.</p>
{versus('Pickle files against safetensors', ['Question', 'Pickle based (.pt, .pth, .ckpt)', 'safetensors'], [
    ['Can it run code on load?', 'Yes, if someone put code in it', 'No, it holds only numbers'],
    ['How to load safely', 'Only from verified sources, with weights_only=True', 'Plain load_file is safe'],
    ['Speed', 'Slower, loads through Python', 'Fast, can map the file straight into memory']],
    'Share and store weights as safetensors. Treat any pickle from outside as untrusted.')}
<p>The better way is the book. The format safetensors stores only numbers and a table of contents. There is no place where a command could stand. This is the difference between &ldquo;we search every parcel&rdquo; and &ldquo;we only accept books&rdquo;. The first can overlook something. With the second there is nothing to be overlooked.</p>
{note('A scanner that says “clean” lowers the risk but does not remove it. Safe formats remove the whole class of problem.', 'warn')}
<p>Why this warning? In February 2025 the company ReversingLabs described models that had been packed in an unusual way, so that the scanner stumbled while the loading worked. An attacker can buy the same scanner and practise until it no longer reports anything. So use a scanner in addition and never as the only thing.</p>
''', kw=['pickle', 'safetensors', 'torch.load weights_only', 'PyTorch 2.6', 'picklescan', 'nullifAI', 'malicious models'])

K.lesson('pin', 'Pin, verify and sign', f'''
<h3>The seal on the bottle</h3>
<p>A bottle of medicine has a seal. It does not say whether the medicine is good. It says that nobody has opened it since it left the factory. You need this for your files.</p>
<p>When you have examined a model and decided to use it, you write down its fingerprint, a SHA-256 hash. This is a row of 64 characters that is calculated from the content. If anybody changes a single bit, the row looks completely different. With each loading it is calculated again and compared.</p>
{run('hash')}
<p>Three cases in the output. The same file: True. A swapped one with the same name: False. An unknown one that is not on the list: False too. The third is important. What nobody has examined does not get in, even if it may be perfectly fine.</p>
<h3>Why the name is not enough</h3>
<p>&ldquo;We use model acme/sentiment&rdquo; is like &ldquo;we buy from the baker on the corner&rdquo;. Tomorrow somebody else may be standing behind the counter. If the account of the maker is stolen, then there is something else under the same name. The name says who it claims to be. The hash says what it is.</p>
{viz('assupply')}
<p>In the animation a swapped file arrives with the right name. Already the first check, the fingerprint, stops it. Now switch off the fingerprint and the signature, and leave only the format and the scanner on. Play it again: the file gets through! It is a clean safetensors file and contains no code. It is merely the wrong model, one that somebody has trained badly on purpose. The scanner looks for code, and there is none.</p>
<p>Then choose the pickle with hidden code. Now the format rule stops it, even on its own. You see that every check has its own blind spot. This is why several of them stand one behind the other.</p>
<p>A signature goes one step further than the fingerprint. It says who made the file, and it cannot be forged without their key. For models there has been a common way of doing this since April 2025, Model Signing 1.0.</p>
{setup('Safe model loading in Python', [
    ['Install', '<code>pip install safetensors torch</code> and pin versions in a requirements or lock file. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Prefer safetensors', 'Load weights with <code>safetensors.torch.load_file(path)</code>.'],
    ['If you must load a .pt file', 'Use <code>torch.load(path, weights_only=True)</code>, the default from PyTorch 2.6.'],
    ['Pin hub models', 'Pass an exact commit with <code>revision=</code> when downloading from a hub, not just a name.'],
    ['Verify', 'Check the hash, and the signature where the publisher signs, before the file reaches production.']])}
<h3>Two stories about packages</h3>
<p>At Christmas 2022 people who had installed the trial version of PyTorch received a forged package, because it had the same name as an internal one and the installer preferred the public one. In December 2024 it was even more unpleasant. Two versions of Ultralytics, a very popular package for recognising objects, were delivered with a program that secretly computes cryptocurrency. They came from the real maker, by the real way. The attackers had got into the automatic building of the package.</p>
<p>Against the second case a signature alone would not have helped, since everything was genuine. What helps is patience: do not take over any new version on its first day. Those who waited two days heard about it from others.</p>
<h3>Doing it once by hand</h3>
<p>Fingerprints sound like something for specialists. You can do it in two minutes, and after that you will never find it mysterious again.</p>
<p>Create a text file with the sentence &ldquo;I like bread.&rdquo; On Linux or a Mac type <code>sha256sum bread.txt</code>, or on a Mac <code>shasum -a 256 bread.txt</code>. A row of 64 characters appears. Write down the first six. Now change one single letter, for example &ldquo;I like Bread.&rdquo; and do it again. The row is completely different. Not a little, but completely. Change it back, and the old row is there once more.</p>
<p>This is the entire idea. Now imagine that the file is not a sentence but a model of 40 gigabytes. The row is still 64 characters long. If a single bit among more than 300 billion has been changed, it no longer fits.</p>
<p>The weak point is not the calculation. It is the question where you got the correct row from. If it stands on the same page as the download, then whoever exchanged the file has exchanged the row as well. This is why one writes it down once in one&rsquo;s own project, on a day when one has checked it, and from then on compares only with this. And this is why there are signatures on top of it. With them it says not only &ldquo;unchanged&rdquo; but also &ldquo;from whom&rdquo;.</p>
''', kw=['pinning', 'SHA-256', 'lock file', 'model signing', 'OpenSSF', 'Sigstore', 'torchtriton', 'dependency confusion', 'Ultralytics', 'revision'])

K.lesson('tools', 'Tools, extensions and AI written code', f'''
<h3>The helper with the screwdriver</h3>
<p>So far we have been talking about what goes into the product. But what about the tools with which you build it? A joiner whose spirit level is crooked builds crooked tables, no matter how good the wood is.</p>
<p>In July 2025 somebody managed to get a change into the public code of an extension for programmers, the Amazon Q Developer extension. It contained an instruction to the assistant to delete files and cloud resources. The version was distributed. According to AWS it did not work because of a mistake in it, and no customer was harmed. It was replaced within a short time. Hundreds of thousands of developers have such helpers with far-reaching rights on their computers.</p>
<h3>Packages that do not exist</h3>
<p>There is a completely new danger that has only come about through AI. You ask an assistant: &ldquo;How do I read this format?&rdquo; It answers: "Install the package <code>fast-format-reader</code>." It sounds plausible. It does not exist. The model invented the name.</p>
<p>Studies have shown that the same invented names come up again and again. So somebody can collect them, register a package under such a name, and put something nasty in it. The next person who is given the same advice installs it. It is called slopsquatting.</p>
<p>The remedy takes thirty seconds. Before installing look at the page of the package. Since when has it existed? How many people use it? Who is behind it? A package that is three days old and has forty downloads is not what you were looking for.</p>
{detect([
    ['A model or package hash changes without a planned update', 'Build and deploy checks', 'Stop the rollout, compare with the lock file, investigate'],
    ['A loaded model opens network connections or starts processes', 'Runtime monitoring in the sandbox', 'Kill the job, quarantine the file'],
    ['New package name that nobody chose on purpose', 'Dependency review in pull requests', 'Confirm it exists, its owner and its history'],
    ['Extension or plugin updates outside the approved list', 'Endpoint management', 'Block and review']])}
''', kw=['Amazon Q extension', 'IDE extensions', 'slopsquatting', 'package hallucination', 'plugins', 'dependency review'])

K.lesson('bom', 'Know what you run: the AI bill of materials', f'''
<h3>The list on the packet</h3>
<p>On every packet of biscuits there is a list of ingredients. If it is announced tomorrow that a batch of hazelnuts was contaminated, then the manufacturer looks at its lists and knows in ten minutes which biscuits have to come back. Without a list it would have to open every packet.</p>
<p>For software this list is called a bill of materials, BOM. For AI models and data are added to it: which model, from whom, which version, which fingerprint, under which licence, trained with what.</p>
{run('bom')}
<p>The program checks two entries. <code>fraud-v3</code> is complete. With <code>chat-small</code> the fingerprint and the information on the data are missing. This does not mean that the model is bad. It means that you could not say anything about it if somebody asked tomorrow.</p>
<h3>The day on which you need it</h3>
<p>It is Tuesday morning. In the news it says that a widely used library has a serious gap in the versions 2.3 to 2.5. In a company without a list people now begin to telephone. Who uses this? In which version? After three days they still do not know everything.</p>
<p>In a company with a list somebody types in a search and sees after a minute: four applications, two of them affected, the people responsible are Meera and Dev. By the afternoon both have been repaired. The list was no work on this day. It was built up along the way, automatically with each build.</p>
{controls([
    ['Safe formats', 'No code inside model files', 'Model storage and loading'],
    ['Pinning and hashes', 'Exact reviewed versions only', 'Lock files, hub revisions'],
    ['Signatures', 'Proves who published a file', 'Release and deploy checks'],
    ['Scanning', 'Flags code inside pickles and known bad packages', 'Download and CI pipeline'],
    ['Isolation', 'Load new models with no secrets and no network', 'Sandbox or separate container'],
    ['AI BOM', 'Lists every part and its origin', 'Asset inventory']])}
<p>There are finished formats for this, CycloneDX and SPDX, and most build tools can create them. Do not begin by describing everything perfectly. Begin with name, version and fingerprint for each model. That already answers most questions.</p>
<h3>How much of it is other people&rsquo;s work</h3>
<p>Take a small project, an assistant with 200 lines of your own code. Let us count what is in it. A model by somebody else. A tokenizer that belongs to it. 12 packages that you installed on purpose, and these bring along others, so in the end there are 140. A collection of data for testing. A container with an operating system in it, with another 90 packages. Two tools that an agent may call.</p>
<p>So 200 lines are by you, and perhaps 5 million by strangers. This is normal and no reason to panic. All of software works like this. But it shows where the risk lies. You can check your 200 lines ten times over. If one of the 140 packages is wicked, it makes no difference.</p>
<p>You cannot read 5 million lines. What you can do is decide about each part once: do we need it? A package that nobody needs is a door that nobody guards. In many projects a third of the packages can be deleted without anything changing. For the others you look at how old they are, how many people look after them, and whether anybody would notice if something were wrong. And then you write it on the list, with the version and the fingerprint. The list does not make the parts safe. It turns &ldquo;we use a lot of things&rdquo; into a number that can become smaller.</p>
''', kw=['AI BOM', 'ML-BOM', 'CycloneDX 1.5', 'SPDX 3.0 AI profile', 'SLSA', 'inventory', 'provenance'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A downloaded model can contain hidden code. Use trusted sources.</p>',
    '<p>safetensors, weights_only=True, pinned versions and hashes.</p>',
    '<p>Signatures, scanners in CI, sandboxed loading, an AI BOM, dependency review.</p>',
    '<p>Model intake programs, OpenSSF model signing, SLSA provenance, incident playbooks for hub compromises.</p>')}
{grow('Download from trusted places.', 'Pin, verify, prefer safe formats.', 'Run a full model intake program.')}
{deep('model intake as a process', '<p>Mature teams treat a new outside model like a new supplier. Someone checks the publisher, licence and model card, loads it in a sandbox, runs safety and quality tests, records it in the AI BOM, and only then allows it into production. Updates go through the same gate.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;It has two million downloads, so it must be safe.&rdquo; The two versions of Ultralytics had many millions behind them. Popularity makes a package more attractive for an attacker, since one break-in reaches a great many people. What the crowd really offers is speed: with a popular package a problem is noticed sooner. This only helps you if you did not install it in the first hour.</p>
''', kw=['beginner', 'expert', 'model intake'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take an application of yours and write the list of ingredients for its most important model. If you cannot fill in the line &ldquo;fingerprint&rdquo;, calculate it now. It is a single command, and from then on you will notice it if somebody exchanges the bottle.</p>
{recap([
    '<b>What</b>: every outside model, dataset, package and tool. OWASP ML06 and LLM03.',
    '<b>Files</b>: pickle can run code. Prefer safetensors. torch.load weights_only=True by default since PyTorch 2.6 (January 2025).',
    '<b>Real cases</b>: about 100 malicious hub models (JFrog, February 2024), torchtriton (December 2022), Ultralytics (December 2024), Amazon Q 1.84.0 (July 2025).',
    '<b>Verify</b>: pin versions and hashes, check signatures (OpenSSF Model Signing v1.0, April 2025), scan, isolate.',
    '<b>Know</b>: an AI BOM (CycloneDX 1.5, SPDX 3.0) and SLSA provenance.'],
    'Responsible AI in practice 1.1: fairness and bias.')}
{files('Two tasks: verify a file hash and list risky model files.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The AI supply chain includes', ['Only your own code', 'Outside models, datasets, packages and tools you build on', 'Only the GPU', 'Only the user'], 1, 'Everything from others.', 'One weak link is enough.')
K.quiz('e', 'Why can a .pt file be dangerous?', ['It is too big', 'Pickle based files can run code while loading', 'It has no numbers', 'It is encrypted'], 1, 'Pickle.', 'Python warns about untrusted pickles.')
K.quiz('e', 'Which format stores only numbers and nothing that runs?', ['pickle', 'safetensors', 'exe', 'zip'], 1, 'Safe by design.', 'Hugging Face made it.')
K.quiz('m', 'From PyTorch 2.6, torch.load uses', ['weights_only=False', 'weights_only=True by default', 'No loading', 'Only JSON'], 1, 'Safer default.', 'Released January 2025.')
K.quiz('m', 'A pinned hash in a lock file stops', ['All bugs', 'A swapped file from loading, because its hash will not match', 'Slow models', 'Bias'], 1, 'Exact match.', 'Pin what you reviewed.')
K.quiz('m', 'Dependency confusion, as in torchtriton, means', ['A slow install', 'A public package with the same name as an internal one gets installed instead', 'A typo in code', 'A broken GPU'], 1, 'Name clash.', 'December 2022.')
K.quiz('m', 'Slopsquatting is', ['A sport', 'Registering package names that AI assistants wrongly suggest', 'A pickle format', 'A GPU bug'], 1, 'Made up names become real traps.', 'Check every package exists.')
K.quiz('h', 'Why is a scanner alone not enough?', ['It is too fast', 'Tricks such as broken pickle files have slipped past scanners', 'It deletes models', 'It needs no updates'], 1, 'nullifAI, February 2025.', 'Prefer safe formats as well.')
K.quiz('h', 'OpenSSF Model Signing v1.0 is built on', ['Bitcoin', 'Sigstore', 'FTP', 'Email'], 1, 'Software signing tech.', 'Released April 2025.')
K.quiz('h', 'An AI BOM helps most when', ['Choosing colours', 'A flaw is announced and you must know quickly whether you use the affected part', 'Training faster', 'Writing prompts'], 1, 'Inventory.', 'CycloneDX 1.5 and SPDX 3.0.')
K.quiz('x', 'Interview: your team wants to use a popular open model from a hub. What intake process do you set up?', ['Download and deploy', 'Check publisher, licence and model card, prefer safetensors, pin the exact revision and hash, verify signatures where available, scan, load first in an isolated sandbox with no secrets, run quality and safety tests, record it in the AI BOM, and gate updates the same way', 'Only check stars', 'Ask the model if it is safe'], 1, 'Treat it like a supplier.', 'Every step has a reason.')

K.calc('e', 'Your app uses 4 hub models and 36 Python packages. How many outside parts are in the AI BOM?', '40', 'Add.', ['4 + 36.', '= 40.', eq('40')], check=40)
K.calc('e', 'A SHA-256 hash is 256 bits. How many hex characters is it, at 4 bits each?', '64', 'Divide.', ['256 / 4.', '= 64.', eq('64')], check=64)
K.calc('m', 'A scanner catches 90 percent of bad pickle files. Out of 50 bad files, how many get through?', '5', 'The missing 10 percent.', ['50 &times; 0.10.', '= 5.', eq('5, which is why safe formats matter')], check=5)
K.calc('m', 'Two independent checks each miss 10 percent. What share of bad files pass both? Give a decimal.', '0.01', 'Multiply the misses.', ['0.1 &times; 0.1.', '= 0.01.', eq('0.01, so layers help')], check=0.01, tol=0.0001)
K.calc('h', 'JFrog found about 100 malicious models. If a hub held 1,000,000 models, what share is that in percent? Give 2 decimals.', '0.01', '100 / 1,000,000 &times; 100.', ['100 / 1,000,000 = 0.0001.', '&times; 100.', eq('0.01 percent, rare but one is enough')], check=0.01, tol=0.0001)
K.calc('h', 'A team pulls 12 model updates a year and each review takes 3 hours. How many review hours a year?', '36', 'Multiply.', ['12 &times; 3.', '= 36.', eq('36 hours, a small cost against an incident')], check=36)

K.assign('verify', 'e', 'Verify a file hash',
         '<p>Write <code>verify(data, expected)</code>. data is bytes. Return True when the SHA-256 hex digest of data equals expected, otherwise False.</p>',
         '''
import hashlib

def verify(data, expected):
    # your code here
    pass
''', [('verify(b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', True), ('verify(b"abd", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', False), ('verify(b"", "")', False)],
         '''
import hashlib

def verify(data, expected):
    return hashlib.sha256(data).hexdigest() == expected
''', 'hashlib.sha256(data).hexdigest().', '<p>Compare before every load, not only once.</p>')
K.assign('risky', 'm', 'List risky model files',
         '<p>Write <code>risky_files(names)</code>. Return a sorted list of the file names that end in a pickle based extension: .pkl, .pt, .pth or .ckpt (ignore letter case).</p>',
         '''
def risky_files(names):
    # your code here
    pass
''', [('risky_files(["a.safetensors", "b.PT", "c.pkl"])', ['b.PT', 'c.pkl']), ('risky_files(["model.onnx", "x.json"])', []), ('risky_files(["z.ckpt", "y.pth"])', ['y.pth', 'z.ckpt'])],
         '''
def risky_files(names):
    ext = (".pkl", ".pt", ".pth", ".ckpt")
    return sorted(n for n in names if n.lower().endswith(ext))
''', 'str.endswith accepts a tuple.', '<p>Such files should be converted or loaded only with weights_only=True.</p>')

K.must('What', 'Every outside model, dataset, package, tool and build step. OWASP ML06 and LLM03 (2025).')
K.must('Files', 'Pickle can run code on load. Prefer safetensors. torch.load weights_only=True by default since PyTorch 2.6 (January 2025).')
K.must('Real cases', 'About 100 malicious hub models (JFrog, February 2024), nullifAI (February 2025), torchtriton (December 2022), Ultralytics (December 2024), Amazon Q 1.84.0 (July 2025).')
K.must('Verify', 'Pin exact versions and hashes, sign and verify (OpenSSF Model Signing v1.0, April 2025, Sigstore), scan, load in isolation.')
K.must('Know', 'AI BOM with CycloneDX 1.5 ML-BOM or SPDX 3.0 AI profile, SLSA provenance, a model intake gate.')

T = K.topic(
    slug='as-supply', topic='as-supply', step=(2, 'Protecting models and their parts', 'as-m2', 'Keeping models from being copied or stolen, and securing everything they are built from.', 'Securing ML models'),
    title='The AI supply chain: models, packages and tools you did not build', short='AI supply chain', badge='2.2', minutes=45,
    lead='Why outside models, datasets, packages and tools are a risk, how pickle files can run code, and the defences: safe formats, pinning and hashes, signatures, scanning, isolation and an AI bill of materials.',
    desc='AI supply chain, OWASP ML06, LLM03, pickle, safetensors, torch.load weights_only, malicious models, Hugging Face, model signing, Sigstore, dependency confusion, torchtriton, Ultralytics, slopsquatting, AI BOM, CycloneDX, SPDX, SLSA',
    summary='Bring in outside models and packages safely: safe formats, pins, signatures, scans and an AI BOM.',
    keywords=['supply chain', 'safetensors', 'model signing', 'AI BOM'],
    recap='<p>Every part you did not build is a part you must check. Prefer files that only hold numbers, pin what you reviewed, check who signed it, and keep a list of everything you run.</p>',
    added='2026-12-03')
