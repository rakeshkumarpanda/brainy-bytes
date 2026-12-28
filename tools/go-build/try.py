"""Run the programs of one file for the Go services part and print what they really did. No page is written.

  python3 tools/go-build/try.py svc-topics/01-go-gin.py [key ...]

The file may be a whole topic file or a scratch file that only calls goserve(), svcmod(), gorun() or task(). With keys,
only those goserve() and svcmod() programs run. Start here, read the output, then write the prose around it.
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
os.environ['GO_SVC_PRINT'] = '1'
for d in ('cv-build', 'ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.insert(0, HERE)
import svckit  # noqa: E402

path, keys = sys.argv[1], set(sys.argv[2:])
if not os.path.exists(path):
    path = os.path.join(HERE, path)
if keys:
    for name in ('goserve', 'svcmod'):
        real = getattr(svckit, name)
        setattr(svckit, name, lambda key, *a, _real=real, **k: _real(key, *a, **k) if key in keys else '')
runpy.run_path(path)
