"""Runs inside GDB (rust-gdb -batch -x gdbrec.py). Steps through main.rs line by line and writes a recording.

Environment: RS_OUT (where the program's stdout goes), RS_IN (stdin file), RS_REC (where the JSON recording goes),
RS_MAX (step limit). The recording has the same shape as tools/py-build/pytrace.py, so assets/cv.js can replay it.
"""
import json
import os
import re

import gdb

OUT, INP, REC = os.environ['RS_OUT'], os.environ['RS_IN'], os.environ['RS_REC']
MAX = int(os.environ.get('RS_MAX', '600'))
SRC = 'main.rs'

gdb.execute('set pagination off')
gdb.execute('set confirm off')
gdb.execute('set print pretty off')
gdb.execute('set print address off')
gdb.execute('set print elements 30')
gdb.execute('set width 0')
gdb.execute('set style enabled off')
gdb.execute('set debuginfod enabled off', to_string=True)
gdb.execute('break main::main', to_string=True)
gdb.execute(f'run > {OUT} < {INP} 2>&1', to_string=True)


def here(f):
    try:
        s = f.find_sal()
        return s.symtab is not None and os.path.basename(s.symtab.filename) == SRC
    except Exception:
        return False


SRC_TEXT = os.environ.get('RS_SRC', '')
SYNTH = {'iter', 'residual', 'val', 'args', 'self_'}


def real_name(n):
    """Hide names the compiler makes up (the for loop's iter, the ? operator's residual) unless the program binds them."""
    if n.startswith('_') and n.startswith('__') or '$' in n:
        return False
    if n in SYNTH:
        return bool(re.search(r'(?:let\s+(?:mut\s+)?|for\s+|\(|,\s*|\|)' + re.escape(n) + r'\b', SRC_TEXT))
    return True


def short(t):
    t = re.sub(r'\b(?:alloc|core|std|main)::(?:[A-Za-z_]+::)*', '', t)
    return t


def fmt(v, depth=0, name=''):
    """A value written the way Rust's {:?} would show it, as far as GDB can tell."""
    if depth > 3:
        return '...'
    try:
        code = v.type.strip_typedefs().code
        if code in (gdb.TYPE_CODE_PTR, gdb.TYPE_CODE_REF) and gdb.default_visualizer(v) is None:
            # GDB shows both &T and Box<T> as a pointer, so the source decides how to write it
            try:
                inner = fmt(v.dereference(), depth + 1)
            except Exception:
                return '(pointer)'
            kind = PTRKIND.get(name, '&')
            return f'Box({inner})' if kind == 'box' else f'(raw pointer to {inner})' if kind == 'raw' else '&' + inner
        vis = gdb.default_visualizer(v)
        if vis is not None:
            hint = vis.display_hint() if hasattr(vis, 'display_hint') else None
            ts = vis.to_string() if hasattr(vis, 'to_string') else ''
            if hint == 'string':
                s = ts.string() if hasattr(ts, 'string') else str(ts)
                s = str(s)
                return s if s.startswith('"') else '"' + s + '"'
            if hasattr(vis, 'children'):
                kids = []
                for i, (name, child) in enumerate(vis.children()):
                    if i >= 24:
                        kids.append(('...', None))
                        break
                    kids.append((name, child))
                vals = [fmt(c, depth + 1) if isinstance(c, gdb.Value) else ('...' if c is None else str(c)) for _, c in kids]
                tname = short(str(ts) if ts is not None else '')
                if hint == 'map':
                    pairs = [f'{vals[i]}: {vals[i + 1]}' for i in range(0, len(vals) - 1, 2)]
                    return '{' + ', '.join(pairs) + '}'
                if hint == 'array':
                    head = '&' if tname.startswith('&') else '' if tname.startswith('Vec') or tname == '' or tname.startswith('[') else re.sub(r'\(size=\d+\)', '', tname) + ' '
                    return head + '[' + ', '.join(vals) + ']'
                names = [n for n, _ in kids]
                base = re.sub(r'\(size=\d+\)|<.*>', '', tname)
                if names and all(re.match(r'^\[?\d+\]?$|^__\d+$', n) for n in names):
                    return f'{base}({", ".join(vals)})' if base else '(' + ', '.join(vals) + ')'
                if names:
                    return f'{base} {{ ' + ', '.join(f'{n}: {x}' for n, x in zip(names, vals)) + ' }'
                return base or str(ts)
            if ts is not None:
                return short(str(ts))
        return short(str(v)).replace('\n', ' ')
    except Exception as e:
        return '?'


PTRKIND = {}
for m in re.finditer(r'let\s+(?:mut\s+)?(\w+)\s*(?::\s*([^=]+?))?\s*=\s*([^;]+)', SRC_TEXT):
    ty, init = m.group(2) or '', m.group(3)
    if ty.startswith('Box') or init.startswith('Box::'):
        PTRKIND[m.group(1)] = 'box'
    elif ty.lstrip().startswith('*') or re.search(r'as\s+\*(?:const|mut)|addr_of|&raw', init):
        PTRKIND[m.group(1)] = 'raw'


def tidy(t):
    t = re.sub(r"\b\d+ ('(?:[^'\\]|\\.)+')", r'\1', t)               # GDB writes chars as 97 'a'
    t = re.sub(r'\b[A-Za-z_]\w*<[^()]*?>::(?=[A-Z])', '', t)             # Option<i32>::Some(5) -> Some(5)
    t = re.sub(r'([A-Za-z_]\w*) \{(?=\w+: )', r'\1 { ', t)
    t = re.sub(r'\s+', ' ', t)
    return t if len(t) <= 90 else t[:87] + '...'


def label(f):
    n = f.name() or '?'
    n = re.sub(r'^main::', '', n)
    n = re.sub(r'<.*>', '', n) if len(n) > 40 else n
    return n + '()'


def locals_of(f):
    out = {}
    try:
        b = f.block()
    except RuntimeError:
        return out
    seen = set()
    line = f.find_sal().line
    while b is not None:
        for s in b:
            if not (s.is_variable or s.is_argument) or s.name in seen:
                continue
            if s.line and s.line >= line and not s.is_argument:
                continue   # declared on this line or later: not alive yet
            seen.add(s.name)
            try:
                if not real_name(s.name):
                    continue
                v = s.value(f)
                out[s.name] = tidy(fmt(v, 0, s.name))
            except Exception:
                pass
        if b.function:
            break
        b = b.superblock
    return out


steps, state = [], {'vars': {}, 'stack': None, 'olen': 0}
cut = False


def snap(ev='line'):
    global cut
    f = gdb.selected_frame()
    frames, g = [], f
    while g is not None:
        if here(g):
            frames.append(g)
        g = g.older()
    frames.reverse()
    st = {'l': f.find_sal().line, 'ev': ev}
    stack = [label(g) for g in frames]
    if stack != state['stack']:
        st['s'] = stack
        state['stack'] = stack
    cur = {'L.' + k: v for k, v in locals_of(f).items()}
    d = {k: v for k, v in cur.items() if state['vars'].get(k) != v}
    for k in state['vars']:
        if k not in cur:
            d[k] = None
    if d:
        st['d'] = d
    state['vars'] = cur
    o = open(OUT, encoding='utf-8', errors='replace').read()
    if len(o) > state['olen']:
        st['o'] = o[state['olen']:]
        state['olen'] = len(o)
    steps.append(st)


def alive():
    try:
        return gdb.selected_inferior().pid != 0 and gdb.selected_thread() is not None
    except Exception:
        return False


last = None
depth0 = None
while alive():
    f = gdb.selected_frame()
    if here(f):
        key = (f.find_sal().line, str(f))
        n = 0
        g = f
        while g is not None:
            n += 1
            g = g.older()
        if last is None or key != last[0]:
            ev = 'line'
            if last is not None and n > last[1]:
                ev = 'call'
            snap(ev)
            last = (key, n)
            if len(steps) >= MAX:
                cut = True
                break
        try:
            gdb.execute('step', to_string=True)
        except gdb.error:
            break
    else:
        try:
            gdb.execute('finish', to_string=True)
        except gdb.error:
            try:
                gdb.execute('step', to_string=True)
            except gdb.error:
                break

if alive():
    gdb.execute('kill', to_string=True)
o = open(OUT, encoding='utf-8', errors='replace').read()
m = re.search(r"thread '[^']+'(?: \(\d+\))? panicked", o)
err = o[m.start():].strip() if m else None
tail = o[state['olen']:]
if m and m.start() >= state['olen']:
    tail = o[state['olen']:m.start()]   # the panic message is shown once, in the Error box
json.dump({'steps': steps, 'tail': tail.rstrip('\n') + ('\n' if tail.strip() else ''), 'err': err, 'cut': cut}, open(REC, 'w'))
