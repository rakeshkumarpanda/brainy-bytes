"""Build the Ethical Hacking (Defence) subject (content/ethical-hacking/) from the topic files in this folder.

This subject teaches the defensive side of ethical hacking: what each kind of attack puts at risk, in plain words,
and then in depth how Blue teams prevent it, harden systems against it, detect it and respond to it, and how Red,
Blue and Purple teams work together in real time. It does not teach attack walkthroughs or offensive tool usage.
Hands on work happens in made up data inside the page (Python in the browser and step by step animations) and in
legal training labs that the learner installs on their own computer.

Seven sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations of defence          found-topics/   ethics and law, team roles, defence frameworks, home lab
  Defending web applications      web-topics/     the OWASP Top 10:2025 from the defender's side
  Network, wireless and email     net-topics/     segmentation, network detection, WiFi, DNS and email
  Identity and endpoint           ident-topics/   credentials, Linux and Windows hardening, Active Directory,
                                                  endpoint monitoring, malware defence
  Detection and response          soc-topics/     SIEM, detection engineering, hunting, incident response,
                                                  phishing response, ransomware readiness, deception
  Cloud, containers, mobile, IoT  cloud-topics/   cloud, Kubernetes, mobile, IoT and OT, cryptographic failures
  Purple teaming and programmes   purple-topics/  purple exercises, vulnerability management, disclosure
                                                  programmes, metrics, careers and revision

The pages reuse tools/cv-build/build.py exactly like tools/cyber-build/build.py, with the kits in cvkit, coreaikit,
pykit, tools/cyber-build/cykit.py and ehkit.py in this folder. Animations live in assets/ehwidgets.js on top of
assets/cvviz.js and MLZ.trace (assets/mlwidgets.js), with the CYZ and CYP helpers from cywidgets.js and
cywidgets4.js. After the pages are written the Material 3 layer is added with tools/md3-build/inject.py.

Use Python 3.14 (the browser runs Pyodide 314.0.7):
  uv venv /tmp/claude-0/ehenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/ehenv uv pip install numpy bs4
  /tmp/claude-0/ehenv/bin/python tools/eh-build/build.py [--part found|web|net|ident|soc|cloud|purple] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js ethical-hacking
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'ethical-hacking'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'ehwidgets.js']
BASE = {'builder': 'tools/eh-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'eh.css'],
        'body': 'cvp aip caip pyp mlp cyp ehp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'EH',
        'name': 'Ethical Hacking (Defence)', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations of defence', 'topics': 'found-topics', 'func': 'ehFoundModules'},
    {'part': 'web', 'part_name': 'Defending web applications', 'topics': 'web-topics', 'func': 'ehWebModules'},
    {'part': 'net', 'part_name': 'Network, wireless and email defence', 'topics': 'net-topics', 'func': 'ehNetModules'},
    {'part': 'ident', 'part_name': 'Identity and endpoint defence', 'topics': 'ident-topics', 'func': 'ehIdentModules'},
    {'part': 'soc', 'part_name': 'Detection and response', 'topics': 'soc-topics', 'func': 'ehSocModules'},
    {'part': 'cloud', 'part_name': 'Cloud, containers, mobile, IoT and crypto', 'topics': 'cloud-topics', 'func': 'ehCloudModules'},
    {'part': 'purple', 'part_name': 'Purple teaming and programmes', 'topics': 'purple-topics', 'func': 'ehPurpleModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>\n'
            '# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/eh-build/build.py */\n'
            f'function {fn}() {{ return []; }}\n')
    if stub in text:
        open(path, 'w', encoding='utf-8').write(text.replace(stub, ''))


def main():
    args = sys.argv[1:]
    only, fast = None, False
    if '--fast' in args:
        fast = True
        args.remove('--fast')
    if args[:1] == ['--part']:
        only, args = args[1], args[2:]
    import pyfiles
    pyfiles.header = header
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='eh-' + P['part'] + '-build')
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
            pyfiles.write_all([T for T in chs if not args or T['slug'] in args], os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
        every += chs
    pages = sorted(glob.glob(os.path.join(B.ROOT, 'content', SUBJECT, '*.html')))
    if pages:
        subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *pages], check=True,
                       stdout=subprocess.DEVNULL)
    if fast or not every:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
