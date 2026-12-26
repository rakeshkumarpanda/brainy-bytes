# Axum in production: guide for the next writer

Module "Axum in production", topic files in `axum-topics/`: `01-rs-axum-app`, `02-rs-axum-data`, `03-rs-axum-auth`, `04-rs-axum-test`, `05-rs-axum-ship`. All five are written in depth and follow one library service. Every program is a real Cargo project that was built, started and called on the build machine, with real PostgreSQL 16.

## Set up once

```
export RS_TASK=rs-1 RS_PG_PORT=5681 RS_PORT_BASE=8681     # your own values, or two builds collide
```

rustc 1.101.0 was used. `rustup update` drops extra targets, and other Rust pages need them: `rustup target add wasm32-unknown-unknown thumbv7em-none-eabihf`. PostgreSQL starts by itself on that port with data in `/tmp/<task>-pg` and stays on. Stop it at the end: `su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/<task>-pg -m fast stop"`. sqlx-cli 0.9.1 is installed into `/tmp/<task>-bin` at the first use.

```
python3 tools/rust-build/try.py FILE.py [key ...]              # run the programs of a file, print the output, write no page. Start here.
python3 tools/rust-build/build.py --part axum --fast rs-axum-app  # one page and the catalog. Without a slug: all pages of the part
AX_PRINT=1 python3 tools/rust-build/build.py ...               # also prints recorded output (or AX_PRINT=key,key), to compare the prose with it
python3 /mnt/project-files/system-design-course/prose.py content/rust/rs-axum-app.html
node tools/why-build/check.js rust ; node tools/why-build/check.js rust --width 390
```

Every topic file is loaded in each build, so a broken one stops all of them. A build renumbers other pages. Restore those with `git checkout` before you commit. All projects share one target folder, one `Cargo.toml` (`DEPS` in axumkit.py) and one lock file, so crates compile once: about two minutes for debug, the same again for release. Any change of `DEPS` or `PROFILE` runs every program again. Results are cached in `/tmp/<task>-cache` by files, commands and compiler. Notes, titles, `only` and `sub` are not part of the key.

## The helpers (axumkit.py, all arguments in its docstring)

| Helper | Use |
|---|---|
| `prog(key, files, cmds)` | Commands that run and end. A command may be `(real, shown)`. `want_error=True` when the last one must fail. `pg=True` gives an empty database, and the macros compile against a second one with the migrations |
| `serve(key, files, calls)` | A server with real requests, its answers and its log. Also `burst`, `bg` and `join`, `sql`, `sig`, `sleep`, `jar` for cookies |
| `at(src, {'text': 'note'})` | Notes for `show()` by a piece of the line, not by number |
| `story`, `fill`, `spread` | As in the Go guide |

`axumlib.py` holds the sources of the service from chapter 3 on (`FULL_MAIN`, `FULL_LIB`, `PASSWORD`, `SESSION`, `MEMBER`, `LOANS`, `LIMIT` and more). A change there changes chapters 3, 4 and 5.

## Animations

They live in `assets/axumviz.js`, on `CW.trace`, names start with `axv`, and carry their words themselves. `W: 400`, `H: 290`. `AXV` has `t`, `cell`, `arrow`, `line`, `pl`, `last`, `yes`, `esc`. Text in `say` and `calc` is HTML, so escape what the learner types.

## Facts that surprised me

- sqlx 0.9 takes only `&'static str` or `AssertSqlSafe` as SQL. A `format!` query fails with a lifetime error, not with a sentence about injection.
- `db.num_idle()` lags behind, because a connection is returned by a small task. Wait a moment before you print it.
- `#[sqlx::test]` in `tests/` needs `DATABASE_URL` of a user that may create databases. The compile time database can be another one.
- argon2 0.6 uses `password_hash::phc::PasswordHash`. A debug build is very slow without `opt-level = 3` for argon2 and blake2.
- axum-extra has no public `Duration` for the `Max-Age` of a cookie. You need the crate `time` for it. The session cookie here has no Max-Age.
- jsonwebtoken 12 refuses `alg: none` while parsing the head, and has 60 seconds of leeway by default.
- tower-http 0.7 has `CsrfLayer`. It lets requests without `Origin` and `Sec-Fetch-Site` pass, so curl works.
- `ConcurrencyLimitLayer` on a route counts per clone. Use `GlobalConcurrencyLimitLayer` for one number.
- The simple span exporter blocks, and the async reqwest client of the OTLP exporter needs a Tokio runtime. The page prints spans with a small exporter of its own.
- The old `rs-axum-app/*.rs` and `rs-axum-data/*.rs` downloads (except practice and solutions) are no longer linked.
