# Go services: guide for the next writer

Module "Go services", topic files in `svc-topics/`: `01-go-gin`, `02-go-gin-middleware`, `03-go-svc-data`, `04-go-svc-test`, `05-go-svc-jobs`, `06-go-svc-ops`, `07-go-chi-echo`. All seven chapters are written in depth, so the module is complete. Every program on these pages really ran on the build machine: a real server, real requests, real PostgreSQL 16.

## Set up once

```
export GO_SVC_TASK=go-2 GO_SVC_PG_PORT=5672 GO_SVC_PORT_FROM=8671 GO_SVC_PORTS=9     # your own values, or two builds collide
```

Go 1.27.5 must be on PATH. PostgreSQL starts by itself on that port with data in `/tmp/<task>-pg` and stays on. Stop it at the end: `su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/<task>-pg stop"`. There is no Redis helper. Start one yourself on your own port if you need it, and pass the address with `env={...}`.

```
python3 tools/go-build/try.py FILE.py [key ...]          # run the programs of a file, print the output, write no page. Start here.
python3 tools/go-build/build.py --part svc --fast go-gin  # one page and the catalog. Without a slug: all pages of the part
GO_SVC_PRINT=1 python3 tools/go-build/build.py ...        # also prints every recorded output, to compare the prose with it
python3 /mnt/project-files/system-design-course/prose.py content/golang/go-gin.html
node tools/why-build/check.js golang ; node tools/why-build/check.js golang --width 390
```

Every topic file is loaded even when you build one slug, so a broken one stops all builds. Move it away while you work on another. The link to the next chapter is only right after a build of the whole part, so end with `--part svc --fast` without a slug, and keep the page before yours. A build also renumbers other pages. Restore those with `git checkout` before you commit. Results are cached in `.cache/s*.json` by files, commands and Go version. Texts (notes, title, only, sub) are not part of the key, so you can edit them without a new run.

## The helpers (svckit.py, all arguments in its docstring)

| Helper | Use |
|---|---|
| `svcmod(key, files, cmds=...)` | A module that runs and ends. Default command `go run .`. `pg=True` gives an empty database in `DATABASE_URL`. `want_error=True` when it must fail. The commands stop at the first failure |
| `goserve(key, files, calls)` | A server with real requests. `calls` are dicts with `m, path, body, h, note, save`, or `{'sleep': 1}`. The files need `serve.go` (`SERVE_GO`), which gives `serve(r)` with a clean stop |
| `only=['main.go']` | Show these files only. The others stay as downloads. `only=[]` shows just the output |
| `sub=[(regex, text)]` | Change the shown output, for times, addresses and noise. Say in the prose what you cut |
| `gomod(name, 'path version', ...)` | go.mod. `go mod tidy` runs quietly before the commands |
| `fmt_go(src)` | Formats, and stops on a syntax error |
| `fill('''... [[name]] ...''', name=box)` | Puts boxes into plain text, so braces in the text are harmless. Fails for a missing or unused name |
| `story(title, when, html, link)` | A real incident with its primary source |
| `sol(title, html)` | Folded model solution. Put a `svcmod` in it so that it really ran |
| `spread(K)` | Write all quiz answers with the right one first, then call this once after the last quiz |

`notes={'main.go': {'text on the line': 'note'}}` explains lines. The text must stand in the formatted file, spacing included. Files are Python strings without `r`, so write `\\n` for a `\n` in Go.

## Page frame

Copy `03-go-svc-data.py`. Order: header comment with the versions that were checked, programs as constants, seven concept lessons, `levels` (ladder, grow, two browser tasks, lab, assignments, solution), `recap`, 12 quizzes, `spread(K)`, 6 calc, 5 must, topic. Browser tasks run in yaegi: standard library only, no generics tricks, and the starter must not print the right answer already, or the build stops.

## Animations

They live in `assets/gosvcviz.js` (chapters 1 to 4) and `assets/gosvcviz2.js` (chapters 5 to 7), on `CW.trace`, names start with `gsv`. Older ones (`gintree`, `ginonion`, `pgxtx`, `gofake` ...) are in `assets/gowidgets.js` with their words in `assets/why/golang.js`. A new one carries its words itself (`ask`, `rule`, `take`), so no other file changes.

- Keep each code line to at most 33 characters, or it is cut at 1280 beside the picture. `check.js` does not see this, only a screenshot does.
- `W: 400` and `H` near 290 keep the picture readable on a phone. Do not go wider.
- `GSV` has `t` (text), `cell` (box with a label and `sub`), `pl` (plural), `last`, `D` (line, arrow). Colours: cv, orange, green, red, ink2.
- `frames(p)` returns steps with `say`, `calc` and `line` (the `@name` marks in `code`). Throw an `Error` with a friendly text for settings that make no sense.
- Try all settings with node and read the sentences for 1 and for many. A screenshot shows only one setting.

## State of the module

The bank (chapter 3) has `accounts` and `transfers`, `Server.Transfer`, `statusOf`. The books API (chapter 4) has `NewRouter(store)`, `memStore`, `PGStore`, `newTestPool`. Chapter 5 adds the outbox, River and the idempotency key, chapter 6 the settings, logs, metrics, traces and the clean stop. `bank_files()` in `svcbank.py` gives the bank with its jobs. Chapter 7 puts it behind a small interface `Bank` (`Account`, `Transfer`), with `newStd`, `newChi`, `newEcho`, `newGin` and one contract test. All promises of chapters 1 to 4 are kept.

## Facts that surprised me

- `c.AbortWithStatusJSON` does not leave the function. Write `return`.
- `gin.Context` as a context does not end when the client leaves, unless `ContextWithFallback` is on. Pass `c.Request.Context()`.
- `rec.Header()` of httptest shows headers that were set too late. `rec.Result().Header` is what a client gets.
- `t.Context()` is cancelled before the `t.Cleanup` functions run.
- jwt leeway is strict: 30 s late with 30 s leeway is refused.
- pgx v5.14.0 (24 December 2026) fixes three security problems and drops PostgreSQL 14.
- `NOT NULL` after a fill still fails while the old program inserts rows.
- Results with races (lost updates, deadlocks, coverage of goroutines) differ in each run. Write "in our run" or avoid the number.
- go.dev is not reachable from here. Versions come from `proxy.golang.org/<module>/@latest`, claims from the module source in `/tmp/<task>-gomodcache`.
- `testing/synctest` makes time limits testable, but not with a real network or database inside.
- The router errors of Echo v5 (`echo.ErrNotFound`) are not `*echo.HTTPError` any more. Use `echo.StatusCode(err)`, or a 404 becomes a 500.
- `:id` as the last part of an Echo v5 pattern also takes `/accounts/1/notes`, with the id `1/notes`.
- `c.Bind` of Echo believes the Content-Type. The label that `curl -d` sends gives an empty struct and no error.
- `Use` after a route panics in chi. In Gin it is silently ignored for that route.
- Benchmarks are cached too. Delete the cache file only if you also read the prose about the numbers again.
