"""Boxes the AI Security and Responsible AI topic files use on top of cvkit, coreaikit, pykit, mlkit, cykit and gakit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject, or a later chapter of this one
                                (checked against data/catalog.js, see PLANNED)
    risk(text)                  the one plain paragraph that names what an attack puts at risk. This subject never
                                goes further than that on the attacking side.
    controls(rows)              defences: rows are (control, what it does, where it lives in the system)
    detect(rows)                what to watch for: rows are (signal, where it shows up, what to do)
    sandbox(text)               how to test this safely: only your own systems, written permission, a sandbox
    law(rows)                   a dated table: rows are (date, what happened or applies)
    setup, lab, stack           from gakit (software setup steps, a hands on lab, a table of real tools)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import os
import re

from cvkit import table
from gakit import setup, lab, stack  # noqa: F401  (re-exported for the topic files)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_cat = None
# chapters of this subject that later sections add: links to them are allowed before they are built, and the final
# full build checks every one of them against the catalog again
PLANNED = {'as-' + s for s in (
    'intro threats principles threatmodel lab inject jailbreak leak output agent dos evasion poison privacy extract supply '
    'fair explain transp content human mrm nist iso euact global impact redteam eval monitor sdlc careers').split()}


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'ai-security' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def risk(text):
    return f'<div class="as-risk"><b>What is at risk</b><div>{text}</div></div>'


def controls(rows):
    return table(['Defence', 'What it does', 'Where it lives'], [list(r) for r in rows], 'as-ctl')


def detect(rows):
    return table(['Signal', 'Where it shows up', 'What the defender does'], [list(r) for r in rows], 'as-det')


def sandbox(text):
    return f'<div class="as-sandbox"><b>Test it safely</b><div>{text}</div></div>'


def law(rows):
    return table(['When', 'What happened or applies'], [list(r) for r in rows], 'as-law')
