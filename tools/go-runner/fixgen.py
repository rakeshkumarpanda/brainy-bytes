"""Source fixes applied to the vendored yaegi after the patches (called by build.sh).

1. Rewrite yaegi's copy of the slices package (stdlib/generic/go1_22_slices_slices.go.txt in the vendor folder) so it
works in the interpreter. yaegi v0.16.3 cannot instantiate functions written as Name[S ~[]E, E any](s S) S, and it has
no clear builtin. Each such function is rewritten to take and return a plain []E, and clear(x) becomes a small loop.

2. When a function literal has a nil wrapper (rval) at the moment it is called, run it as interpreted code instead of
   calling the nil wrapper, and copy the function value out of its frame slot so a loop that starts goroutines
   cannot overwrite it before the goroutine calls it ("call of nil function").
3. Give every call fresh result slots, so named results start at zero each time.
4. Start interpreted goroutines through bbGo, which swallows the panic a goroutine hits when the runner stops a
   recording early (BBStopping is set). Without it one such goroutine crashes the whole runner.

python3 fixgen.py <vendor/github.com/traefik/yaegi>"""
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

run = sys.argv[1] + '/interp/run.go'
src = open(run, encoding='utf-8').read()
for a, b in [('go callf(in)', 'bbGo(func() { callf(in) })'),
             ('go runCfg(def.child[3].start, nf, def, n)', 'bbGo(func() { runCfg(def.child[3].start, nf, def, n) })'),
             ('\t\tif ok {\n\t\t\tbf = def.rval\n\t\t}\n\t\tf.mutex.Unlock()',
              '\t\tif ok {\n\t\t\tbf = def.rval\n\t\t\tif bf.IsValid() && bf.Kind() == reflect.Func && bf.IsNil() {\n\t\t\t\tbf = reflect.Value{}\n\t\t\t}\n\t\t}\n\t\tbf = bbCopy(bf)\n\t\tf.mutex.Unlock()'),
             # results get a slot of their own and are copied to the caller after the call. yaegi let them share the slot of
             # the caller's variable, so a named result started with the old value when a call ran again in a loop
             ('\t\t\tif v != nil {\n\t\t\t\tnf.data[i] = v(f)\n\t\t\t} else {\n\t\t\t\tnf.data[i] = reflect.New(def.types[i]).Elem()\n\t\t\t}',
              '\t\t\t_ = v\n\t\t\tnf.data[i] = reflect.New(def.types[i]).Elem()'),
             # return y, x with the named results x and y: read every value before the first slot is written
             ('f.data[0].Set(v0(f))\n\t\t\tf.data[1].Set(v1(f))', 'a, b := bbCopy(v0(f)), bbCopy(v1(f))\n\t\t\tf.data[0].Set(a)\n\t\t\tf.data[1].Set(b)'),
             ('\t\t\tfor i, value := range values {\n\t\t\t\tf.data[i].Set(value(f))\n\t\t\t}\n\t\t\treturn nil',
              '\t\t\tgot := make([]reflect.Value, len(values))\n\t\t\tfor i, value := range values {\n\t\t\t\tgot[i] = bbCopy(value(f))\n\t\t\t}\n\t\t\tfor i, v := range got {\n\t\t\t\tf.data[i].Set(v)\n\t\t\t}\n\t\t\treturn nil'),
             ('go callFn(value(f), in)', 'fv := value(f)\n\t\t\tbbGo(func() { callFn(fv, in) })')]:
    if a not in src:
        raise SystemExit('fixgen: not found in run.go: ' + a)
    src = src.replace(a, b)
open(run, 'w', encoding='utf-8').write(src)

# return a, b, len(q): yaegi wrote the result of a builtin into the first result slot, whatever its place in the list was
cfg = sys.argv[1] + '/interp/cfg.go'
src = open(cfg, encoding='utf-8').read()
a = '''				case n.anc.kind == returnStmt:
					// Store result directly to frame output location, to avoid a frame copy.
					n.findex = 0
				case bname == "cap"'''
if a not in src:
    raise SystemExit('fixgen: the builtin return was not found in cfg.go')
src = src.replace(a, a.replace('n.anc.kind == returnStmt:', 'n.anc.kind == returnStmt && len(n.anc.child) == 1:'))
open(cfg, 'w', encoding='utf-8').write(src)
open(sys.argv[1] + '/interp/bb_stop.go', 'w').write('''package interp

import "sync/atomic"

// BBStopping is set by the Brainy Bytes Go runner while it stops a recording early.
var BBStopping atomic.Bool

func bbGo(f func()) {
	go func() {
		defer func() {
			if r := recover(); r != nil {
				if BBStopping.Load() {
					return
				}
				panic(r)
			}
		}()
		f()
	}()
}
''')
