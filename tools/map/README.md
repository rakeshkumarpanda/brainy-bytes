# Project map

Read this before you open anything else. It says where everything is, how a chapter is put together and what must stay
the same in every subject. `node tools/map/map.js` prints the table at the end fresh from the catalog, and
`node tools/map/map.js <subject>` lists every chapter of one subject with its words.

## The whole site on one page

```
Brainy-Bytes (static site, GitHub Pages, no server and no build step in the browser)
|
|-- index.html            home: domains, categories, search             assets/home.js, portal.js, portal.css
|-- subject.html?s=<id>   one subject: learning path or sidebar          assets/subject.js
|-- content/<subject>/    one html file per chapter, all generated       never edit by hand, change the topic file and build
|     |-- <slug>.html                 chapter: Learn, Formulas, Worked problems, Quiz, Summary
|     |-- cheatsheet.html, cheatsheet-compact.html and their PDFs
|     |-- interview-questions.html
|     `-- files/                      downloads (programs, notebooks, reports)
|-- data/
|     |-- catalog.js       every domain, category, subject, step and chapter. Blocks between markers are written by builders
|     |-- search/          one full text index per subject, written by tools/search-build
|     |-- talk/            older subjects: background talk for the voice
|     `-- interview/       interview data
|-- assets/
|     |-- shared look      theme.css, learn.css, cv.css, md3.css, pathskin.css, animframe.css
|     |-- shared behaviour fun.js, learn.js, cv.js, md3chapter.js, pathskin.js, voiceteach.js, progress.js
|     |-- animation engines  cvviz.js (CVZ), clearwhy.js (CW.trace), viz.js (VIZ), playkit.js (DSA)
|     |-- frame around every animation  whypanels.js, words in why/<subject>.js
|     |-- subject widgets  <short>widgets.js, for example k6widgets.js, sdw-*.js
|     `-- code runners     pyplay.js, jsplay.js, gostep.js, rsplay.js, sqlrun.js, sdrun.js, k6lab.js
`-- tools/
      |-- <short>-build/   one builder per subject (table below)
      |-- depth/           rewrite an old chapter in full depth
      |-- interview-build/ sets/<subject>.py -> interview page
      |-- search-build/    node tools/search-build/build.js <subject>
      |-- why-build/       node tools/why-build/check.js <subject> [--width 390]
      |-- md3-build/       Material layer, called by most builders
      |-- voice/           talks for older subjects
      `-- map/             this file
```

## Two families of pages

1. CV family (all subjects since Computer Vision). A topic file in Python per chapter, `Kit()` from
   `tools/cv-build/cvkit.py`, page template in `tools/cv-build/build.py`. The builder of a subject is a thin file that sets
   `BASE` (css, widgets, badge, name, minimum of problems) and `PARTS` (sections) and calls the CV builder.
   Subjects: k6, jmeter, rag, agents, genai, ai-security, edge-ai, zero-trust, ethical-hacking, cyber-security, linux, sql,
   git, cuda, nlp, ai, machine-learning, deep-learning, mlops, python, golang, rust, selenium, fde, system-design.
2. Older family (java, javascript, dsa, testng, manual-testing, ml-maths, playwright, claude, api). Own page templates,
   lifted to the same look by `pathskin.js`, `md3chapter.js` and `whypanels.js`.

## A topic file (CV family)

```
comment           where the facts come from and when they were checked
imports           the boxes from cvkit, coreaikit, cykit and the kit of the subject
K = Kit()
K.lesson(id, title, html, kw=[...])      5 to 8 of them, the last one is 'recap'
K.quiz(level, question, options, right, hint, why)      about 10, levels e m h x
K.calc(level, question, answer, hint, steps, check=)    about 6
K.assign(...)                            programs to write, where the subject has code
K.must(title, text)                      5 cards for the Summary tab and the cheatsheet
T = K.topic(slug=, step=, title=, badge='14.1', lead=, desc=, summary=, keywords=, recap=, added=)
```

Boxes: `viz` animation, `table`, `versus` comparison, `wwh` what why how, `steps`, `ladder` one idea four depths, `deep`,
`note`, `fx` formula, `conf` file listing, `term` terminal, `ostabs` one tab per system, `see` link to another subject,
`challenge` exercise, `grow`, `recap`. Program boxes differ: `k6(...)`, `run(...)`, `K.code` with `code(key)`.
Lesson ids must not be learn, formulas, problems, quiz or summary, those are the tabs.

## What is the same in every chapter

- A story from daily life first, then its parts mapped to the real thing. See tools/depth/README.md for the ten points.
- Every program has really run. Its true output is on the page and is explained.
- Every key idea has an animation with Play, Step, Back, Reset, own input and tips. Its three sentences (question, rule,
  takeaway) stand in assets/why/<subject>.js.
- Quiz from easy to hard, problems with full steps, a recap, cheatsheets, interview questions, search index, voice.
- No em dashes, en dashes, semicolons, emojis in the text, hashtags or rhetorical questions. The builders check a part of it.
- No overlap and no sideways scrolling at 1280 and at 390 pixels.
- Subjects that are not about one language show every program in Python, Java, JavaScript, TypeScript, Go and Rust.
  Download and links follow the chosen language (assets/sdlang*.js, tools/sd-build/README.md).
- Security subjects explain attacks only as far as needed to recognise and stop them.

## Doing the usual jobs

| Job | Steps |
|---|---|
| Change a chapter | edit the topic file, `python3 tools/<x>-build/build.py --part <part> <slug> --fast`, look at it at 1280 and 390 |
| Rewrite a thin chapter | tools/depth/README.md |
| Add a chapter | new topic file, words in assets/why, full build of the subject (previous and next links), search index |
| Add an animation | `trace(name, {title, sub, params, tips, frames, draw})` in the widget file of the subject, words in assets/why |
| Finish a subject | full build, why-build check at both widths, search index, interview build, look at `git diff --stat` |

## Traps that cost time before

- A full build touches pages that did not change (blank lines, cvtrace, PDF sizes). Put those back with `git checkout`.
- Builders write between markers in data/catalog.js. Look at `git diff data/catalog.js` for lines that vanished.
- `talk('...')` is only for the voice, a reader never sees it. Explanations belong into visible paragraphs.
- Widget names are global. Two files with the same top level name stop each other.
- The search build without a subject name takes more than five minutes.
- Recorded outputs are kept in runs.json or in the page. Do not run them again only because the text changed.

## Every subject

| Subject id | Category | Pages | Median words | Folder | Builder (tools/) | Own scripts and styles |
|---|---|---|---|---|---|---|
| code-playground | Coding Tools | 1 | 463 | content/code-playground | playground-build |  |
| dsa | Data Structures and Algorithms | 36 | 549 | content/dsa | dsa-build |  |
| manual-testing | Test, QA and SDET | 18 | 716 | content/manual-testing | mt-build |  |
| java | Programming Languages | 56 | 655 | content/java | java-build | javaviz.js, spring.css, springviz.js, springviz2.js, springviz3.js, springviz4.js, xv.css, xv.js |
| testng | Test, QA and SDET | 6 | 307 | content/testng | path-build |  |
| javascript | Programming Languages | 50 | 614 | content/javascript | js-build | nodeviz.js, nodeviz2.js, nodeviz3.js, spring.css |
| api-manual-testing | Test, QA and SDET | 3 | 141 | content/api-testing | api-build |  |
| api-automation | Test, QA and SDET | 3 | 144 | content/api-automation | api-build |  |
| master-claude | AI and Machine Learning | 18 | 517 | content/claude | claude-build | claude.css, claude.js |
| security-testing | Test, QA and SDET | 0 | 0 |  |  |  |
| selenium | Test, QA and SDET | 27 | 543 | content/selenium | se-build | se.css, seplay.js, setri.js, sewidgets.js |
| sql | Databases and SQL | 28 | 414 | content/sql | sql-build | playkit.css, playkit.js, sql.css, sqldata.js, sqlplay.js, sqlrun.js, sqlwidgets.js |
| linux | Systems and DevOps | 44 | 449 | content/linux | linux-build | linux.css, lxshell.js, lxwidgets.js, playkit.css, playkit.js |
| git | Systems and DevOps | 25 | 433 | content/git | git-build | git.css, gitwidgets.js |
| playwright | Test, QA and SDET | 29 | 712 | content/playwright | pw-build | claude.css, claude.js, pw.css, pwplay.js, pwviz.js |
| jmeter | Test, QA and SDET | 34 | 153 | content/jmeter | jmeter-build | jmeter.css, jmwidgets.js |
| k6 | Test, QA and SDET | 38 | 3095 | content/k6 | k6-build | k6.css, k6lab.js, k6widgets.js, se.css, setri.js |
| python | Programming Languages | 68 | 386 | content/python | python-build, py-build | pypath.css, pypath.js, pyphase.js, pyplay.css, pyprodviz.js, pyprodviz2.js, pyviz.js, pywidgets.js, pywidgets2.js, pywidgets3.js, pywidgets4.js, shop.css |
| golang | Programming Languages | 51 | 164 | content/golang | go-build | golang.css, gostep.js, gosvcviz.js, gosvcviz2.js, gowidgets.js |
| rust | Programming Languages | 48 | 204 | content/rust | rust-build | axumviz.js, rsplay.js, rswidgets.js, rust.css |
| ml-maths | AI and Machine Learning | 18 | 842 | content/ml-maths | mlmath-build |  |
| machine-learning | AI and Machine Learning | 39 | 474 | content/machine-learning | ml-build |  |
| neural-networks | AI and Machine Learning | 0 | 0 |  |  |  |
| deep-learning | AI and Machine Learning | 12 | 481 | content/deep-learning | ml-build |  |
| mlops | AI and Machine Learning | 12 | 428 | content/mlops | ml-build |  |
| computer-vision | AI and Machine Learning | 37 | 1419 | content/computer-vision | cv-build | cvwidgets-deep.js, cvwidgets-geo.js, cvwidgets.js |
| nlp | AI and Machine Learning | 38 | 633 | content/nlp | nlp-build | nlp.css, nlpstem.js, nlpwidgets.js, nnwidgets.js |
| genai | AI and Machine Learning | 36 | 158 | content/genai | genai-build |  |
| rag | AI and Machine Learning | 36 | 2737 | content/rag | rag-build | pgvlab.js, rag.css, rgwidgets.js |
| agents | AI and Machine Learning | 37 | 139 | content/agents | agent-build | agents.css, agwidgets.js |
| ai-security | AI and Machine Learning | 35 | 2190 | content/ai-security | aisec-build |  |
| edge-ai | AI and Machine Learning | 34 | 2106 | content/edge-ai | edgeai-build | eawidgets.js, edgeai.css |
| ai | AI and Machine Learning | 53 | 559 | content/ai | ai-build | aigames.js, coreai.js, coreai2.js, coreai3.js |
| cuda | Systems and DevOps | 48 | 655 | content/cuda | cuda-build | cuda.css, cudalist.js, cudawidgets-2.js, cudawidgets-3.js, cudawidgets.js |
| cyber-security | Cybersecurity | 49 | 364 | content/cyber-security | cyber-build | cywidgets2.js, cywidgets3.js |
| ethical-hacking | Cybersecurity | 44 | 182 | content/ethical-hacking | eh-build | eh.css, ehwidgets.js |
| zero-trust | Cybersecurity | 38 | 2269 | content/zero-trust | zt-build | zt.css, ztwidgets.js |
| fde | Career Paths | 44 | 352 | content/fde | fde-build | fde.css, fdw-build.js, fdw-build2.js, fdw-disc.js, fdw-env.js, fdw-env2.js, fdw-grow.js, fdw-grow2.js, fdw-role.js, fdw-role2.js, fdw-ship.js, fdw-ship2.js, fdwidgets.js |
| system-design | System Design and Backend | 65 | 8038 | content/system-design | sd-build | fdwidgets.js, sd.css, sdlang-code.js, sdlang-links.js, sdlang.js, sdrun.js, sdw-backend.js, sdw-backend2.js, sdw-blocks.js, sdw-blocks2.js, sdw-data.js, sdw-data2.js, sdw-dist.js, sdw-dist2.js, sdw-found.js, sdw-found2.js, sdw-iv.js, sdw-iv2.js, sdw-iv3.js, sdw-iv4.js, sdw-motion.js, sdw-motion2.js, sdw-prod.js, sdw-prod2.js, sdwidgets.js |

39 subjects, 1258 pages (29 December 2026, with the cheatsheet and interview pages).
