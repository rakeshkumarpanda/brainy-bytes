"""Boxes the Edge AI and Small Models topic files use on top of cvkit, coreaikit, pykit, mlkit, cykit and gakit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject, or to a chapter of this one
                                (checked against data/catalog.js, see PLANNED)
    budget(rows)                a table of device budgets: rows are (device, compute, memory, power, typical model)
    tradeoff(rows)              rows are (choice, you gain, you pay)
    gotcha(text)                a common mistake box
    ondevice(text)              a box that says what really happens on the device (a phone, a board, a browser)
    browser(name, title, text)  a live demo that runs a real ONNX model in this page with onnxruntime-web
                                (assets/eawidgets.js mounts every .ea-live[data-live] element)
    setup, lab, stack           from gakit (software setup steps, a hands on lab, a table of real tools)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import os
import re

from cvkit import table
from gakit import setup, lab, stack  # noqa: F401  (re-exported for the topic files)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_cat = None
# every chapter of this subject: links to chapters of later sections are allowed before they are built, and the final
# full build checks every one of them against the catalog again
PLANNED = {'ea-' + s for s in (
    'intro hardware budget lab mobilenet slm distill nas quant ptq qat llmquant prune lowrank onnx ort ortquant browser '
    'runtimes mobile llmlocal tinyml vision pc bench hybrid federated mlops security cases careers').split()}


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'edge-ai' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def budget(rows):
    return table(['Device', 'Compute', 'Memory', 'Power', 'Typical model'], [list(r) for r in rows], 'ea-bud')


def tradeoff(rows):
    return table(['Choice', 'What you gain', 'What you pay'], [list(r) for r in rows], 'ea-trade')


def gotcha(text):
    return f'<div class="ea-gotcha"><b>Common mistake</b><div>{text}</div></div>'


def ondevice(text):
    return f'<div class="ea-dev"><b>What happens on the device</b><div>{text}</div></div>'


def browser(name, title, text):
    return (f'<div class="ea-live" data-live="{name}"><div class="ea-live-h"><b>Live in your browser: {title}</b>'
            f'<span>{text}</span></div><div class="ea-live-b"><p class="ea-live-wait">Press <b>Load the model</b> to download a '
            'tiny ONNX model and ONNX Runtime Web (about 15 MB, once) and run it on this device.</p></div></div>')
