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
{talk('Very few teams build everything themselves. A model app is put together from many parts made by others: pretrained models from a hub such as Hugging Face, datasets, Python packages like PyTorch, notebooks, containers and plugins. Each part is a link in a supply chain, and an attacker only needs one weak link. In February 2024 JFrog found about 100 models on Hugging Face that could run hidden code when loaded. OWASP lists supply chain attacks as ML06 in its ML Top 10 and as LLM03 in its 2025 LLM Top 10.')}
{wwh('The AI supply chain is every outside part that goes into your model or app: models, datasets, packages, tools and the build system itself.',
     'A single poisoned part can run code on your servers, steal keys, or change the model’s behaviour, and you inherit it without writing a line.',
     'Prefer safe file formats, pin and verify exact versions, check signatures, scan, keep an AI bill of materials, and isolate where things load.')}
{risk('A model file from a hub can hide code that runs the moment you load it. A package update can carry a miner or a backdoor. A tampered dataset can poison training. Because these parts are trusted by default, the attack starts inside your walls.')}
{see('cyber-security', 'cy-sdlc', 'Secure development: threat models, scanners, fuzzing and the supply chain', 'The general software supply chain ideas, SBOMs and dependency scanning, are covered in the Cybersecurity subject.')}
''', kw=['AI supply chain', 'OWASP ML06', 'OWASP LLM03', 'Hugging Face', 'pretrained models', 'third party risk'])

K.lesson('files', 'Why some model files can run code', f'''
{talk('Many older PyTorch files (.pt, .pth, .bin, .ckpt) are saved with Python’s pickle format. Pickle can store instructions to call any Python function while loading, and the Python documentation warns never to unpickle data you do not trust. That is how a model file can carry hidden code. The safe answer is a format that stores only numbers. Hugging Face’s safetensors format holds tensors and a small header and nothing that can run. PyTorch 2.6, released in January 2025, changed torch.load so that weights_only is True by default, which refuses to load anything except plain tensors and simple types. Scanners such as picklescan look inside pickle files for imports, but they can be fooled: in February 2025 ReversingLabs reported models that slipped past scanning by using broken pickle files.')}
{run('scan')}
{versus('Pickle files against safetensors', ['Question', 'Pickle based (.pt, .pth, .ckpt)', 'safetensors'], [
    ['Can it run code on load?', 'Yes, if someone put code in it', 'No, it holds only numbers'],
    ['How to load safely', 'Only from verified sources, with weights_only=True', 'Plain load_file is safe'],
    ['Speed', 'Slower, loads through Python', 'Fast, can map the file straight into memory']],
    'Share and store weights as safetensors. Treat any pickle from outside as untrusted.')}
{note('A scanner that says “clean” lowers the risk but does not remove it. Safe formats remove the whole class of problem.', 'warn')}
''', kw=['pickle', 'safetensors', 'torch.load weights_only', 'PyTorch 2.6', 'picklescan', 'nullifAI', 'malicious models'])

K.lesson('pin', 'Pin, verify and sign', f'''
{talk('When you pick a model or package, record exactly which file you reviewed. A pinned version plus its SHA-256 hash in a lock file means a swapped file will not match and will not load. Signatures go one step further and tell you who published the file. In April 2025 the OpenSSF released Model Signing version 1.0, built on Sigstore, so that model files can be signed and checked like software releases. The same habits apply to packages: in December 2022 a fake “torchtriton” package on the public index was pulled in by PyTorch nightly builds through dependency confusion, and in December 2024 two Ultralytics releases on PyPI shipped a crypto miner after the build pipeline was abused.')}
{viz('assupply')}
{run('hash')}
{setup('Safe model loading in Python', [
    ['Install', '<code>pip install safetensors torch</code> and pin versions in a requirements or lock file. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Prefer safetensors', 'Load weights with <code>safetensors.torch.load_file(path)</code>.'],
    ['If you must load a .pt file', 'Use <code>torch.load(path, weights_only=True)</code>, the default from PyTorch 2.6.'],
    ['Pin hub models', 'Pass an exact commit with <code>revision=</code> when downloading from a hub, not just a name.'],
    ['Verify', 'Check the hash, and the signature where the publisher signs, before the file reaches production.']])}
''', kw=['pinning', 'SHA-256', 'lock file', 'model signing', 'OpenSSF', 'Sigstore', 'torchtriton', 'dependency confusion', 'Ultralytics', 'revision'])

K.lesson('tools', 'Tools, extensions and AI written code', f'''
{talk('The supply chain now includes AI tools themselves. In July 2025 AWS reported that version 1.84.0 of the Amazon Q Developer extension for VS Code had been shipped with an unauthorised change that added a harmful instruction to the assistant’s prompt. AWS removed it and released 1.85.0. AI coding assistants also sometimes suggest packages that do not exist, and anyone can register such a name and fill it with bad code. Researchers call this “slopsquatting”. The defence is the same discipline as before: review what you install, pin versions, keep plugins and extensions to a short trusted list, and check that every suggested package really exists and is the one you meant.')}
{detect([
    ['A model or package hash changes without a planned update', 'Build and deploy checks', 'Stop the rollout, compare with the lock file, investigate'],
    ['A loaded model opens network connections or starts processes', 'Runtime monitoring in the sandbox', 'Kill the job, quarantine the file'],
    ['New package name that nobody chose on purpose', 'Dependency review in pull requests', 'Confirm it exists, its owner and its history'],
    ['Extension or plugin updates outside the approved list', 'Endpoint management', 'Block and review']])}
''', kw=['Amazon Q extension', 'IDE extensions', 'slopsquatting', 'package hallucination', 'plugins', 'dependency review'])

K.lesson('bom', 'Know what you run: the AI bill of materials', f'''
{talk('You cannot protect parts you do not know about. An AI bill of materials, or AI BOM, lists every model, dataset and key package in a system, with where each came from, its version and hash, its licence and what data trained it. CycloneDX added a machine learning BOM in version 1.5 (June 2023), and SPDX 3.0 (April 2024) added an AI profile. When a problem is announced in some model or library, a good BOM tells you in minutes whether you are affected. SLSA, a framework for build integrity, helps prove that a file really came from the build it claims.')}
{run('bom')}
{controls([
    ['Safe formats', 'No code inside model files', 'Model storage and loading'],
    ['Pinning and hashes', 'Exact reviewed versions only', 'Lock files, hub revisions'],
    ['Signatures', 'Proves who published a file', 'Release and deploy checks'],
    ['Scanning', 'Flags code inside pickles and known bad packages', 'Download and CI pipeline'],
    ['Isolation', 'Load new models with no secrets and no network', 'Sandbox or separate container'],
    ['AI BOM', 'Lists every part and its origin', 'Asset inventory']])}
''', kw=['AI BOM', 'ML-BOM', 'CycloneDX 1.5', 'SPDX 3.0 AI profile', 'SLSA', 'inventory', 'provenance'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that downloaded models and packages can carry harm. A student uses safetensors, weights_only and pinned versions. A professional adds hashes, signatures, scanning, isolated loading and an AI BOM in the pipeline. An expert runs the organisation’s model intake process and builds signing and provenance into every release.')}
{ladder(
    '<p>A downloaded model can contain hidden code. Use trusted sources.</p>',
    '<p>safetensors, weights_only=True, pinned versions and hashes.</p>',
    '<p>Signatures, scanners in CI, sandboxed loading, an AI BOM, dependency review.</p>',
    '<p>Model intake programs, OpenSSF model signing, SLSA provenance, incident playbooks for hub compromises.</p>')}
{grow('Download from trusted places.', 'Pin, verify, prefer safe formats.', 'Run a full model intake program.')}
{deep('model intake as a process', '<p>Mature teams treat a new outside model like a new supplier. Someone checks the publisher, licence and model card, loads it in a sandbox, runs safety and quality tests, records it in the AI BOM, and only then allows it into production. Updates go through the same gate.</p>')}
''', kw=['beginner', 'expert', 'model intake'])

K.lesson('recap', 'Chapter summary', f'''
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
