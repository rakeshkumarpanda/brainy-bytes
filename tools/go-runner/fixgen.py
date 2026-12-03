"""Rewrite yaegi's copy of the slices package (stdlib/generic/go1_22_slices_slices.go.txt in the vendor folder) so it
works in the interpreter. yaegi v0.16.3 cannot instantiate functions written as Name[S ~[]E, E any](s S) S, and it has
no clear builtin. Each such function is rewritten to take and return a plain []E, and clear(x) becomes a small loop.
Called by build.sh after the patches.  python3 fixgen.py <vendor/github.com/traefik/yaegi>"""
import re
import sys

path = sys.argv[1] + '/stdlib/generic/go1_22_slices_slices.go.txt'
src = open(path, encoding='utf-8').read()
funcs = re.split(r'(?m)^(?=func )', src)
out = []
for f in funcs:
    m = re.match(r'func (\w+)\[S ~\[\]E, E ([\w.]+)\]', f)
    if m:
        end = f.find('\n}\n')
        body, rest = (f[:end + 3], f[end + 3:]) if end >= 0 else (f, '')
        body = body.replace(f'[S ~[]E, E {m.group(2)}]', f'[E {m.group(2)}]', 1)
        body = re.sub(r'\bS\b', '[]E', body).replace('[[]E]', '[E]')
        f = body + rest
    out.append(f)
src = ''.join(out)
src = re.sub(r'\bclear\(', 'bbClear(', src)
src += '\n// bbClear sets every element to its zero value, like the clear builtin.\nfunc bbClear[E any](s []E) {\n\tvar z E\n\tfor i := range s {\n\t\ts[i] = z\n\t}\n}\n'
open(path, 'w', encoding='utf-8').write(src)
