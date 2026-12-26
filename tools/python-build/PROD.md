# Production web backends (Python): guide for the next writer

Part `prod` of the Python subject. Topic files: `tools/python-build/prod-topics/NN-<slug>.py`. Programs: `prod-topics/src/<key>.py`. All 9 chapters are written: step 1 py-fastapi-project, py-sqlalchemy-async, py-fastapi-testing, py-web-jobs; step 2 py-fastapi-stream, py-web-observe, py-fastapi-ship; step 3 py-django-async-perf, py-django-ship.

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
python3 tools/md3-build/inject.py content/python/<slug>.html
python3 /mnt/project-files/system-design-course/prose.py content/python/<slug>.html      # words per lesson
node tools/why-build/check.js python                        # and once more with --width 390. It brings its own web server
git status                                                  # then git checkout the pages that you did not mean to change
```

Commit after every chapter. Without `--fast` the build also writes both cheatsheets and their PDFs (10 s, needs headless Chromium). Do that once at the end, then run the inject command on `cheatsheet.html` and `cheatsheet-compact.html` too. `tools/path-build` does not know the subject python, so it is not part of the loop.

## Where things go

| What | File |
|---|---|
| Chapter text, quiz, problems, assignments | `prod-topics/NN-<slug>.py`. Copy `03-py-fastapi-testing.py` as the model |
| Programs | `prod-topics/src/<key>.py`, one file per program, start with a comment that says what it shows and what to install |
| Recorded output | `prod-cache/<slug>/<key>.json`, commit it. A new build reuses it until the source or a named package version changes |
| Packages | pin in `requirements-prod.txt`, and add a line to `PKGS` in `services.py` |
| Animations | `assets/pyprodviz.js` (chapters 1 to 4 and the engine), `assets/pyprodviz2.js` (chapters 5 to 9) |
| Question, rule and takeaway of each animation | `assets/why/python.js` |

## Program boxes (pykit.py)

- `run(key)`: plain Python that also runs in the page. `local(key, why)`: needs packages or files, but no server.
- `server(key, why, needs=('pg', 'redis', 'http'))`: gets a new empty database, an empty Redis, a free port, in `DATABASE_URL`, `PG_DSN`, `REDIS_URL`, `APP_PORT`. It must fall back to localhost with the standard ports for the reader. It starts and stops its own uvicorn or worker.
- `lines(SRC(key), [(text, note)])`: line notes. The text must stand on one line of the program, and the build stops if it does not.
- `fill(text, name=box)`: puts boxes into `[[name]]`, so the lesson stays a plain string. `show(title, src, {line: note}, lang=)`: code that is not run (YAML, config).
- Print only what is the same in every run. `try.py --twice` shows what differs. Round times to what the text needs, and put a sleep into races so that they always happen.
- Write the prose after you have seen the output, then compare every number in the text with the cached json.

## Animations

`PPV.cards(name, spec)` draws columns of cards and `PPV.lanes(name, spec)` draws bars on a time line. The frame format is at the top of `assets/pyprodviz.js`. Only `frames(p)` is new for each animation. Start each `say` with one short bold sentence. In lanes a bar must end before `max`, and labels in bars under 1 second must be two or three letters. Widget names are unique over the whole subject.

## Rules the build enforces, and some it does not

- 10 calc problems with 3 steps each, 12 quiz questions, 3 assignments whose solutions pass, LeetCode numbers that no other Python chapter uses. Taken in this part: see `lc(` in the topic files. Call `spread(K, seed)` after the quiz, so that the right answer (written first) moves.
- `step=(1, ...)` must be the same text in all chapters of a step. Step 2 is `py-p2`, step 3 is `py-p3`.
- `desc` is escaped, so no HTML entities in it. Text in lessons needs `&lt;` and no dashes, semicolons, hashtags or rhetorical questions.
- Look at every lesson at 390 wide. Long words in inline code break by themselves (`assets/python.css`), long lines in boxes scroll.

## Facts that surprised us (all checked in 2026-12)

- FastAPI: the code after `yield` runs after the answer. A dependency that commits needs `Depends(x, scope="function")` (since 0.121.0). Lifespan dependencies, `Depends(x, scope="lifespan")`, exist since 0.166.0, and ASGITransport needs `LifespanManager` for them. Overrides for them must be set before the start.
- SQLAlchemy 2.1: `sqlalchemy[asyncio]` is needed for greenlet. Autoflush runs before every statement.
- pytest-asyncio: set both loop scopes to session, or the pool fails with "attached to a different loop".
- Celery: `acks_late` alone still loses the job of a killed child. `task_reject_on_worker_lost` is needed too, and the worker notices a dead child only after about 10 s.
- Django 6: the Tasks framework has no worker. `django-tasks-db` 0.13.0 has one, without automatic retries.
- Line by line recording is off for server programs, because tracing made one hang.
- Models in one file: `class Shop(AppConfig): name, label, path = __name__, "shop", "."` with `INSTALLED_APPS=[__name__ + ".Shop"]`. With only `app_label` in Meta the reverse relations are missing.
- Django ORM in async code: `gather` over ORM calls in one request runs them one after the other, on one connection. Under ASGI each request gets a thread, so nothing limits the connections.
- Django migrations: `default=` is dropped from the table right after ADD COLUMN, `db_default=` stays. So old code cannot insert after a plain `default=`. Removing a field from the state only needs a `db_default` first, or the new code cannot insert.
- Django 6.1: `RemovedInDjango2028Warning` is a `PendingDeprecationWarning`, so `-W error::DeprecationWarning` does not catch it. The order of the warnings differs from run to run, sort them.
- docs.djangoproject.com may be blocked. The same texts are at raw.githubusercontent.com/django/django/stable/6.1.x/docs/.
- `try.py` several times in a row can meet a Redis that is still shutting down (connection refused). Wait a second between the runs.
- After a new chapter build the whole part once, or the older pages keep an old "Topic 2 of 2" and an old Next link.
