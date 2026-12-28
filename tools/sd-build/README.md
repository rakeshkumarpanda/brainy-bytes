# System Design builder: notes for chapter writers

This folder builds `content/system-design/`. `build.py` explains the eight parts and `sdkit.py` lists every helper in
its docstring. This file holds what those two do not: how a chapter should read, how to build it, and what goes wrong.

## The depth standard

Read `found-topics/01-sd-what-is-a-server.py` whole before you write. It is the model for depth and tone. Chapters 02 to
05 in the same folder follow it.

A concept lesson has 900 to 1,500 words of paragraph text (tables, code and quizzes do not count), and a chapter has 5 to
8 of them plus a recap. Each lesson covers these points in flowing paragraphs. They are a checklist, not headings.

1. An everyday scene, then which part of it stands for which part of the system, and where the comparison stops.
2. The problem people had before the idea, with small numbers.
3. The idea built step by step. Every technical word is explained when it first appears.
4. The animation: what to watch for before it, what happened and why after it.
5. A worked example by hand.
6. The code: what it will prove before it, then its real output line by line, then what changes with another input.
7. How it works inside, to senior level.
8. The price: cost, when not to use it, how it fails, how you notice.
9. A common wrong belief and why it is wrong.
10. The lesson in two or three sentences.

- Tables, versus boxes and field boxes only summarise. After a comparison, say in words how to choose.
- Give subheadings their own meaning and vary the closing sentence.
- Do not use `talk()`. It is hidden on the page (class `vt-talk`), only the voice reads it. Stories are paragraphs.
- Quiz answers say why the right one is right and why each wrong one is tempting.
- Link existing chapters with `see()` and do not repeat them.
- Check every fact at its primary source and list the sources in the comment at the top of the topic file. Leave out
  what you cannot confirm. Check every number in the prose against the output printed beside it.
- Prose has no em dashes, en dashes, semicolons, emojis or rhetorical questions. The build enforces a part of this.

## A topic file

`<part>-topics/NN-<slug>.py`, in this order: sources comment, imports, `chapter(slug)`, `K = Kit()`, programs with
`K.code(key, src)`, `K.lesson(id, title, html, kw=[...])` for each lesson with `recap` last, `K.quiz` (12, levels e, m, h,
x), `K.calc` (at least 6, each with at least 3 solution steps), `K.assign` (2), `K.must` (about 5), `T = K.topic(...)`.
Copy the skeleton from chapter 04, which uses nearly every helper.

- `run('key')` shows a `K.code` program. It uses only the standard library, runs in the browser too, and its line by line
  recording is limited to 600 steps. Prefer a formula or a short loop.
- `real('key', SRC, {line: note}, needs=('pg', 'redis', 'http', 'kafka'), why='...')` runs on real servers at build time and shows
  the recorded output. Notes count lines of the listing on the page. The downloaded file has 5 more header lines.
- `viz('name')` places an animation from `assets/sdw-<part>*.js`. Check its texts and its default numbers before you
  describe them, and match the prose to what it shows.

## Build

    uv venv /tmp/sd-env --python 3.14
    VIRTUAL_ENV=/tmp/sd-env uv pip install numpy bs4 pyyaml "psycopg[binary]" redis confluent-kafka \
      graphql-core grpcio grpcio-tools cryptography argon2-cffi opentelemetry-sdk

    SD_PG_PORT=5501 SD_REDIS_PORT=6501 SD_HTTP_PORT=8501 \
      /tmp/sd-env/bin/python tools/sd-build/build.py --part found --fast [full-slug ...]

Postgres 16 binaries are expected in `/usr/lib/postgresql/16/bin`, and `redis-server` and Node 22 on the path. The build
starts its own servers and stops them. Writers who build at the same time need their own three ports. `SD_RERUN=1` runs
every real program again.

The section Data in motion also runs a real Apache Kafka (needs 'kafka' and 'kafkas' in `sdkit.py`). Java 17 or newer must
be installed. Get Kafka once, compare the checksum with the .sha512 file, and unpack it to `/tmp/sd-kafka` (or set
`SD_KAFKA_HOME`). `SD_KAFKA_PORT` is the first of eight free ports, 9592 when not set:

    curl -O https://archive.apache.org/dist/kafka/4.4.0/kafka_2.13-4.4.0.tgz && tar xzf kafka_2.13-4.4.0.tgz
    mv kafka_2.13-4.4.0 /tmp/sd-kafka

A slug must be complete (`sd-numbers`, not `numbers`). A build with slugs leaves only those chapters in the catalog block
of the part, so always finish with a build of the whole part.

## Checks before a commit

1. The build of the whole part passes. It runs all programs, assignments and solutions.
2. `node tools/why-build/check.js system-design` and the same with `--width 390` report 0 without words and no problems.
3. Count the words of paragraph text in each lesson.
4. Open the page at 1280 and 390 pixels. Nothing overlaps or scrolls sideways. Read it once as a beginner.
5. Look at `git diff --stat`. Rebuilding changes the pager and "Topic 2 of 5" of neighbours, which is right, and
   sometimes only the recorded trace (`cvtrace`) of an unchanged page, which you should revert with `git checkout`.

## Things that cost time

- `initdb` refuses to run as root. `sdkit.py` then runs it as the user `postgres`, which must exist.
- `.runs.json` caches real outputs and is not in git. On another machine the programs run again and timings differ, so
  write "about 90,000" in the prose and not the exact figure. Better, print something that does not vary, such as pages
  read or rows found.
- `SD_HTTP_PORT + 1` may belong to another writer. For a second server take a port further away, for example `+ 100`.
- A small HTTP server that writes headers and body separately can show delays of about 40 ms (Nagle with delayed
  acknowledgements). Set `wbufsize = -1` in the handler.
- `steps(title, items)` hides its items until the reader clicks. Use it for worked examples and never for the main idea.

## Programs in every language

The topic files hold the Python programs. The same programs in Java, JavaScript, TypeScript, Go and Rust lie in `langs/<slug>/`, with what each one printed in `langs/<slug>/out.json`. `langkit.py` explains the files and marks, `langrun.py` runs and records them:

    bash tools/sd-build/langs/_env/setup.sh                            # packages of the five languages in /tmp/sdl
    /tmp/sd-env/bin/python tools/sd-build/langrun.py --todo            # what is missing
    /tmp/sd-env/bin/python tools/sd-build/langrun.py --show <slug> <key>
    /tmp/sd-env/bin/python tools/sd-build/langrun.py <slug>            # run and record what changed
    node tools/sd-build/langs/_env/ts2js.js <slug>/<key>.ts            # the JavaScript version of a TypeScript program

After a change in a Python program, change the other versions too and run langrun.py for the chapter with `--all`. `build.py` reads the recorded results, writes the downloads and `files/<slug>/langs.js`, and names every program that is not recorded yet. On the page `assets/sdlang.js` shows the language that the reader picked (localStorage `pk-lang`, shared with the animations and the DSA subject), and `assets/sdrun.js` runs programs and assignments in the browser. Links to other subjects follow the choice through `TOPICS` and `CHAPTER` in `langkit.py`. The code beside the animations in the other languages lies in `langs/_widgets/`. Its tool is `animcode.js` (`--list`, `--show <name>`, `--check`), and the build writes `assets/sdlang-code.js` from it.

After a change in one of the browser runners (`assets/playground/cf-*.js`, `js-trace.js`, `node-lite.js`, `gorun.wasm`), run every recorded program in the browser runners once more. It names the programs that lost or won their Run button:

    /tmp/sd-env/bin/python tools/sd-build/langrun.py --browser [slug ...]

`node-lite.js` is a small part of Node.js for the browser: Buffer, the hashes, HMAC and random functions of `node:crypto`, and crc32. A program that imports anything else runs only on the learner's own computer.
