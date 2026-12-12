"""Build the Zero Trust and Cloud Identity subject (content/zero-trust/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations                  found-topics/  what identity is, zero trust principles, NIST SP 800-207 and the CISA
                                              maturity model, the cryptography identity needs, your identity lab
  Authentication and passkeys  authn-topics/  passwords under NIST SP 800-63B-4, MFA and TOTP, WebAuthn, passkeys,
                                              sessions, identity proofing and account recovery
  OAuth 2.0 and OpenID Connect oauth-topics/  roles and scopes, the code flow with PKCE, tokens, JWT checks, OpenID
                                              Connect, other grants, OAuth security (RFC 9700, DPoP, FAPI 2.0),
                                              SAML and SCIM
  Cloud IAM                    iam-topics/    access models and policy engines, AWS IAM, Microsoft Entra ID, Google
                                              Cloud IAM, workload identity, governance and privileged access
  Zero trust in practice       arch-topics/   device trust, ZTNA, continuous evaluation, protecting data, AI agent and
                                              MCP identity, the roadmap
  Detection and careers        ops-topics/    identity threat detection, real breaches, digital wallets, careers

The subject is about defence. Every attack is named in plain words and the chapters go deep on prevention,
detection and response.

The pages reuse tools/cv-build/build.py exactly like tools/aisec-build/build.py, with the kits in cvkit, coreaikit,
pykit, mlkit, cykit, gakit and ztkit.py in this folder. Python examples are recorded line by line (K.code). Examples
in more than one language use ztkit.poly(): each language runs for real when the page is built (Python with CPython,
JavaScript with Node.js, TypeScript checked by tsc in strict mode and then run by Node.js), and the reader can run any
of them line by line in the Code Playground that assets/playside.js opens next to the lesson. Animations live in
assets/ztwidgets.js on top of assets/cvviz.js and MLZ.trace (assets/mlwidgets.js). The Material 3 layer is added with
tools/md3-build/inject.py.

Use Python 3.14 (the browser runs Pyodide 314.0.7), Node.js 22 or newer and TypeScript 5:
  uv venv /tmp/claude-0/ztenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/ztenv uv pip install numpy bs4
  (cd /tmp/claude-0/tsbox && npm i typescript@5 @types/node)     or set ZT_TSC to a tsc binary
  /tmp/claude-0/ztenv/bin/python tools/zt-build/build.py [--part found|authn|oauth|iam|arch|ops] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js zero-trust
The interview page:  python3 tools/interview-build/build.py --run zero-trust
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'zero-trust'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'ztwidgets.js']
BASE = {'builder': 'tools/zt-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'zt.css'],
        'body': 'cvp aip caip pyp mlp cyp gap ztp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'ZT',
        'name': 'Zero Trust and Cloud Identity', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'ztFoundModules'},
    {'part': 'authn', 'part_name': 'Authentication and passkeys', 'topics': 'authn-topics', 'func': 'ztAuthnModules'},
    {'part': 'oauth', 'part_name': 'OAuth 2.0 and OpenID Connect', 'topics': 'oauth-topics', 'func': 'ztOauthModules'},
    {'part': 'iam', 'part_name': 'Cloud IAM', 'topics': 'iam-topics', 'func': 'ztIamModules'},
    {'part': 'arch', 'part_name': 'Zero trust in practice', 'topics': 'arch-topics', 'func': 'ztArchModules'},
    {'part': 'ops', 'part_name': 'Detection and careers', 'topics': 'ops-topics', 'func': 'ztOpsModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python (and NumPy where imported) on made up data.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/zt-build/build.py */\n'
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
    import ztkit
    pyfiles.header = header
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='zt-' + P['part'] + '-build')
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
            ztkit.write_files(os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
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
