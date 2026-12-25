# Production web backends (Python): guide for the next writer

Part `prod` of the Python subject. Topic files: `tools/python-build/prod-topics/NN-<slug>.py`. Programs: `prod-topics/src/<key>.py`. Chapters 1 to 4 are written (py-fastapi-project, py-sqlalchemy-async, py-fastapi-testing, py-web-jobs). Chapters 5 to 9 are planned: py-fastapi-stream, py-web-observe, py-fastapi-ship, py-django-async-perf, py-django-ship.

## Set up once

```
uv venv /tmp/<task>/venv --python 3.14
VIRTUAL_ENV=/tmp/<task>/venv uv pip install -r tools/python-build/requirements.txt -r tools/python-build/requirements-prod.txt
export BB_PG=127.0.0.1:5661 BB_REDIS=127.0.0.1:6661 BB_HTTP_PORTS=8661-8669     # your own ports, or two builds collide
```

If nothing answers on the PostgreSQL or Redis port, the build starts a server there with its data in `/tmp/bb-prod-pg-<port>` and stops it at the end. It needs `/usr/lib/postgresql/16/bin` (or `BB_PG_BIN`), `psql`, `redis-server` and `redis-cli`. As root it runs PostgreSQL as the user postgres.

## Work loop

```
PY=/tmp/<task>/venv/bin/python
$PY tools/python-build/try.py sa_pool                       # run a program once and print its output, no page. Start here
$PY tools/python-build/try.py --twice sa_pool               # which lines change from run to run
$PY tools/python-build/build.py --part prod --fast <slug>   # build one page and the catalog block pyProdModules
python3 tools/path-build/build.py python --no-sheet         # tabs, Listen bar, page counts in the catalog
python3 tools/md3-build/inject.py content/python/<slug>.html
python3 /mnt/project-files/system-design-course/prose.py content/python/<slug>.html
node tools/why-build/check.js python                        # and once more with --width 390. It brings its own web server
git status                                                  # then git checkout the pages that you did not mean to change
```
