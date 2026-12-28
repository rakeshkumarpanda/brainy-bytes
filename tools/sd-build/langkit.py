"""The programs of the System Design subject in the other languages.

Every program and assignment of a chapter is written in Python in the topic file. The same program in Java, JavaScript,
TypeScript, Go and Rust lies in langs/<slug>/:

    langs/<slug>/<key>.java .js .ts .go .rs        a program made with K.code, sdkit.real(), pg() or redis()
    langs/<slug>/<key>.go .rs                      the two languages that lldkit.four() does not have in the topic file
    langs/<slug>/<id>.as.java .js .ts .go .rs      an assignment (starter, model answer and tests, see below)
    langs/_widgets/<widget name>.java ...          the code beside an animation, with the same '@key ' line names
    langs/<slug>/out.json                          what each program printed in its real run, written by langrun.py

Lines that start with one of these marks are read here and are not shown in the listing:
    //@ text        a note for the next line of code (shown under the listing with its line number)
    //@note text    one or two sentences shown under the title: what is different in this language
    //@varies text  the output may differ from the Python output, and why (random numbers, timings)

An assignment file has three sections:   //== starter     //== solution     //== tests
with one expression per line in tests, in the order of the Python tests. langrun.py runs the model answer on them and
stops when a result is not the one of the Python test.

langrun.py runs everything and records it. This file only reads: build.py calls write() after the pages are built, which
writes the downloads (content/system-design/files/<slug>/<key>.<ext>), the data for the page (files/<slug>/langs.js,
loaded by assets/sdlang.js only when the reader picks another language than Python) and two lines in the page.
"""
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, 'langs')
LANGS = {'java': 'Java', 'javascript': 'JavaScript', 'typescript': 'TypeScript', 'go': 'Go', 'rust': 'Rust'}
EXT = {'java': 'java', 'javascript': 'js', 'typescript': 'ts', 'go': 'go', 'rust': 'rs'}
BY_EXT = {v: k for k, v in EXT.items()}
RUN = {'java': 'java {f}', 'javascript': 'node {f}', 'typescript': 'node {f}', 'go': 'go run {f}', 'rust': 'rustc --edition 2024 {f}'}

# what a program imports -> what the reader has to install
JAVA_LIBS = [(r'\borg\.postgresql\b|jdbc:postgresql', 'org.postgresql:postgresql'), (r'jdbc:sqlite', 'org.xerial:sqlite-jdbc'), (r'\bredis\.clients\b', 'redis.clients:jedis'),
             (r'\borg\.apache\.kafka\b', 'org.apache.kafka:kafka-clients'), (r'\bcom\.google\.gson\b', 'com.google.code.gson:gson'),
             (r'\borg\.bouncycastle\.(?:cert|operator)\b', 'org.bouncycastle:bcpkix-jdk18on'), (r'\borg\.bouncycastle\.crypto\b', 'org.bouncycastle:bcprov-jdk18on'),
             (r'\bimport io\.grpc\b', 'io.grpc:grpc-netty-shaded'), (r'\bimport io\.grpc\.stub\b', 'io.grpc:grpc-stub'),
             (r'\bimport io\.grpc\.protobuf\b', 'io.grpc:grpc-protobuf'), (r'\bimport graphql\b', 'com.graphql-java:graphql-java'),
             (r'\bio\.opentelemetry\b', 'io.opentelemetry:opentelemetry-sdk'),
             (r'\bio\.opentelemetry\.sdk\.testing\b', 'io.opentelemetry:opentelemetry-sdk-testing')]
NODE_OWN = set('assert async_hooks buffer child_process cluster crypto dns events fs http http2 https net os path perf_hooks process '
               'querystring readline stream string_decoder timers tls url util v8 vm worker_threads zlib test sqlite'.split())
RUST_OWN = {'std', 'core', 'alloc', 'crate', 'self', 'super'}
GO_MODS = ['github.com/jackc/pgx/v5', 'github.com/redis/go-redis/v9', 'github.com/twmb/franz-go/pkg/kadm', 'github.com/twmb/franz-go',
           'golang.org/x/crypto', 'google.golang.org/grpc', 'google.golang.org/protobuf', 'go.opentelemetry.io/otel/sdk/metric',
           'go.opentelemetry.io/otel/sdk', 'go.opentelemetry.io/otel', 'github.com/graphql-go/graphql', 'github.com/gorilla/websocket', 'modernc.org/sqlite', 'github.com/google/pprof']
CRATES = set('aes_gcm argon2 async_graphql async_trait aws_lc_rs base64 chrono ed25519_dalek flate2 hex hmac md5 opentelemetry opentelemetry_sdk postgres prost rand rcgen rdkafka redis regex rusqlite rustls serde serde_json sha1 sha2 time tokio tokio_postgres tonic tonic_prost uuid webpki'.split())


def parse(text):
    """-> dict(src, note, varies, notes) of a program file"""
    out, notes, meta, wait = [], [], {'note': '', 'varies': ''}, []
    for ln in text.strip('\n').split('\n'):
        m = re.match(r'\s*//@(note|varies)?(?:\s+(.*))?$', ln)
        if m and m[1]:
            meta[m[1]] = (meta[m[1]] + ' ' + (m[2] or '')).strip()
        elif m:
            wait.append((m[2] or '').strip())
        else:
            out.append(ln.rstrip())
            if wait and ln.strip():
                notes.append([len(out), ' '.join(wait)])
                wait = []
    while out and not out[0].strip():
        out.pop(0)
        notes = [[n - 1, t] for n, t in notes]
    if wait:
        raise SystemExit('a //@ note at the end of the file has no line of code after it')
    return {'src': '\n'.join(out).rstrip(), 'notes': notes, **meta}


def parse_assign(text):
    parts = re.split(r'^//== *(\w+) *$', text, flags=re.M)
    d = {parts[i]: parts[i + 1].strip('\n') for i in range(1, len(parts) - 1, 2)}
    if set(d) != {'starter', 'solution', 'tests'}:
        raise SystemExit(f'an assignment needs the sections starter, solution and tests, found {sorted(d)}')
    d['tests'] = [t.strip() for t in d['tests'].split('\n') if t.strip()]
    return d


def files(slug):
    """-> {(key, lang): path} and {(assignment id, lang): path}"""
    d = os.path.join(SRC, slug)
    progs, assigns = {}, {}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        base, _, ext = f.rpartition('.')
        if ext in BY_EXT:
            if base.endswith('.as'):
                assigns[(base[:-3], BY_EXT[ext])] = os.path.join(d, f)
            else:
                progs[(base, BY_EXT[ext])] = os.path.join(d, f)
    return progs, assigns


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def results(slug):
    f = os.path.join(SRC, slug, 'out.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def norm(s):
    """Two languages write the same value a little differently: None, null and nil, True and true, 'a' and "a", 3.0 and 3.
    This makes them equal, so only real differences are left."""
    s = re.sub(r'''['"`]''', '', str(s)).lower()
    s = re.sub(r'\b(none|null|nil|undefined|<nil>)\b', 'null', s.replace('<nil>', 'nil'))
    s = re.sub(r'(?<=\d)\.0+(?!\d)', '', s)
    s = re.sub(r'[(\[{]', '[', s)
    s = re.sub(r'[)\]}]', ']', s)
    s = re.sub(r'\s*([:,=\[\]])\s*', r'\1', s)
    return re.sub(r'\s+', ' ', re.sub(r',\]', ']', s)).strip()


def deps(lang, src):
    """the packages that a program needs, by the name that the reader installs"""
    if lang == 'java':
        return [n for rx, n in JAVA_LIBS if re.search(rx, src)]
    if lang in ('javascript', 'typescript'):
        names = re.findall(r'''(?:\bfrom\s+|\bimport\s+|\brequire\(\s*|\bimport\(\s*)['"]([^'"]+)['"]''', src)
        out = []
        for n in names:
            p = '/'.join(n.split('/')[:2 if n.startswith('@') else 1])
            if not n.startswith(('node:', '.')) and p not in NODE_OWN and p not in out:
                out.append(p)
        return out
    if lang == 'go':
        out = []
        for n in re.findall(r'^\s*(?:import\s+)?(?:[\w.]+\s+)?"([\w./-]+)"\s*$', src, re.M):
            if '.' in n.split('/')[0]:
                mod = next((m for m in GO_MODS if n == m or n.startswith(m + '/')), None)
                if not mod:
                    raise SystemExit(f'Go package {n} is not in GO_MODS of langkit.py')
                if mod not in out:
                    out.append(mod)
        return out
    names = set(re.findall(r'^\s*(?:pub )?use\s+(\w+)', src, re.M)) | (set(re.findall(r'(?<![\w:])(\w+)::', src)) - {'time'})     # std::time is not the crate time
    return sorted(n.replace('md5', 'md-5').replace('aes_gcm', 'aes-gcm').replace('ed25519_dalek', 'ed25519-dalek')
                  .replace('async_', 'async-').replace('aws_lc_rs', 'aws-lc-rs').replace('webpki', 'rustls-webpki').replace('tonic_prost', 'tonic-prost').replace('tokio_', 'tokio-')
                  for n in names if n in CRATES)


def howto(lang, name, src):
    """-> (what to install as html, command to run as html)"""
    d = deps(lang, src)
    c = '<code>{}</code>'.format
    if lang == 'java':
        if not d:
            return '', 'Run it with ' + c(f'java {name}') + ' (Java 21 or newer).'
        return (f'Put the jar files of {" and ".join(c(x) for x in d)} (from Maven Central, with the jars they need) into a folder <code>lib</code>.',
                'Run it with ' + c(f'java -cp "lib/*" {name}') + ' (Java 21 or newer).')
    if lang in ('javascript', 'typescript'):
        v = '22.18' if lang == 'typescript' else '22'
        return (f'Install the packages with {c("npm install " + " ".join(d))}.' if d else '', 'Run it with ' + c(f'node {name}') + f' (Node.js {v} or newer).')
    if lang == 'go':
        return (f'Make a module and fetch the packages: {c("go mod init demo")}, then {c("go get " + " ".join(d))}.' if d else '',
                'Run it with ' + c(f'go run {name}') + '.')
    if not d:
        return '', 'Compile it with ' + c(f'rustc --edition 2024 {name}') + ' and start the program it makes, or put it into <code>src/main.rs</code> of a Cargo project.'
    adds = []
    plain = [x for x in d if x not in ('tokio', 'serde', 'rdkafka')]
    if plain:
        adds.append('cargo add ' + ' '.join(plain))
    if 'tokio' in d:
        adds.append('cargo add tokio --features full')
    if 'serde' in d:
        adds.append('cargo add serde --features derive')
    if 'rdkafka' in d:
        adds.append('cargo add rdkafka --features cmake-build')
    return (f'Make a project with {c("cargo new demo")} and run {" and ".join(c(a) for a in adds)} in it.', f'Save the file as <code>src/main.rs</code> and run it with {c("cargo run")}.')


def text_of(html):
    return re.sub(r'<[^>]+>', '', html).replace('&amp;', '&').replace('&quot;', '"')


def header(T, key, lang, name, src, real):
    inst, run = howto(lang, name, src)
    rows = [f'{T["badge"]} {T["title"]}', f'Program "{key}" in {LANGS[lang]}, from the Brainy Bytes System Design subject.']
    if real:
        rows.append('It needs real servers: see the setup steps in the chapter. The addresses come from environment variables')
        rows.append('(SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.')
    rows += [text_of(x) for x in (inst, run) if x]
    return ''.join(f'// {r}\n' for r in rows)


def data(T, codes, reals):
    """everything the page needs for one chapter. Programs whose recorded output is missing or old are left out and named."""
    slug = T['slug']
    progs, assigns = files(slug)
    res = results(slug)
    P, A, old = {}, {}, []
    for (key, lang), path in progs.items():
        raw = open(path, encoding='utf-8').read()
        r = res.get(key, {}).get(lang)
        if not r or r['sha'] != sha(raw):
            old.append(f'{key}.{EXT[lang]}')
            continue
        p = parse(raw)
        inst, run = howto(lang, f'{key}.{EXT[lang]}', p['src'])
        P.setdefault(key, {})[lang] = {'src': p['src'], 'out': r['out'], 'how': (inst + ' ' + run).strip(),
                                       **{k: p[k] for k in ('note', 'varies', 'notes') if p[k]}, **({'run': 1} if r.get('run') else {}), **({'step': 1} if r.get('step') else {})}
    for (aid, lang), path in assigns.items():
        raw = open(path, encoding='utf-8').read()
        r = res.get('as:' + aid, {}).get(lang)
        if not r or r['sha'] != sha(raw):
            old.append(f'{aid}.as.{EXT[lang]}')
            continue
        a = parse_assign(raw)
        A.setdefault(aid, {})[lang] = {'starter': a['starter'] + '\n', 'solution': a['solution'], 'run': 1 if r.get('run') else 0,
                                       'tests': [{'call': c, 'want': w} for c, w in zip(a['tests'], r['wants'])]}
    return P, A, old


def write(chs, content):
    """downloads, langs.js and the two lines in each page"""
    import sdkit
    import lldkit
    links()
    widgets_file()
    for T in chs:
        slug = T['slug']
        four = lldkit.FOUR.get(slug, {})
        P, A, old = data(T, T['codes'], sdkit.REAL.get(slug, {}))
        if old:
            print(f'  {slug}: run tools/sd-build/langrun.py {slug}, not recorded yet: {" ".join(old)}')
        folder = os.path.join(content, 'files', slug)
        page = os.path.join(content, slug + '.html')
        for key in four:
            P.pop(key, None)        # four() shows its own tabs and writes its own files
        os.makedirs(folder, exist_ok=True)
        for key, langs in P.items():
            for lang, x in langs.items():
                name = f'{key}.{EXT[lang]}'
                real = key not in T['codes']
                open(os.path.join(folder, name), 'w', encoding='utf-8').write(header(T, key, lang, name, x['src'], real) + '\n' + x['src'] + '\n')
        practice(T, A, folder)
        if P or A:
            js = 'SDLANG.data(' + json.dumps({'programs': P, 'assign': A}, ensure_ascii=False, separators=(',', ':')) + ');\n'
            open(os.path.join(folder, 'langs.js'), 'w', encoding='utf-8').write(js)
        have = {'programs': {k: list(v) for k, v in P.items()}, 'assign': {k: list(v) for k, v in A.items()}}
        h = open(page, encoding='utf-8').read()
        h = re.sub(r'<!-- sdlang -->[\s\S]*?<!-- /sdlang -->\n?', '', h)
        block = (f'<!-- sdlang --><script type="application/json" id="sdlangs">{json.dumps(have, separators=(",", ":"))}</script>\n'
                 '<script src="../../assets/sdlang-code.js"></script>\n<script src="../../assets/sdlang-links.js"></script>\n<script src="../../assets/sdrun.js"></script>\n'
                 '<script src="../../assets/sdlang.js"></script><!-- /sdlang -->\n')
        cut = h.rindex('</body>')
        open(page, 'w', encoding='utf-8').write(h[:cut] + block + h[cut:])


def practice(T, A, folder):
    """practice-<id>.<ext> (the starter with its tests) and solution-<id>.<ext>, which print PASS or FAIL for every test"""
    import subprocess
    jobs, names = [], []
    title = {a['id']: text_of(a['title']) for a in T['assign']}
    for aid, langs in A.items():
        for lang, a in langs.items():
            for kind, what in (('practice', 'Fill in the function, then run this file.'), ('solution', 'The model answer. Try the practice file first.')):
                name = f'{kind}-{aid}.{EXT[lang]}'
                inst, run = howto(lang, name, a['solution'])
                head = ''.join(f'// {r}\n' for r in [f'{T["badge"]} {T["title"]}', f'Assignment: {title[aid]}. The task itself stands on the page.', what,
                                                     'From the Brainy Bytes System Design subject.', *[text_of(x) for x in (inst, run) if x]])
                jobs.append({'lang': lang, 'code': a['starter' if kind == 'practice' else 'solution'], 'tests': a['tests'], 'head': head})
                names.append(name)
    if not jobs:
        return
    r = subprocess.run(['node', os.path.join(HERE, 'play.js'), '--practice'], input=json.dumps(jobs), capture_output=True, text=True)
    out = json.loads(r.stdout)
    if not isinstance(out, list):
        raise SystemExit(f'{T["slug"]}: practice files: {out}')
    for name, text in zip(names, out, strict=True):
        open(os.path.join(folder, name), 'w', encoding='utf-8').write(text)


def widgets():
    """assets/sdlang-code.js: the code beside the animations. Every language must name the same lines as the Python code."""
    d = os.path.join(SRC, '_widgets')
    W = {}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        base, _, ext = f.rpartition('.')
        if ext in BY_EXT:
            W.setdefault(base, {})[BY_EXT[ext]] = open(os.path.join(d, f), encoding='utf-8').read().strip('\n')
    return W


def widgets_file():
    W = widgets()
    base = {}
    A = os.path.join(ROOT, 'assets')
    for f in sorted(os.listdir(A)):
        if f.startswith('sdw') and f.endswith('.js'):
            base[f] = open(os.path.join(A, f), encoding='utf-8').read()
    for name, langs in W.items():
        home = next((t for t in base.values() if re.search(rf"""trace\(\s*['"]{re.escape(name)}['"]""", t)), None)
        if not home:
            raise SystemExit(f'langs/_widgets/{name}: there is no animation with this name')
        t = home[re.search(rf"""trace\(\s*['"]{re.escape(name)}['"]""", home).start():]
        t = t[:next((m.start() for m in re.finditer(r"""\btrace\(\s*['"]""", t) if m.start() > 0), len(t))]
        used = set(re.findall(r'^\s*@([\w-]+)', t, re.M)) | set(re.findall(r'[`\'"\n]@([\w-]+) ', t))
        for lang, src in langs.items():
            got = set(re.findall(r'^@([\w-]+)', src, re.M))
            if got != used:
                raise SystemExit(f'langs/_widgets/{name}.{EXT[lang]}: the line names must be {sorted(used)}, found {sorted(got)}')
    rows = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in W.items())
    open(os.path.join(A, 'sdlang-code.js'), 'w', encoding='utf-8').write(
        '/* Written by tools/sd-build/langkit.py from langs/_widgets/: the code beside the System Design animations in the other\n'
        '   languages. assets/clearwhy.js adds it to the languages of each animation. */\n'
        f'window.CWCODE = {{\n{rows}\n}};\n')


# ------------------------------------------------------------------------------------------------ links by language
# the same topic in the subjects of the six languages (TypeScript lives in the JavaScript subject). A language that has no
# chapter on the topic is left out, and the page then says so and offers the others.
ORDER = ['python', 'java', 'javascript', 'typescript', 'go', 'rust']
SUBJECT = {'python': 'python', 'java': 'java', 'javascript': 'javascript', 'typescript': 'javascript', 'go': 'golang', 'rust': 'rust'}
TOPICS = {
    'async': ('Many tasks at once without waiting', 'py-asyncio java-concurrency js-async js-async go-goroutines rs-async'),
    'threads': ('Threads, locks and shared data', 'py-concurrency java-concurrency js-workers-realtime js-workers-realtime go-sync rs-sync'),
    'sockets': ('A program that answers on the network', 'py-sockets java-jdbc-http js-http-node js-http-node go-http rs-web'),
    'web': ('Build an API with a framework', 'py-fastapi java-spring-web js-express nest-start go-gin rs-axum-app'),
    'anatomy': ('The parts of a real service', 'py-fastapi-project java-spring-di js-express nest-start go-design rs-axum-app'),
    'grpc': ('gRPC and protocol buffers', '- - - - go-grpc -'),
    'cache': ('A cache in front of the database', 'py-django-async-perf java-spring-cache - - - -'),
    'jobs': ('Background jobs, queues and the outbox', 'py-web-jobs java-spring-async nest-queues nest-queues go-svc-jobs rs-axum-ship'),
    'db': ('Talk to Postgres: pools, queries and transactions', 'py-sqlalchemy-async java-spring-data js-express-data nest-data go-svc-data rs-axum-data'),
    'migrations': ('Change the tables of a running service', 'py-sqlalchemy-async java-spring-migrations js-express-data nest-data go-svc-data rs-axum-data'),
    'auth': ('Logins, tokens and permissions', 'py-api-security java-spring-security js-express-ship nest-auth go-gin-middleware rs-axum-auth'),
    'limits': ('Rate limits in an API', 'py-api-security - js-express-ship nest-auth go-gin-middleware -'),
    'testing': ('Test a service', 'py-fastapi-testing java-spring-test js-express-ship nest-test go-svc-test rs-axum-test'),
    'observe': ('Logs, metrics and traces of a service', 'py-web-observe java-spring-config-observe nest-ship nest-ship go-svc-ops rs-axum-ship'),
    'ship': ('Bring a service to production', 'py-fastapi-ship java-spring-ship js-express-ship nest-ship go-docker rs-axum-ship'),
    'clients': ('Call other services: time limits and retries', 'py-api-data java-spring-clients js-async js-async go-context rs-async'),
    'realtime': ('Live updates: SSE and WebSockets', 'py-fastapi-stream java-spring-web js-workers-realtime nest-realtime-graphql go-chi-echo rs-axum-app'),
    'oop': ('Classes and design patterns', 'py-class-design java-design-patterns js-oop ts-projects go-design rs-design'),
}
# the topics that belong to each System Design chapter, shown at the end of its last lesson
CHAPTER = {
    'sd-what-is-a-server': 'sockets', 'sd-networking': 'sockets', 'sd-caching': 'cache', 'sd-blob-storage': 'web', 'sd-queues': 'jobs',
    'sd-rate-limiting': 'limits', 'sd-db-basics': 'db', 'sd-partial-failure': 'clients', 'sd-transactions': 'db', 'sd-delivery': 'jobs',
    'sd-workflows': 'jobs', 'sd-api-design': 'web grpc', 'sd-realtime': 'realtime', 'sd-identity': 'auth', 'sd-auth-architecture': 'auth',
    'sd-multi-tenancy': 'db', 'sd-backend-anatomy': 'anatomy web', 'sd-resilience': 'clients', 'sd-microservices': 'clients grpc',
    'sd-testing-systems': 'testing', 'sd-observability': 'observe', 'sd-sre': 'observe', 'sd-deploy-safety': 'ship', 'sd-data-migrations': 'migrations',
    'sd-containers': 'ship', 'sd-compute-cost': 'async', 'sd-security-privacy': 'auth', 'sd-case-shortener': 'web', 'sd-case-chat': 'realtime',
    'sd-case-collab': 'realtime', 'sd-case-booking': 'db', 'sd-case-money': 'db', 'sd-case-crawler-scheduler': 'jobs', 'sd-case-llm': 'realtime',
    'sd-oop-patterns': 'oop', 'sd-lld': 'oop threads',
}


def links():
    """assets/sdlang-links.js, with the titles of the chapters from the catalog. Stops when a chapter does not exist."""
    import subprocess
    import sdkit
    js = sdkit._LOADER.replace('ids.push(t.id)', 'ids.push([t.id, t.title || t.name])')
    r = subprocess.run(['node', '-e', js, os.path.join(ROOT, 'data', 'catalog.js')], capture_output=True, text=True, check=True)
    titles = {s: dict(v) for s, v in json.loads(r.stdout).items()}
    out = {}
    for key, (what, ids) in TOPICS.items():
        at = {}
        for lang, tid in zip(ORDER, ids.split(), strict=True):
            if tid != '-':
                at[lang] = [SUBJECT[lang], tid, titles[SUBJECT[lang]][tid]]
        out[key] = {'what': what, 'at': at}
    for slug, keys in CHAPTER.items():
        if slug not in sdkit.PLANNED or any(k not in TOPICS for k in keys.split()):
            raise SystemExit(f'langkit.CHAPTER: check {slug}')
    # one topic per line, so a change is easy to read in a diff
    rows = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in out.items())
    text = ('/* Written by tools/sd-build/langkit.py links(): the same topic in the subjects of the six programming languages.\n'
            '   assets/sdlang.js uses it, so a link from System Design leads to the language that the reader picked. */\n'
            f'const SDLINKS = {{\n{rows}\n}};\nconst SDCHAPTER = {json.dumps(CHAPTER)};\n')
    open(os.path.join(ROOT, 'assets', 'sdlang-links.js'), 'w', encoding='utf-8').write(text)
