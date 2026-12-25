# Node backends: guide for the next writer

Module `js-node-backends`, topic files `25d` (js-express) to `25g` (nest-start), then `25h` and on up to js-node-alt. Every program on these pages runs while the page is built: a real server, real requests, real Postgres 16, real Redis.

## Set up once

```
cd tools/js-build/backend && npm ci        # Express, pg, Drizzle, NestJS and all its packages, BullMQ, Fastify, Hono, Vitest
cd ../box && npm ci                        # only needed for chapters that are not in this module
export JS_BUILD_PG_PORT=5651 JS_BUILD_REDIS_PORT=6651 JS_BUILD_PORTS=8651-8659    # your own ports, or two builds collide
```

Node.js 26 must be first on PATH (or set `JS_BUILD_NODE`). If nothing answers on the Postgres or Redis port, the build starts one in `/tmp` and stops it at the end. Postgres needs `/usr/lib/postgresql/16/bin`. Give the build 5 or more HTTP ports, four examples run at the same time.

```
python3 tools/js-build/try.py FILE.py key ...     # run examples, print the output, write no page. Start here.
python3 tools/js-build/build.py js-express        # build one page and the catalog block
python3 /mnt/project-files/system-design-course/prose.py content/javascript/js-express.html
node tools/why-build/check.js javascript --width 390                      # the animation check, it brings its own web server
```

After `build.py` run `python3 tools/path-build/build.py javascript --no-sheet` (tabs, Listen bar, page counts in the catalog) and `python3 tools/md3-build/inject.py` on your page. Without them check.js reports "no frame". Then `git checkout` the pages that only got a new chapter number.

A build of one page also patches the pager and chapter numbers on the other pages and rewrites `data/catalog.js`. Results are cached in `.cache` by the content of the example, the Node.js version and `backend/package-lock.json`.

## The two helpers (kit.py)

`srv(files, label, ...)` is one small project. In order: write `files`, run `pre`, start `start` and wait for its port, run `client`, send SIGTERM, keep both outputs.

| Argument | Meaning |
|---|---|
| `start`, `client`, `pre` | shell commands. The server reads `PORT`, the client reads `BASE` and `SERVER_PID`. Leave `start` out for a program without a server |
| `db=True` | a fresh, empty database in `DATABASE_URL`, dropped afterwards |
| `redis=True` | an empty Redis database (0 to 15) in `REDIS_URL` |
| `env={...}` | more variables. `node_env='development'` changes `NODE_ENV` (default production) |
| `show=[...]` | the files printed on the page, all but package.json and tsconfig.json by default |
| `notes={file: [(text on the line, note), ...]}` | a Line by line list under that file, in line order |
| `log=True` | print the server log too |
| `expect='fail'`, `scode=0` | the client must fail, or the exit code the server must have |
| `replace`, `keep`, `drop`, `until`, `tail` | trim the output: regex pairs, lines to keep, lines to drop, cut before the first match, last N lines. The same with `log_` in front for the server log |
| `shown_cmd`, `out_title` | the command text and the title above the output |

`nest(files, label, client=None, ...)` is `srv` for a NestJS project. It adds package.json and tsconfig.json, compiles `src/` with `tsc -p .` and runs `dist/main.js`. With `client` the program is a server, without it the program runs to its end. Put every source under `src/`. Nest log lines lose the process id, date and milliseconds.

`spread([...])` moves the right quiz answer away from the first place. Write all questions with the right answer first.

A test run with Vitest: add `src/x.spec.ts` and this file, and set `CODES['x']['pre'] = 'vitest run'`. unplugin-swc gives the decorator metadata that Vitest itself does not.

```js
// vitest.config.mjs
import swc from "unplugin-swc";
import { defineConfig } from "vitest/config";
export default defineConfig({ plugins: [swc.vite({ module: { type: "es6" } })], test: { include: ["src/**/*.spec.ts"] } });
```

## Pages

- In `T` set `'css': ['spring.css']` (styles for `.lnotes`, `.steps-os`, `.lab`, `.assign`, `.sol`, shared with the Spring chapters) and `'widgets': ['nodeviz.js']`.
- Animations live in `assets/nodeviz.js`, one `W.name = el => {...}` each on the shared `VIZ.kit`. Names start with `nd`. The question, rule and takeaway go in `assets/why/javascript.js` under the same name. `flow` and `lanes` animations need no code, only data in `dg` and `lanes`, and their key there is `flow:js-express/tree`.
- `{{ch:js-express}}` prints the chapter number. A chapter must exist before you can name it like this.
- Widgets there now: ndroute, ndasync, ndzod, nderr (js-express), ndsql, ndmig, ndtx, ndrace (js-express-data), ndjwt, ndlimit, ndproxy, nddrain (js-express-ship), ndbox, ndmod, ndscope (nest-start). Most are written with the helper `nd(name, {t, s, ctl, view, steps})`, see the comment at the top of the file. Test the `steps` function of a new one in Node.js against the real library, for all settings.
- `assets/playside.js` puts a "Try it in the playground" button under code. Its list `CANNOT.js` names the packages that cannot run there. Add a package when your chapter uses a new one.
- The build refuses em dashes, en dashes and semicolons in prose, unused code blocks and animations, and missing narration.

## The next chapters

1. Copy the frame of `topics/25g-nest-start.py` to `25h-nest-pipeline.py`: `MODULE`, `CALL`, `MAIN`, `CODES`, `PARTS`, `SAY`, `QUIZ`, `CALC`, `EX`, `T`. The builder finds the file by itself and sorts by name.
2. Try programs first with `try.py FILE.py key`. A file with only `CODES` is enough.
3. nest-start leaves two things open on purpose for nest-pipeline: a POST without a body ends with 500 because nothing checks it, and no route asks who is calling. Pipes were met once (`ParseIntPipe`), guards and exception filters only by name.
4. Later chapters can use `db=True` for `DATABASE_URL` and `redis=True` for `REDIS_URL` with `nest(...)` too.

## Facts that surprised us

- Node.js runs TypeScript by removing types. That fails for Nest: decorators are a syntax error, and constructor parameters like `private readonly x: X` are refused. Always compile. The compiler option `emitDecoratorMetadata` is what writes the constructor types down.
- With `"type": "module"` imports in Nest code end in `.js`, because they name the compiled file.
- `import type` for an injected class compiles, and Nest then cannot resolve it. The type is gone at run time.
- Two injectable classes in two files that import each other crash in ES modules with "Cannot access before initialization" before Nest can print its own message about the circle.
- After `app.enableShutdownHooks()` Nest runs its hooks and then sends the signal to itself again, so the exit is by signal (`scode` is -15, not 0).
- A process that dies by SIGTERM without a handler also gives -15. Use `scode=0` only for servers that stop by themselves.
- `server.close()` in Node.js 26.15.1 closes the connections that are idle at that moment. One that is busy then stays open after its answer, until the keep-alive time is over. Call `server.closeIdleConnections()` again and again during a shutdown (js-express-ship shows it).
- `Scope.TRANSIENT` means one object for each constructor that asks, not for each request. `Scope.REQUEST` makes every holder new as well.
- Error objects of Nest end with random ids. Cut the output with `until=r'^For more'`.
- `express4` is an alias for express 4.22.3, so one page can show both versions.
- Drizzle wraps driver errors. The SQLSTATE code is in `err.cause.code`.
- One request to a slow handler blocks the pages of all others in the same process. Round times to 100 ms with `Math.round(ms / 100) * 100` so that the page does not change with every build.
- All packages for the chapters up to js-node-alt are pinned and were run together once: TypeORM, BullMQ, GraphQL, WebSockets (ws), Swagger, JWT, schedule, events, throttler, terminus, Fastify adapter, Fastify, Hono, Vitest. BullMQ needs `connection: {host, port, db}` taken from `REDIS_URL`.
