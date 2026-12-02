"""Boxes the Generative AI and LLM Engineering topic files use on top of cvkit, coreaikit, pykit, mlkit and cykit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject (checked against data/catalog.js),
                                used instead of repeating what NLP, Deep Learning or MLOps already teach
    setup(title, rows)          software setup steps: rows are (where, what to do)
    lab(title, text)            a hands on lab to do on your own computer
    api(title, src, notes, lang)
                                a listing that calls a real model API. It is never run when the page is built,
                                because it needs an API key, and the page says so
    stack(rows)                 a table of real tools: rows are (tool, what it does, when to pick it)
    MODELS                      current Claude model ids used in examples

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import os
import re

from cvkit import table
from pykit import show

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = {'opus': 'claude-opus-5-5', 'sonnet': 'claude-sonnet-5-5', 'haiku': 'claude-haiku-5-5'}
_cat = None
# chapters of this subject that later parts add: links to them are allowed before they are built, and the final full
# build checks every one of them against the catalog again
PLANNED = {'ga-agent', 'ga-patterns', 'ga-multi', 'ga-mcp', 'ga-frameworks', 'ga-finetune', 'ga-lora', 'ga-align',
           'ga-local', 'ga-multimodal', 'ga-eval', 'ga-guard', 'ga-llmops', 'ga-serve', 'ga-cases', 'ga-careers'}


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'genai' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def setup(title, rows):
    items = ''.join(f'<li><b>{w}</b> {t}</li>' for w, t in rows)
    return f'<div class="ga-setup"><b>Set it up: {title}</b><ol>{items}</ol></div>'


def lab(title, text):
    return f'<div class="ga-lab"><b>Hands on lab: {title}</b><div>{text}</div></div>'


def api(title, src, notes=None, lang='python'):
    return show(title, src, notes, lang) + ('<div class="py-local"><b>Run this one on your own computer.</b> It calls a real model '
                                            'over the internet, so it needs an API key in an environment variable and it costs a '
                                            'little money per call. It is not run when this page is built.</div>')


def stack(rows):
    return table(['Tool', 'What it does', 'When to pick it'], [list(r) for r in rows], 'ga-stack')
