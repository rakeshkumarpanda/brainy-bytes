"""Run the programs of an Axum topic file and print what they really did. No page is written.
  python3 tools/rust-build/try.py axum-topics/01-rs-axum-app.py [key ...]
The file may also be a scratch file that only calls prog() and serve(). With keys, only those programs run."""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
os.environ['AX_PRINT'] = '1'
for d in ('cv-build', 'ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.insert(0, HERE)
import axumkit  # noqa: E402

path, keys = sys.argv[1], set(sys.argv[2:])
if not os.path.exists(path):
    path = os.path.join(HERE, path)
if keys:
    for name in ('serve', 'prog'):
        real = getattr(axumkit, name)
        setattr(axumkit, name, lambda key, *a, _real=real, **k: _real(key, *a, **k) if key in keys else '')
runpy.run_path(path)
