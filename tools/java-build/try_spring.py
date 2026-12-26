"""Run boot examples of a topic file, or of any Python file with a CODES dict, and print the real output of each step.
Nothing is written to a page. Use it to see what a program does before you write about it.
  python3 tools/java-build/try_spring.py FILE.py [key ...]"""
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
for key in sys.argv[2:] or topic.CODES:
    if topic.CODES[key]['t'] == 'show':
        continue
    print('=====', key)
    try:
        res = build.run_spec(topic.CODES[key])
    except SystemExit as e:
        print('FAILED', e)
        continue
    if 'steps' not in res:
        print(res.get('out'), res.get('err'), res['code'])
        continue
    for st in res['steps']:
        print('$', st['shown'] or st['k'], f'(exit code {st["code"]})')
        print(st['out'])
