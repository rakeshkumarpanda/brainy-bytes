"""Run programs of the Production web backends part once and print what they print. Writes no page and no cache.

    python tools/python-build/try.py sa_pool alembic_real            programs in prod-topics/src/, by file name
    python tools/python-build/try.py --needs pg,http my_draft.py     any file, with the servers it needs
    python tools/python-build/try.py --twice sa_pool                 two runs, and the lines that differ between them

Without --needs the servers are guessed from the names DATABASE_URL, PG_DSN, REDIS_URL and APP_PORT in the program.
Start here when you write a new program. PROD.md has the whole workflow.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import services as S  # noqa: E402

args = sys.argv[1:]
needs = None
if '--needs' in args:
    i = args.index('--needs')
    needs = args[i + 1].split(',')
    del args[i:i + 2]
twice = '--twice' in args
if twice:
    args.remove('--twice')
for a in args:
    path = a if os.path.exists(a) else os.path.join(HERE, 'prod-topics', 'src', a + '.py')
    src = open(path, encoding='utf-8').read().strip('\n')
    key = os.path.basename(path)[:-3]
    n = needs or S.guess(src)
    print(f'===== {key} ({", ".join(n) or "no server"})', flush=True)
    c = {'src': src, 'stdin': '', 'server': n}
    out = S.run_once(key, c)
    print(out, flush=True)
    if twice:
        old, new = out.split('\n'), S.run_once(key, c).split('\n')
        diff = [(x, y) for x, y in zip(old, new) if x != y]
        print(f'----- {len(diff)} of {len(old)} lines differ in a second run' + ('' if len(old) == len(new) else f' and the length is {len(new)}'))
        for x, y in diff:
            print('  1:', x, '\n  2:', y)
