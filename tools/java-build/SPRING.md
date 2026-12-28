# Spring Boot chapters: how to write and build one

The Spring chapters are topics 32 and up in `tools/java-build/topics`. They use the normal Java page builder, plus a harness that builds a real Maven project, starts the jar, talks to it with curl and puts what came back on the page. Nothing on the page is typed by hand. Topics 32 to 46 are the models to copy.

## Build one chapter

Run this from the root of the repository. Replace the slug.

```
export PYTHONDONTWRITEBYTECODE=1
python3 tools/java-build/build.py java-spring-web
python3 tools/md3-build/inject.py content/java/java-spring-web.html
python3 tools/path-build/build.py java --no-sheet
```

All three steps are needed. Without the last two the page lacks its shared scripts, and the animation check says "no frame" or "missing".

Then clean up what the build touched but you did not mean to change:

```
git checkout -- $(git ls-files -m | grep __pycache__)
git status --short
```

A new chapter changes the line "Chapter 2 of 34" on every other Java page. In a branch, restore those pages and commit only your own files, the shared assets and `data/catalog.js`. Whoever merges runs the build once for the whole subject.

Do not pipe the build into `head`. When head stops reading, the build stops too.

### Checks before a commit

```
python3 -m http.server 8502 --bind 127.0.0.1      # in another terminal, from the root
export NODE_PATH=$(npm root -g)
node tools/why-build/check.js java
node tools/why-build/check.js java --width 390
```

Both checks must report 0 without words and no layout problems. Look at a few screenshots as well, since the check does not judge whether a picture makes sense.

## What a machine needs

* JDK 25 in `/usr/lib/jvm/java-25-openjdk-amd64`, or its folder in `JDK25_HOME`.
* Maven in `/opt/maven/bin/mvn`, or its path in `MVN`, or `mvn` on the PATH.
* curl, unzip and jq.
* The jars, once: `python3 tools/java-build/spring.py prime`. It resolves everything in `spring/pom.xml` into `~/.m2/repository`. Add a new starter there when your chapter needs one.

## The run harness

An example is a call of `boot(files, steps, label, keep, notes, pg)` in the CODES dict of the topic.

* `files` is a dict of path and text, with a `pom.xml`. Use `pom('menu', ['spring-boot-starter-webmvc'])` and `app_main(package, class)` from `springkit.py`.
* `keep` lists the files to print. An empty list prints none, which is right when the reader has seen them already.
* `notes` holds line notes: `{file: [(text on the line, note), ...]}`. They must stand in the order of the lines, because each search begins after the last hit.

* `pg='shop'` gives the example a fresh PostgreSQL database with this name. See the part about databases below.

The steps run from top to bottom, and each one shows its command and its real output:

| Step | What it does |
| --- | --- |
| `mvn()` | `mvn -q package`, offline. If a jar is missing it goes online once, behind a lock that all builds on the machine share. |
| `start('--some.setting=x', keep='Started')` | `java -jar` on a free port from 18000 to 18099. Waits for the line "Started ... in ... seconds". |
| `start(wait_exit=True)` | For programs that end on their own. Add `fail=True` when the start is meant to fail. |
| `curl('-i localhost:8080/x', keep=...)` | A real request. Always write port 8080, the harness swaps in the real port and swaps it back in the output. |
| `log(keep=...)` | The lines the application has logged since the last `start` or `log`. |
| `boot(..., redis=True)` | Not a step but an option. It empties the Redis at `SPRING_REDIS_PORT` first and points the application and `redis-cli` to it. The page shows port 6379. |
| `stop(keep=...)` | SIGTERM, as with Ctrl+C. `stop(keep=r'^(?!.*)')` shows no log lines. |
| `mvn('test', fail=True, keep=...)` | A build that is meant to fail, for example to show that a test finds a mistake. |
| `shell('...', shown=...)` | Any command in the project folder. `$JAR` is the path of the jar. It runs in `/bin/sh`, so put anything that needs Bash into a file and call `bash file.sh`. |

`keep` is a regular expression for the lines to show. It never changes a line, it only leaves lines out. When you leave out something that the text talks around, say so in the text. `env={...}` and `jvm=[...]` of `start` set environment variables and JVM options. An application can be stopped and started again in one script, for example to show the same jar with another setting.

To see what a program does before you write about it:

```
python3 tools/java-build/try_spring.py my-experiments.py
python3 tools/java-build/try_spring.py tools/java-build/topics/34-java-spring-web.py twice errors
```

The first form takes any file with a CODES dict, so experiments need not live in a topic file. Run first and write afterwards. Several claims from older tutorials turned out to be wrong here.

### The cache

Results are kept in `tools/java-build/.cache`, under a hash of the files, the steps, the Boot version, the JDK version and `STAMP`. Editing prose costs nothing. Changing a step, even only its `keep`, runs the example again, and then times and dates on the page change. To run every example again, raise `STAMP` in `spring.py`. Two applications run at once, `SPRING_JOBS` changes that.

## Writing a topic file

* Every key in CODES must be used as `[[key]]` in a part, and every key in `dg` as `<div class="viz" data-viz="flow" data-k="key"></div>`.
* A topic file without a finished `T` stops the build of every chapter, because the builder loads all files. Keep a draft outside the folder.
* The builder refuses long dashes and semicolons in prose.
* Write each quiz question with the right answer first and wrap the list in `spread([...])`. It moves the right answer to varied places.
* `SAY` needs all six languages for `top` and for every part.
* Solutions go into the assignment box: `<details class="sol"><summary>Solution</summary>[[sol-x]]<p>why it works, and why the tempting way does not</p></details>`. The solution programs are run like all others.
* A flow diagram should have `'mw': 540`. That is the space on a desktop page, and a larger value cuts the picture off at the right.
* Widgets for these chapters are in `assets/springviz.js` (chapters 32 to 35) and `assets/springviz2.js` (chapters 35 to 38). The header of each file lists its widgets, and the small helpers at the top of springviz2.js (row, sel, inp, chips, list) save most of the work. `assets/springviz4.js` is for chapters 43 to 46. `assets/springviz3.js` (chapters 39 to 42) has a helper `stage(el, {title, sub, top, empty, res, build})`. You give it the inputs and a function that returns the steps `{rows, m, res, bad}`, and it does the rest. Most widgets there have 15 lines. Add new ones to the end of that file. The question, rule and takeaway around each animation are in `assets/why/java.js`, under the widget name or under `flow:slug/key`. An animation without words fails the check.
* A widget is a model. Try the same cases against a running application, and change the widget where it differs.

## Facts that surprised us in Boot 4.2.1

* The web starter is `spring-boot-starter-webmvc` and the one for aspects is `spring-boot-starter-aspectj`. The old names still work but are deprecated.
* Jackson 3 lives in `tools.jackson`, its annotations stayed in `com.fasterxml.jackson.annotation`. Unknown keys are ignored, a missing `int` or `boolean` gives 400, and a missing String becomes null without a word.
* The default error body is `{"timestamp", "status", "error", "path"}` as `application/json`. ProblemDetail appears only with `spring.mvc.problemdetails.enabled=true` or your own advice.
* A 406 has an empty body, and it is found after the controller method has run. The change has been made by then.
* With API versions switched on and no default, every address without a version header gives 400, also those whose mapping names no version.
* `/dishes/` and `/dishes` are different paths, and the option to treat them alike is gone.
* Settings for error bodies are under `spring.web.error`.
* `spring.threads.virtual.enabled=true` makes Tomcat ignore `server.tomcat.threads.max`.

* Without `spring-boot-starter-flyway` Flyway does not run, even when its jar is there.
* `create index concurrently` hangs for ever under Flyway unless `spring.flyway.postgresql.transactional-lock=false` is set. End such an experiment with `kill -9`, because SIGTERM hangs too.
* Hibernate 7.4 puts the limit into a subquery when a page also fetches a collection. The old warning about paging in memory no longer applies.
* `spring.jpa.open-in-view` is still on by default and hides lazy loading in controllers.
* The resource server accepts a token for 60 seconds after `exp`. It checks `aud` only with `audiences`, and `iss` only with `issuer-uri`.
* With Spring Security, `@CrossOrigin` alone is not enough. The preflight gets 401 until `cors(...)` is part of the filter chain.
* BCrypt in Spring refuses passwords over 72 bytes when it encodes.

* `@SpringBootTest` needs `@AutoConfigureRestTestClient` for a `RestTestClient`, and a second context starts much faster than the first, because the JVM is warm.
* A separate `application-night.yaml` beats a document with `on-profile` in `application.yaml`, whatever the order of the profile names.
* A `Duration` without a unit is read as milliseconds. The normal text log leaves out values from `addKeyValue`.
* RestClient has no read timeout by default. `RestTemplate` is deprecated for removal since Framework 7.1.
* `@Retryable(maxRetries = 3)` makes up to four calls, and it needs `@EnableResilientMethods`, like `@ConcurrencyLimit`.
* The circuit breaker of Spring Cloud 2026.0.1 adds a time limit of one second and runs the call on another thread, unless `spring.cloud.circuitbreaker.resilience4j.disable-time-limiter=true`. It counts a 404 as a failure.
* The Redis cache has no lifetime by default, writes in the background, and Lettuce waits 60 seconds for an answer. A record that is not `Serializable` gives a 500.
* A field read through a CGLIB proxy is null. Use a method.

## A database for an example

Start a PostgreSQL of your own and put its port into `SPRING_PG_PORT`. The harness logs in as `postgres` on localhost without a password to create the databases, and the examples use a role `app` with the password `secret`, which you create once. With `pg='shop'` the harness makes the database new before the example runs. Write `jdbc:postgresql://localhost:5432/shop` with the user `app` in the settings, and the harness puts in the real port. In `shell` steps `psql` finds the database by itself.

## Other servers

For Redis start one of your own (`redis-server --port 6641 --save '' --daemonize yes`), set `SPRING_REDIS_PORT` and give the example `redis=True`. There is no default port, because each such example deletes everything in that server. These examples run one at a time. `redis-cli client pause 4000 all` makes it stop answering.

For other servers, use the ports given to your worktree and start them yourself, outside the harness. Pass the address with `start(env={...}, shown=...)` or a setting. The cache does not know what is in such a server, so begin each example with a known state. Stop the servers when you finish, and stop only those that you started.

## Notes for the chapter on shipping (45)

* The native example needs `GRAALVM_HOME`, the folder of a GraalVM for Java 25 with `native-image`. One build takes about 4 minutes and up to 8 GB of memory, which is why a `shell` step may take 900 seconds.
* The memory examples run as root and make a cgroup version 1 memory group. On a machine with cgroup version 2 the script has to be written again.
* `roll.sh` starts its copies on the fixed ports 8645 to 8649. Change them when they are taken.
* The Dockerfile and the Kubernetes file are only shown on the page. They were not run.

What surprised us:

* An AOT cache is refused when the jar has another path or another date, even with the same content, and when an option such as `UseCompactObjectHeaders` differs. It is refused without an error, only slower.
* `process-aot` decides conditions and profiles at build time. A property set at the start cannot add a bean any more.
* At SIGTERM Spring stops Kafka listeners before the web server, then the executors, and the database pool last.
* A start script without `exec` keeps the SIGTERM for itself, and the application never says goodbye.

## Notes for the last chapter (46)

* Build it with `SPRING_JOBS=1`. The kitchen of the order service listens on the fixed port 8644, so two examples at once get in each other's way. If an example breaks off, a `java Kitchen.java 8644` may be left over. Stop it before the next try.
* It uses jars that are not in `spring/pom.xml`: Boot 3.5.16, OpenRewrite, Error Prone, NullAway and Spring AI. The harness fetches them on the first run. Maven Central may answer 429 for a while, and the harness waits.
* Files for a change in the middle of an example lie under `new/` and are copied over the project with `cp -r new/. .`.

What surprised us:

* `javax.annotation.PostConstruct` compiles in Boot 4 and is ignored without a word. Jackson 3 writes enums with `toString()`.
* A `{noop}` password in memory is turned into BCrypt at the first login. With HTTP Basic each request then costs a full password check, about 58 requests a second on four cores.
* A `ChatModel` of your own needs `getOptions()` with `ToolCallingChatOptions`, otherwise Spring AI does not run tools and returns an empty answer. It also needs `spring-ai-autoconfigure-model-tool`.
* The recipe `UpgradeSpringBoot_4_0` goes to 4.0.x and leaves `@JsonComponent` alone. When Maven Central refuses the list of versions, it writes `4.0.x` into the pom. Throw the result away and run it again.
* `truncate ... restart identity` while a relay is running makes orders look as if they were delivered twice.
