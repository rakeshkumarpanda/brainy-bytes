"""Boxes the Ethical Hacking (Defence) topic files use on top of cvkit, coreaikit, pykit and cykit.

    risk(text)                 the one paragraph that names what an attack puts at risk, in plain words. This
                               subject never goes further than that on the attacking side.
    teams(red, blue, purple)   what each team does about this topic in real time
    setup(title, rows)         software setup steps for a defender tool: rows are (where, what to do)
    detect(title, rows)        what to look for: rows are (signal, where it shows up, what to do)
    lab(text)                  how to practise in a legal training lab on your own computer
    attck(rows)                MITRE ATT&CK and D3FEND mapping: rows are (tactic or technique, defence)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
from cvkit import table


def risk(text):
    return f'<div class="eh-risk"><b>What is at risk</b><div>{text}</div></div>'


def teams(red, blue, purple):
    return ('<div class="eh-teams">'
            f'<div class="eh-team red"><b>Red team</b><p>{red}</p></div>'
            f'<div class="eh-team blue"><b>Blue team</b><p>{blue}</p></div>'
            f'<div class="eh-team purple"><b>Purple team</b><p>{purple}</p></div></div>')


def setup(title, rows):
    items = ''.join(f'<li><b>{w}</b> {t}</li>' for w, t in rows)
    return f'<div class="eh-setup"><b>Set it up: {title}</b><ol>{items}</ol></div>'


def detect(title, rows):
    return f'<p class="eh-cap">{title}</p>' + table(['Signal', 'Where it shows up', 'What the defender does'], [list(r) for r in rows], 'eh-det')


def lab(text):
    return f'<div class="cy-safe eh-lab"><b>Practise in a legal lab</b><div>{text}</div></div>'


def attck(rows):
    return table(['MITRE ATT&amp;CK', 'Defence (D3FEND style)'], [list(r) for r in rows], 'eh-map')
