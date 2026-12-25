"""Run examples of a topic file, or of any Python file with a CODES dict, and print the real output.
Nothing is written to a page. Use it to see what a program does before you write about it.
  python3 tools/js-build/try.py FILE.py [key ...]"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import build  # noqa: E402

if len(sys.argv) < 2:
    sys.exit(__doc__)
spec = importlib.util.spec_from_file_location('topic', sys.argv[1])
topic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(topic)
try:
    for key in sys.argv[2:] or topic.CODES:
        c = topic.CODES[key]
        if c['t'] == 'show':
            continue
        print('=====', key)
        try:
            res = build.run_spec(c)
        except SystemExit as e:
            print('FAILED', e)
            continue
        print(build.trim(res['out'], c))
        if c.get('log') and res.get('log'):
            print('--- server log\n' + build.trim(res['log'], build.log_rules(c)))
        print(f'(exit code {res["code"]}' + (f', server {res["scode"]}' if 'scode' in res else '') + ')')
finally:
    build.pg_stop()
