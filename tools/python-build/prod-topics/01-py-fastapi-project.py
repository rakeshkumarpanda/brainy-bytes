# Production web backends 1.1: a real FastAPI project. Checked against the FastAPI 0.168.4 source and docs (bigger
# applications with APIRouter, settings, lifespan events, handling errors, middleware, request body limits),
# pydantic-settings 2.16.4, RFC 9457 (problem details for HTTP APIs) and Uvicorn 0.58.0, with real runs on
# Python 3.14. The programs that need a database or a real server run on the build machine (pykit.server, see
# tools/python-build/PROD.md). Auth is taught in py-api-security and only wired in here.
import os

from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import wwh, versus, recap, src
from pykit import chapter, local, server, lc, leet, files, grow, leet_items, show, term

chapter('py-fastapi-project')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('app_factory', 'settings_env', 'lifespan_pg', 'serve_real', 'error_model', 'auth_wired'):
    K.code(key, SRC(key), long=True)

WHY = 'It uses asyncio.run and httpx.AsyncClient, which do not work in the browser&#39;s Python. Install everything with <code>pip install "fastapi[standard]" httpx</code>.'
TREE = '''bookshop/
  pyproject.toml           dependencies and tool settings (uv, ruff, pytest)
  .env.example             every setting with a safe example value, committed
  .env                     your real local values, in .gitignore
  alembic.ini
  migrations/              Alembic migration files (chapter 1.2)
  app/
    __init__.py
    main.py                create_app(): the factory that puts the parts together
    core/
      config.py            Settings(BaseSettings) and get_settings()
      errors.py            AppError, the problem+json handlers
      security.py          the token check from chapter 6.1
      logging.py           log format and the request id
    api/
      deps.py              short Annotated names: DB, CurrentUser, Settings
      routers/
        books.py           APIRouter(prefix="/books")
        orders.py
        health.py          /healthz/live and /healthz/ready
    db/
      session.py           the engine and get_session (chapter 1.2)
      models.py            SQLAlchemy models
    schemas/               Pydantic models for requests and answers
    services/              business rules that do not know about HTTP
  tests/
    conftest.py            fixtures: database, client, overrides (chapter 1.3)
    test_books.py'''

K.lesson('idea', 'From one file to a project a team can run', f'''
{src('FastAPI 0.168.4 source and documentation (bigger applications, settings, lifespan events, handling errors, middleware, request body limits), pydantic-settings 2.16.4, RFC 9457 and Uvicorn 0.58.0. The FastAPI basics are in <a href="./py-fastapi.html">chapter 5.2 FastAPI</a> and logins in <a href="./py-api-security.html">chapter 6.1 API security</a>. This chapter does not teach them again.')}
<p>Think of a big restaurant. At the front door a host greets every guest and writes down the time. The host sends each guest to the right room: the café, the main hall or the private room. A waiter checks what each guest is allowed to order. The kitchen cooks. When something goes wrong, every guest gets the same polite card that says what happened, never a shout from the kitchen. Before the doors open in the morning someone turns on the ovens, and at night someone turns them off.</p>
<p>A FastAPI service in production is that restaurant. The <b>middleware</b> is the front door, the <b>routers</b> are the rooms, the <b>dependencies</b> are the waiters, your endpoint is the kitchen, the <b>exception handlers</b> write the polite card, and the <b>lifespan</b> opens and closes the building. The <b>settings</b> are the house rules, which differ between the test kitchen and the real one.</p>
{wwh('A <b>project layout</b> is the way a FastAPI service is split into packages: an app factory, one router per area, a settings class, shared dependencies, a database layer, an error model and tests. Each part has one job and one place.',
     'One main.py file is perfect for learning and breaks down at about 20 endpoints and two developers. Settings end up hard coded, the database opens at import time, every endpoint returns errors in its own shape, and tests cannot swap anything without editing the code.',
     'A factory function create_app() builds the app. It reads Settings from the environment, includes the routers with their prefixes and router level dependencies, installs the middleware and the exception handlers, and passes a lifespan that opens the database pool. Tests call the same factory and swap parts with dependency_overrides.')}
{viz('pyreqflow')}
{versus('One file or a project', ['', 'One main.py', 'A project with create_app()'], [
    ['Settings', 'Constants in the code', 'Settings(BaseSettings) read from the environment, checked at start up'],
    ['Routes', 'All @app.get in one file', 'One APIRouter per area, joined with include_router and prefixes'],
    ['Database', 'Opened when the module is imported', 'Opened in the lifespan, shared through app.state and Depends'],
    ['Errors', 'Each endpoint invents its own JSON', 'One problem+json shape from a few exception handlers'],
    ['Auth', 'Copied into every endpoint', 'One dependency, put on whole routers'],
    ['Tests', 'Hard to swap anything', 'create_app() per test and dependency_overrides']],
    'Start with one file while you learn. Move to the layout of this chapter as soon as a second person or a second environment appears.')}
{scene('a team that grew past one file', '<p>A small team starts a book shop API in one main.py. Six months later it has 60 endpoints, a staging server and a production server. The staging database password is in the code, so it was pushed to GitHub. Two endpoints return &#123;"error": ...&#125; and the rest return &#123;"detail": ...&#125;, so the mobile app has two error parsers. Tests talk to the real staging database. The team spends one week moving to the layout in this chapter: a Settings class read from environment variables, routers per area, one error format, and a create_app() that tests can call. After that a new developer adds an endpoint by copying one router file.</p>')}
''', kw=['FastAPI project', 'project layout', 'app factory', 'create_app', 'middleware', 'routers', 'dependencies', 'lifespan', 'settings', 'error model'])

K.lesson('layout', 'The layout: packages, routers and the app factory', f'''
{show('A FastAPI project tree', TREE, {1: 'One folder per service. The name is the Python package you deploy.', 3: 'The example file lists every setting, so a new developer knows what to set.', 4: 'Real secrets live only on your machine and on the server, never in git.', 9: 'main.py only assembles. It has no endpoints of its own.', 11: 'Settings in one class, read once.', 17: 'deps.py gives short names that every router imports.', 19: 'One router file per area of the API.', 25: 'Pydantic models for the API are separate from the SQLAlchemy models of the database.', 26: 'Services hold rules such as "an order needs stock". They can be tested without HTTP.', 28: 'conftest.py builds the app for tests with the same factory.'}, lang='text')}
{local('app_factory', WHY)}
{table(['Piece', 'What it does', 'Written as'], [
    ['APIRouter', 'A group of routes with a shared prefix, tags and dependencies', 'APIRouter(prefix="/books", tags=["books"])'],
    ['include_router', 'Puts a router inside the app or inside another router. Prefixes join up', 'v1.include_router(books), app.include_router(v1)'],
    ['Router level dependencies', 'A check that runs for every route of the router, such as admin only', 'APIRouter(dependencies=[Depends(require_admin)])'],
    ['App factory', 'A function that builds a fresh app, so tests get their own', 'def create_app() -&gt; FastAPI'],
    ['max_body_size', 'New in FastAPI 0.168: the largest request body in bytes, for the app, a router or one route', 'FastAPI(max_body_size=1_000_000)'],
    ['Version prefix', 'Room for a /api/v2 later without breaking /api/v1 clients', 'APIRouter(prefix="/api/v1")']])}
{steps('What the program shows', [
    'The OpenAPI schema lists every route with its full path. /books inside /api/v1 became /api/v1/books.',
    'The tags came from each router, so /docs groups the routes by area.',
    'The admin router has dependencies=[Depends(require_admin)], so the DELETE was refused with 403 until the header was sent.',
    'A 2,000 byte title was refused with 413 Content Too Large by max_body_size=1_000 before Pydantic read it.',
    'GET /books without the /api/v1 prefix is 404: routes live only where they were included.',
    'create_app() called twice gives two separate apps, which is what each test needs.'])}
{note('In FastAPI 0.168 app.routes holds the included routers as single entries, which FastAPI expands when it matches a request. Code that walked app.routes to list endpoints should read app.openapi()["paths"] instead, as the program does. The OpenAPI schema is the public, stable view.', 'warn')}
{note('Keep main.py boring: create the app, include routers, add middleware and handlers. Business rules belong in services, which you can test without HTTP at all.', 'tip')}
''', kw=['project layout', 'APIRouter', 'include_router', 'prefix', 'tags', 'router dependencies', 'create_app', 'max_body_size', '413', 'API versioning'])

K.lesson('settings', 'Settings from the environment with pydantic-settings', f'''
{local('settings_env', 'It writes a .env file in a temporary folder and changes environment variables, which the page&#39;s Python sandbox does not allow. Install it with <code>pip install pydantic-settings</code>.')}
{table(['Where a value comes from', 'Example', 'Wins over'], [
    ['Arguments to Settings(...)', 'Settings(environment="test")', 'everything below'],
    ['Environment variables', 'BOOKSHOP_DEBUG=false set by the server, Docker or Kubernetes', '.env and defaults'],
    ['The .env file', 'BOOKSHOP_SECRET_KEY=dev-only-secret on your laptop', 'defaults'],
    ['Defaults in the class', 'debug: bool = False', 'nothing']])}
{steps('What the program shows', [
    'env_prefix="BOOKSHOP_" means the field debug is read from BOOKSHOP_DEBUG, so two services on one machine never mix their settings.',
    'env_nested_delimiter="__" filled the nested model: BOOKSHOP_POOL__SIZE=20 set pool.size.',
    'Text from the environment was converted and checked: "false" became False, a JSON list became a list, and a URL was checked as a PostgreSQL DSN.',
    'SecretStr printed as ********** and gave the real value only through get_secret_value().',
    'The DSN printed its password in repr. Keep passwords in their own SecretStr field, or never log the settings object.',
    'A wrong value stopped Settings() with a ValidationError. The app fails at start up, which is far better than at the first request at 3 a.m.',
    'lru_cache made get_settings() read the environment once. Endpoints use Depends(get_settings), and tests override it.'])}
{fxs(fx('The twelve factor rule', 'config that changes between deploys lives in the environment, not in the code', 'The same image runs in test, staging and production. Only the environment variables differ.', key=True),
     fx('Fail fast', 'a missing or wrong setting stops start up', 'secret_key: SecretStr with no default makes a forgotten secret impossible to miss.'))}
{note('Never commit .env. Commit .env.example with every name and a harmless value. In production the platform injects the real values (Kubernetes secrets, AWS Secrets Manager, Vault). Chapter 6.1 covers why secrets must never appear in logs or tokens.', 'warn')}
''', kw=['pydantic-settings', 'BaseSettings', 'SettingsConfigDict', 'env_prefix', 'env_nested_delimiter', '.env', 'SecretStr', 'PostgresDsn', 'lru_cache', 'twelve factor'])

K.lesson('lifespan', 'Lifespan, real start up and health checks', f'''
<p>The lifespan is the opening and closing routine of the restaurant. Everything before <code>yield</code> runs once when the server starts, before the first request. Everything after <code>yield</code> runs once when the server stops. It is the right place to open a database pool, load a machine learning model or warm a cache, and to close them again.</p>
{server('lifespan_pg', 'It opens a real SQLAlchemy engine to PostgreSQL in the lifespan and checks it with SELECT 1.', needs=('pg',))}
{steps('What the program shows', [
    'The lifespan opened the engine and asked PostgreSQL for its version before any request. A wrong database stopped start up with a clear error.',
    'The engine is stored on app.state and handed to endpoints through Depends(get_engine), so a test can swap it.',
    '/healthz/live never touches the database. It answers "the process is up".',
    '/healthz/ready runs SELECT 1. It answers "I can do real work".',
    '20 readiness checks at once all passed with a pool of 5 connections, because each check borrows a connection only for a moment.',
    'At shut down engine.dispose() closed every pooled connection.'])}
<p>The test client and ASGITransport skip the real server. The next program starts a real <b>Uvicorn</b> process, sends real HTTP requests to it and then stops it with SIGTERM, which is what Docker, systemd and Kubernetes send when they replace a server during a deploy.</p>
{server('serve_real', 'It starts uvicorn as a separate process on a real port and talks to it over HTTP.', needs=('http',))}
{table(['Check', 'Question it answers', 'Who asks', 'If it fails'], [
    ['Liveness /healthz/live', 'Is the process stuck or dead', 'Kubernetes livenessProbe, systemd watchdog', 'Restart the process'],
    ['Readiness /healthz/ready', 'Can it serve traffic now (database reachable, migrations done)', 'Kubernetes readinessProbe, load balancer', 'Stop sending traffic, do not restart'],
    ['Start up', 'Has the lifespan finished', 'Kubernetes startupProbe', 'Wait longer before the other checks']])}
{note('A liveness check that calls the database is a classic outage maker: when the database is slow, every web process fails liveness and is restarted at the same time, and the restarts make the database slower still. Keep liveness cheap and put dependencies in readiness.', 'warn')}
{note('The old @app.on_event("startup") style is deprecated in favour of lifespan. Use one lifespan function, and pass it with FastAPI(lifespan=...).', 'exam')}
''', kw=['lifespan', 'asynccontextmanager', 'app.state', 'start up', 'shut down', 'SIGTERM', 'uvicorn', 'health check', 'liveness', 'readiness', 'engine.dispose'])

K.lesson('errors', 'One error model for every answer', f'''
<p>When a guest&#39;s order cannot be made, the waiter brings a printed card: what went wrong, a code, and a number to quote. Every card looks the same, so guests learn to read it. An API needs the same thing. <b>RFC 9457</b> "Problem Details for HTTP APIs" (July 2023, it replaced RFC 7807) defines that card: a JSON object with type, title, status, detail and instance, sent with the media type <code>application/problem+json</code>.</p>
{local('error_model', WHY)}
{table(['Error', 'Where it comes from', 'Handler', 'Status'], [
    ['AppError', 'Your business code: out of stock, already paid', '@app.exception_handler(AppError)', 'the status it carries, such as 409'],
    ['RequestValidationError', 'Pydantic checking the path, query or body', '@app.exception_handler(RequestValidationError)', '422'],
    ['HTTPException', 'Unknown paths (404), wrong methods (405), your raise HTTPException', '@app.exception_handler(StarletteHTTPException)', 'its own'],
    ['Any other Exception', 'A bug', '@app.exception_handler(Exception)', '500, details only in the log']])}
{steps('What the program shows', [
    'Every error came back with the same keys and the media type application/problem+json, so a client needs one parser.',
    'The 422 listed each bad field in an errors list, the extension member RFC 9457 allows.',
    'The 500 told the client nothing about the KeyError. The log line has the full error and the same request id, so support can find it.',
    'Middleware ran outside in: request_id, then timing, then the endpoint, then back out. The one added last with @app.middleware runs first.',
    'The 500 answer had the request id in its body but not in its header. The Exception handler runs in ServerErrorMiddleware, which sits outside your middleware.'])}
{note('Register the handler for Starlette&#39;s HTTPException (starlette.exceptions.HTTPException), not only FastAPI&#39;s. FastAPI&#39;s HTTPException is a subclass, so the Starlette one catches both, and it also catches the 404 for a path that has no route.', 'exam')}
{scene('limits are part of the error model', '<p>On 12 February 2024 the advisory CVE-2024-24762 was published for python-multipart, the library FastAPI and Starlette use to read forms. A crafted Content-Type header made its regular expression run for a very long time, so one request could stall the whole event loop (<a href="https://osv.dev/GHSA-2jv5-9r88-3w3p" target="_blank" rel="noopener">advisory GHSA-2jv5-9r88-3w3p</a>). The fix was python-multipart 0.0.7. The lesson for a project is to keep dependencies patched (pip-audit in CI) and to set limits before parsing: FastAPI 0.168 has max_body_size on the app, a router or a route, and form_limits for the number and size of form fields. A request over a limit gets 413 before your code or a parser spends time on it.</p>')}
''', kw=['error model', 'RFC 9457', 'problem details', 'application/problem+json', 'exception_handler', 'RequestValidationError', 'HTTPException', 'middleware order', 'request id', 'max_body_size', 'CVE-2024-24762'])

K.lesson('auth', 'Wiring the login from chapter 6.1 into the project', f'''
<p><a href="./py-api-security.html">Chapter 6.1</a> built the JWT login, the scopes and the owner check. A project does not change any of that. It only decides <b>where</b> the check lives: once in app/core/security.py, with short names in app/api/deps.py, and on whole routers instead of every endpoint.</p>
{local('auth_wired', 'It uses asyncio.run and httpx.AsyncClient. Install everything with <code>pip install "fastapi[standard]" httpx pyjwt</code>.')}
{table(['Need', 'How the project writes it'], [
    ['Any logged in user', 'CurrentUser = Annotated[User, Security(current_user)]'],
    ['A scope for one route', 'Writer = Annotated[User, Security(current_user, scopes=["books:write"])]'],
    ['A scope for a whole router', 'APIRouter(prefix="/admin", dependencies=[Security(current_user, scopes=["admin"])])'],
    ['A public route', 'No user parameter at all'],
    ['A test as some user', 'app.dependency_overrides[current_user] = lambda: User(...)'],
    ['The owner check', 'In the service or the query: WHERE owner_id = :user, as in chapter 6.1']])}
{steps('What the program shows', [
    'The public router answered without a token.',
    'No token on a route that needs Writer gave 401 from OAuth2PasswordBearer.',
    'Ann has books:write, so she could add a book. The owner came from the token, never from the body.',
    'Ann has no admin scope, so the whole admin router answered 403 for her, while boss got 200.',
    'In a test one override replaced the token check for every route.',
    'The docs at /docs show one OAuth2PasswordBearer scheme, used by every protected route.'])}
{note('Router level dependencies run but their return value is thrown away. Use them for checks. When the endpoint needs the user, add a CurrentUser parameter as well. FastAPI caches a dependency within one request, so the token is decoded only once.', 'tip')}
''', kw=['auth', 'Security', 'SecurityScopes', 'OAuth2PasswordBearer', 'router dependencies', 'Annotated', 'CurrentUser', 'dependency_overrides', 'scopes', 'JWT'])

K.lesson('setup', 'Set up the tools on Windows, macOS and Linux', f'''
<p>The whole Production web backends section uses the same tools: Python 3.14, uv, PostgreSQL 16 and Redis. Install them once.</p>
{setup('Python 3.14 and uv', [
    ('Windows', 'winget install Python.Python.3.14, then install uv with the command on docs.astral.sh/uv.'),
    ('macOS', 'brew install python@3.14 uv'),
    ('Linux', 'Install uv with the command on docs.astral.sh/uv, then uv python install 3.14.'),
    ('Every system', 'uv init bookshop, cd bookshop, uv add "fastapi[standard]" pydantic-settings "sqlalchemy[asyncio]" asyncpg alembic, and uv add --dev pytest pytest-asyncio httpx.')])}
{setup('PostgreSQL 16', [
    ('Windows', 'Download the installer from postgresql.org/download/windows and keep port 5432. Set the password of the postgres user to postgres for these lessons.'),
    ('macOS', 'brew install postgresql@16, then brew services start postgresql@16.'),
    ('Linux (Ubuntu 24.04)', 'sudo apt install postgresql, which is version 16 there. Then sudo -u postgres psql -c "ALTER USER postgres PASSWORD &#39;postgres&#39;".'),
    ('Every system', 'createdb -U postgres bookshop. The programs of this section use postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop unless DATABASE_URL says otherwise.')])}
{setup('Redis (for chapter 1.4)', [
    ('Windows', 'Redis does not ship for Windows. Install WSL (wsl --install), then follow the Linux line inside it.'),
    ('macOS', 'brew install redis, then brew services start redis.'),
    ('Linux', 'sudo apt install redis-server. It listens on localhost:6379.')])}
{term(['$ uv run fastapi dev app/main.py', '   FastAPI   Starting development server', '      server   Server started at http://127.0.0.1:8000', '      server   Documentation at http://127.0.0.1:8000/docs', '$ uv run fastapi run app/main.py --workers 4      # production style, no reload'], 'Run the project')}
{lab('turn one file into a project', '<p>Take the one file API from <a href="./py-fastapi.html">chapter 5.2</a>. 1. Create the tree of the layout lesson. 2. Move the settings into Settings(BaseSettings) with env_prefix and a SecretStr, and add .env.example. 3. Split the routes into a books router and a health router and include them under /api/v1. 4. Add the four problem+json handlers and the request id middleware. 5. Write create_app() and a lifespan that opens the engine. 6. Run uv run fastapi dev app/main.py, open /docs, send a bad body and a request to a missing path, and check that both answers have the same shape. 7. Stop the server with Ctrl+C and watch the lifespan close the pool.</p>')}
''', kw=['setup', 'install', 'uv', 'Python 3.14', 'PostgreSQL 16', 'Redis', 'WSL', 'fastapi dev', 'fastapi run', 'lab'])

K.lesson('maths', 'The maths: time budgets, layers and connections', f'''
{fxs(fx('Time of one request', 'T = middleware + dependencies + endpoint + serialisation', 'Most of T is usually the database and other services, not FastAPI.', key=True),
     fx('Timeout budget', 'sum of the timeouts of calls in a row &le; the client&#39;s timeout', 'A 2 s client timeout and two calls in a row: each call needs a timeout under 1 s.', key=True),
     fx('Connections a service needs (Little&#39;s law)', 'busy connections = requests per second &times; seconds each request holds one', '200 requests a second &times; 0.02 s = 4 busy connections on average.', key=True),
     fx('Connections the database sees', 'processes &times; (pool_size + max_overflow) &le; max_connections', '4 workers &times; 2 pods &times; (5 + 5) = 80, under PostgreSQL&#39;s default 100.'),
     fx('Share of time in layers', 'overhead % = layer time / T &times; 100', '0.3 ms of middleware in a 30 ms request is 1 %.'),
     fx('Body limit', 'max_body_size in bytes, 1 MB = 1,048,576 bytes', 'A 5 MB upload against a 1 MB limit gets 413.'))}
{steps('Worked example: how big can the pool be', [
    'PostgreSQL allows max_connections = 100 by default, and about 3 are kept for superusers.',
    'The service runs 2 pods with 4 Uvicorn workers each, so 8 processes, and each has its own pool.',
    'With pool_size = 5 and max_overflow = 5 one process may open 10 connections.',
    '8 &times; 10 = 80 connections at most, which leaves room for Alembic, a worker and psql.',
    eq('8 processes &times; 10 = 80 &le; 97, so the settings are safe')])}
''', kw=["Little's law", 'timeout budget', 'max_connections', 'pool_size', 'max_overflow', 'workers', 'latency', 'body limit'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Split one main.py into routers, include them with prefixes, and read settings from a .env file with pydantic-settings.</p>',
    '<p>Build the app in create_app(), open resources in the lifespan, return one problem+json error shape, and put auth on routers as dependencies.</p>',
    '<p>Size pools from Little&#39;s law and max_connections, separate liveness from readiness, set body and form limits, and make every log line carry the request id.</p>',
    '<p>Design the layout so services and repositories can be tested without HTTP, version the API under /api/v1 with a plan for v2, and keep the OpenAPI schema as a contract checked in CI.</p>')}
{grow('Routers and settings.', 'A factory, a lifespan and one error model.', 'Limits, budgets and contracts.')}
{deep('Pure ASGI middleware', '<p>@app.middleware("http") wraps the request in Starlette&#39;s BaseHTTPMiddleware, which is easy and fine for most headers. A pure ASGI middleware is a class with async def __call__(self, scope, receive, send). It sees every message, works for streaming answers and WebSockets, and can add a header to the 500 answer as well, by wrapping send. Libraries such as asgi-correlation-id use this style for request ids.</p>')}
''', kw=['beginner', 'expert', 'ASGI middleware', 'BaseHTTPMiddleware', 'contracts', 'OpenAPI'])

lc(1078, 'Occurrences After Bigram', 'occurrences-after-bigram', 'e', 'Walk with a window of three words', 'Like a router reading a path segment by segment: look at each word together with the two before it, and collect the third word when the first two match.', r'''
def findOcurrences(text, first, second):
    words = text.split()
    out = []
    for i in range(2, len(words)):
        if words[i - 2] == first and words[i - 1] == second:
            out.append(words[i])
    return out
''', [('findOcurrences("alice is a good girl she is a good student", "a", "good")', ['girl', 'student']), ('findOcurrences("we will we will rock you", "we", "will")', ['we', 'rock'])])
lc(1160, 'Find Words That Can Be Formed by Characters', 'find-words-that-can-be-formed-by-characters', 'e', 'Count letters, then compare counts', 'Like checking a request against a limit: count what each word needs and accept it only when every count fits inside the budget of letters.', r'''
from collections import Counter


def countCharacters(words, chars):
    have = Counter(chars)
    total = 0
    for w in words:
        need = Counter(w)
        if all(have[c] >= n for c, n in need.items()):
            total += len(w)
    return total
''', [('countCharacters(["cat", "bt", "hat", "tree"], "atach")', 6), ('countCharacters(["hello", "world", "leetcode"], "welldonehoneyr")', 10)])
lc(677, 'Map Sum Pairs', 'map-sum-pairs', 'm', 'A trie whose nodes keep a running sum', 'Like routers inside routers: every prefix node knows the total of everything below it. Inserting a key again replaces its old value, so add only the difference.', r'''
class MapSum:
    def __init__(self):
        self.root = {}
        self.values = {}

    def insert(self, key, val):
        delta = val - self.values.get(key, 0)
        self.values[key] = val
        node = self.root
        for ch in key:
            node = node.setdefault(ch, {"#": 0})
            node["#"] += delta

    def sum(self, prefix):
        node = self.root
        for ch in prefix:
            if ch not in node:
                return 0
            node = node[ch]
        return node["#"]


def play_mapsum(ops, args):
    obj = MapSum()
    out = [None]
    for name, a in zip(ops[1:], args[1:]):
        out.append(getattr(obj, name)(*a))
    return out
''', [('play_mapsum(["MapSum", "insert", "sum", "insert", "sum"], [[], ["apple", 3], ["ap"], ["app", 2], ["ap"]])', [None, None, 3, None, 5]), ('play_mapsum(["MapSum", "insert", "insert", "sum"], [[], ["a", 3], ["a", 1], ["a"]])', [None, None, None, 1])])
lc(3508, 'Implement Router', 'implement-router', 'm', 'A queue plus a set for duplicates plus sorted times per destination', 'A network router with a memory limit: a deque keeps packets in arrival order, a set refuses exact duplicates (an idempotency check), and per destination a sorted list of times answers range counts with bisect.', r'''
from bisect import bisect_left, bisect_right
from collections import deque, defaultdict


class Router:
    def __init__(self, memoryLimit):
        self.limit = memoryLimit
        self.q = deque()
        self.seen = set()
        self.times = defaultdict(list)
        self.start = defaultdict(int)

    def addPacket(self, source, destination, timestamp):
        p = (source, destination, timestamp)
        if p in self.seen:
            return False
        if len(self.q) == self.limit:
            self._pop()
        self.q.append(p)
        self.seen.add(p)
        self.times[destination].append(timestamp)
        return True

    def _pop(self):
        p = self.q.popleft()
        self.seen.discard(p)
        self.start[p[1]] += 1
        return p

    def forwardPacket(self):
        if not self.q:
            return []
        return list(self._pop())

    def getCount(self, destination, startTime, endTime):
        t = self.times[destination]
        lo = self.start[destination]
        return bisect_right(t, endTime, lo) - bisect_left(t, startTime, lo)


def play_router(ops, args):
    obj = Router(*args[0])
    out = [None]
    for name, a in zip(ops[1:], args[1:]):
        out.append(getattr(obj, name)(*a))
    return out
''', [('play_router(["Router", "addPacket", "addPacket", "addPacket", "addPacket", "addPacket", "forwardPacket", "addPacket", "getCount"], [[3], [1, 4, 90], [2, 5, 90], [1, 4, 90], [3, 5, 95], [4, 5, 105], [], [5, 2, 110], [5, 100, 110]])', [None, True, True, False, True, True, [2, 5, 90], True, 1]), ('play_router(["Router", "addPacket", "forwardPacket", "forwardPacket"], [[2], [7, 4, 90], [], []])', [None, True, [7, 4, 90], []])])
lc(2227, 'Encrypt and Decrypt Strings', 'encrypt-and-decrypt-strings', 'h', 'Count the encryptions of the dictionary once', 'Like settings read once with lru_cache: instead of decrypting, which has many answers, encrypt every dictionary word up front and count how often each result appears.', r'''
from collections import Counter


class Encrypter:
    def __init__(self, keys, values, dictionary):
        self.enc = dict(zip(keys, values))
        self.count = Counter()
        for w in dictionary:
            e = self.encrypt(w)
            if e:
                self.count[e] += 1

    def encrypt(self, word1):
        out = []
        for ch in word1:
            if ch not in self.enc:
                return ""
            out.append(self.enc[ch])
        return "".join(out)

    def decrypt(self, word2):
        return self.count[word2]


def play_encrypter(ops, args):
    obj = Encrypter(*args[0])
    out = [None]
    for name, a in zip(ops[1:], args[1:]):
        out.append(getattr(obj, name)(*a))
    return out
''', [('play_encrypter(["Encrypter", "encrypt", "decrypt"], [[["a", "b", "c", "d"], ["ei", "zf", "ei", "am"], ["abcd", "acbd", "adbc", "badc", "dacb", "cadb", "cbda", "abad"]], ["abcd"], ["eizfeiam"]])', [None, 'eizfeiam', 2])])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Problems that use the same ideas as a project layout: reading a path word by word, checking a request against a budget, prefixes that add up like nested routers, a router with a memory limit and a duplicate check, and work done once up front like cached settings.</p>'), kw=['LeetCode', 'trie', 'prefix sums', 'queue', 'bisect', 'hashing', 'design'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'A project splits FastAPI into an app factory, routers per area, settings, shared dependencies, a database layer, an error model, services and tests.',
    'APIRouter groups routes with a prefix, tags and dependencies. include_router joins prefixes, and router dependencies such as an admin check run for every route.',
    'pydantic-settings reads typed settings from arguments, environment variables, .env and defaults, in that order. SecretStr hides secrets, and a wrong value stops start up.',
    'The lifespan opens and closes pools once. Liveness stays cheap, readiness checks the database, and SIGTERM runs the shut down part.',
    'One problem+json shape (RFC 9457) comes from four handlers. Middleware added last runs first, and limits such as max_body_size stop big bodies with 413.',
    'Auth from chapter 6.1 is wired once: Annotated aliases, scopes on routers, and one override in tests.'],
    'Next: chapter 1.2, SQLAlchemy 2.1 and Alembic on PostgreSQL.')}
{files('Three tasks: merge settings in the right order, build an RFC 9457 problem answer, and write a router that joins prefixes and dependencies like include_router.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In a FastAPI project, where should the database pool be opened?', ['At the top of main.py when it is imported', 'In the lifespan, before yield', 'Inside every endpoint', 'In the .env file'], 1, 'Once per process, at start up.', 'The part after yield closes it at shut down.')
K.quiz('e', 'An APIRouter with prefix="/books" is included in a router with prefix="/api/v1". What is the path of its route "/{book_id}"?', ['/books/{book_id}', '/api/v1/books/{book_id}', '/api/v1/{book_id}', '/{book_id}'], 1, 'Prefixes join.', 'Each include_router adds its prefix in front.')
K.quiz('e', 'Which setting source wins in pydantic-settings?', ['The default in the class', 'The .env file', 'An argument passed to Settings(...)', 'The order is random'], 2, 'Explicit beats implicit.', 'Then environment variables, then .env, then defaults.')
K.quiz('e', 'What does SecretStr do?', ['Encrypts the value', 'Shows ********** when printed, and gives the value only through get_secret_value()', 'Stores it in a vault', 'Deletes it after reading'], 1, 'It hides, it does not encrypt.', 'It stops secrets from leaking into logs and tracebacks.')
K.quiz('m', 'What media type does an RFC 9457 problem answer use?', ['application/json', 'application/problem+json', 'text/problem', 'application/error'], 1, 'The RFC registers it.', 'The body has type, title, status, detail and instance.')
K.quiz('m', 'Two middlewares are added with @app.middleware: first timing, then request_id. Which one sees the request first?', ['timing', 'request_id', 'Both at once', 'Neither'], 1, 'The last one added wraps the others.', 'The program printed request_id in, timing in, endpoint, timing out, request_id out.')
K.quiz('m', 'Why does the 500 answer of an Exception handler miss the X-Request-ID header set by an @app.middleware?', ['A FastAPI bug', 'The handler runs in ServerErrorMiddleware, outside your middleware', 'Headers are not allowed on 500', 'The header is too long'], 1, 'Look at the order of layers.', 'Put the id in the body, or use a pure ASGI middleware that wraps send.')
K.quiz('m', 'A router has dependencies=[Depends(require_admin)]. What happens to the value require_admin returns?', ['It becomes a parameter of every endpoint', 'It is thrown away. Router dependencies are for checks', 'It is stored in app.state', 'It is logged'], 1, 'Checks only.', 'Add a parameter when the endpoint needs the value.')
K.quiz('m', 'Which health check should call the database?', ['Liveness', 'Readiness', 'Both', 'Neither'], 1, 'Can it do work, versus is it alive.', 'A failing liveness check restarts the process, which does not fix a slow database.')
K.quiz('h', 'FastAPI(max_body_size=1_000) receives a 2,000 byte JSON body. What happens?', ['Pydantic gives 422', 'The request is refused with 413 before the body is parsed', 'The body is cut to 1,000 bytes', 'Nothing, the limit is only for files'], 1, 'Limits come before parsing.', 'The program got 413 Content Too Large.')
K.quiz('h', 'Code walked app.routes to list every endpoint and stopped finding included routes after an upgrade to FastAPI 0.168. What is the stable way?', ['Read app.router.routes[0]', 'Read app.openapi()["paths"]', 'Use a private attribute', 'Downgrade'], 1, 'Use the public contract.', 'Included routers are expanded lazily in 0.168.')
K.quiz('x', 'In the style of a Stanford CS 142 web exam: 3 pods each run 4 workers with pool_size=10 and max_overflow=10 against PostgreSQL with max_connections=100. What is the risk and one fix?', ['No risk', 'Up to 240 connections can be asked for, which exceeds 100. Lower the pool, or put PgBouncer in front', 'Too few connections', 'Workers share one pool'], 1, 'Multiply it out.', '3 &times; 4 &times; 20 = 240.')

K.calc('e', 'A request spends 2 ms in middleware, 3 ms in dependencies, 20 ms in the endpoint and 1 ms writing JSON. How many ms in total?', '26', 'Add the layers.', ['2 + 3 = 5.', '5 + 20 = 25.', '25 + 1.', eq('26 ms')], check=2 + 3 + 20 + 1)
K.calc('e', 'Of that 26 ms request, what percent is middleware? Round to 1 place.', '7.7', '2 / 26 &times; 100.', ['2 / 26 = 0.0769.', 'Times 100.', eq('&asymp; 7.7 %')], check=round(2 / 26 * 100, 1), tol=0.05)
K.calc('e', 'How many bytes is a 1 MB max_body_size, using 1 MB = 1024 &times; 1024 bytes?', '1048576', '1024<sup>2</sup>.', ['1024 &times; 1024.', '= 1,048,576.', eq('1,048,576 bytes')], check=1024 * 1024)
K.calc('m', '200 requests a second each hold a database connection for 0.02 s. How many connections are busy on average?', '4', "Little's law.", ['busy = rate &times; time.', '200 &times; 0.02.', eq('4 connections')], check=200 * 0.02)
K.calc('m', '2 pods &times; 4 workers, each pool_size 5 and max_overflow 5. Most connections opened?', '80', 'processes &times; (size + overflow).', ['2 &times; 4 = 8 processes.', '5 + 5 = 10 per process.', '8 &times; 10.', eq('80')], check=2 * 4 * (5 + 5))
K.calc('m', 'The client times out after 3 s and the endpoint calls 3 services in a row. With equal timeouts and 0.3 s kept for the rest of the request, how many seconds per call at most?', '0.9', '(3 &minus; 0.3) / 3.', ['3 &minus; 0.3 = 2.7 s for the calls.', '2.7 / 3.', eq('0.9 s each')], check=(3 - 0.3) / 3, tol=0.001)
K.calc('m', 'A routers tree: /api, then /v1, then /books, then /{book_id}. How many characters long is the full path "/api/v1/books/{book_id}"?', '23', 'Count each part.', ['/api = 4, /v1 = 3, /books = 6.', '/{book_id} = 10.', '4 + 3 + 6 + 10.', eq('23')], check=len('/api/v1/books/{book_id}'))
K.calc('h', 'PostgreSQL has max_connections = 100 with 3 reserved. Each process opens at most 12 connections. How many processes fit?', '8', 'Round down 97 / 12.', ['100 &minus; 3 = 97.', '97 / 12 = 8.08.', 'Round down, a part process cannot connect.', eq('8 processes')], check=97 // 12)
K.calc('h', 'A readiness check runs every 10 s on each of 24 processes. How many SELECT 1 queries does the database get per minute?', '144', '24 &times; 6.', ['Every 10 s is 6 times a minute.', '24 &times; 6.', eq('144 a minute')], check=24 * 6)
K.calc('x', 'In the style of a CMU 15-445 database exam: 8 processes each keep a pool of 5 idle connections, and each idle PostgreSQL connection uses about 10 MB of server memory. How many MB do the idle connections use?', '400', '8 &times; 5 &times; 10.', ['8 &times; 5 = 40 connections.', '40 &times; 10 MB.', eq('400 MB')], check=8 * 5 * 10)

K.assign('settings_merge', 'e', 'Merge settings in the right order',
         'Write <code>load_settings(defaults, env_text, environ, prefix, **overrides)</code>. defaults is a dict of name to default value. env_text is the text of a .env file with lines NAME=value. environ is a dict like os.environ. A name is read as prefix + NAME in capitals. Arguments win over environ, environ over the .env text, and that over defaults. Convert each value to the type of its default: bool from "true" or "false" in any case, int from digits, str as it is. Return the dict.',
         '''def load_settings(defaults, env_text, environ, prefix, **overrides):
    # read env_text lines into a dict, then apply the layers from weakest to strongest
    return dict(defaults)
''',
         [('load_settings({"debug": False, "pool": 5, "name": "shop"}, "APP_DEBUG=true\\nAPP_POOL=2", {}, "APP_")', {'debug': True, 'pool': 2, 'name': 'shop'}),
          ('load_settings({"debug": False, "pool": 5}, "APP_DEBUG=true", {"APP_DEBUG": "FALSE", "APP_POOL": "20"}, "APP_")', {'debug': False, 'pool': 20}),
          ('load_settings({"pool": 5}, "APP_POOL=2", {"APP_POOL": "20"}, "APP_", pool=1)', {'pool': 1}),
          ('load_settings({"name": "x"}, "# a comment\\n\\nOTHER_NAME=y", {}, "APP_")', {'name': 'x'})],
         '''def convert(value, default):
    if isinstance(value, str):
        if isinstance(default, bool):
            return value.strip().lower() == "true"
        if isinstance(default, int):
            return int(value)
    return value


def load_settings(defaults, env_text, environ, prefix, **overrides):
    from_file = {}
    for line in env_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        from_file[name.strip()] = value.strip()
    out = {}
    for key, default in defaults.items():
        env_name = prefix + key.upper()
        value = default
        if env_name in from_file:
            value = from_file[env_name]
        if env_name in environ:
            value = environ[env_name]
        if key in overrides:
            value = overrides[key]
        out[key] = convert(value, default)
    return out
''',
         'Go layer by layer: start with the default, replace it if the .env text has it, then environ, then the arguments. Convert at the end. Check bool before int, because True is an int in Python.',
         'This is the precedence pydantic-settings uses: init arguments, environment, dotenv, defaults. Converting with the default&#39;s type is a tiny version of what Pydantic does with the field type.')
K.assign('problem_json', 'm', 'Build an RFC 9457 problem answer',
         'Write <code>to_problem(status, code, path, detail="", errors=None)</code> that returns a dict with type "https://bookshop.example/errors/" + code, title from the TITLES dict (or "Error" when the status is missing), status, detail, instance (the path), and an errors list only when errors is given. Also write <code>validation_errors(raw)</code> that turns Pydantic style errors, a list of dicts with "loc" (a tuple whose first item is "body", "query" or "path") and "msg", into a list of dicts with "field" (the rest of loc joined with dots) and "message".',
         '''TITLES = {400: "Bad request", 401: "Not logged in", 403: "Forbidden", 404: "Not found", 409: "Conflict", 422: "Invalid fields", 500: "Server error"}


def to_problem(status, code, path, detail="", errors=None):
    return {}


def validation_errors(raw):
    return []
''',
         [('to_problem(404, "not-found", "/books/9")', {'type': 'https://bookshop.example/errors/not-found', 'title': 'Not found', 'status': 404, 'detail': '', 'instance': '/books/9'}),
          ('to_problem(418, "teapot", "/tea", "short and stout")["title"]', 'Error'),
          ('validation_errors([{"loc": ("body", "address", "zip"), "msg": "too short"}, {"loc": ("query", "limit"), "msg": "too big"}])', [{'field': 'address.zip', 'message': 'too short'}, {'field': 'limit', 'message': 'too big'}]),
          ('sorted(to_problem(422, "validation", "/orders", errors=[{"field": "qty", "message": "too big"}]))', ['detail', 'errors', 'instance', 'status', 'title', 'type'])],
         '''TITLES = {400: "Bad request", 401: "Not logged in", 403: "Forbidden", 404: "Not found", 409: "Conflict", 422: "Invalid fields", 500: "Server error"}


def to_problem(status, code, path, detail="", errors=None):
    body = {"type": "https://bookshop.example/errors/" + code, "title": TITLES.get(status, "Error"),
            "status": status, "detail": detail, "instance": path}
    if errors is not None:
        body["errors"] = errors
    return body


def validation_errors(raw):
    out = []
    for e in raw:
        field = ".".join(str(part) for part in e["loc"][1:])
        out.append({"field": field, "message": e["msg"]})
    return out
''',
         'Build the dict with the five standard members first. Add errors only when it is not None. For the field, skip loc[0] and join the rest with dots.',
         'Clients parse one shape for every error. The errors list is an extension member, which RFC 9457 allows next to the standard ones.')
K.assign('prefix_router', 'h', 'Join prefixes and dependencies like include_router',
         'Write a class <code>Router(prefix="", deps=())</code> with <code>add(path, name, deps=())</code> to add a route, <code>include(child, prefix="", deps=())</code> to include another Router, and <code>routes()</code> that returns a sorted list of (full_path, name, all_deps). The full path is: the include prefix, then the child&#39;s own prefix, then the route path. all_deps lists the dependencies from the outside in: the outer router&#39;s deps, the include deps, the child&#39;s own deps, then the route&#39;s deps. Includes can nest.',
         '''class Router:
    def __init__(self, prefix="", deps=()):
        self.prefix = prefix
        self.deps = list(deps)

    def add(self, path, name, deps=()):
        pass

    def include(self, child, prefix="", deps=()):
        pass

    def routes(self):
        return []
''',
         [('demo_routes()', [['/api/v1/admin/stats', 'stats', ['request_id', 'auth', 'admin']], ['/api/v1/books', 'list_books', ['request_id']], ['/api/v1/books/{id}', 'get_book', ['request_id', 'etag']], ['/healthz', 'healthz', ['request_id']]]),
          ('len(Router().routes())', 0)],
         '''class Router:
    def __init__(self, prefix="", deps=()):
        self.prefix = prefix
        self.deps = list(deps)
        self.own = []
        self.children = []

    def add(self, path, name, deps=()):
        self.own.append((path, name, list(deps)))

    def include(self, child, prefix="", deps=()):
        self.children.append((child, prefix, list(deps)))

    def _walk(self, outer_prefix, outer_deps):
        here = outer_prefix + self.prefix
        deps = outer_deps + self.deps
        out = []
        for path, name, d in self.own:
            out.append([here + path, name, deps + d])
        for child, prefix, d in self.children:
            out.extend(child._walk(here + prefix, deps + d))
        return out

    def routes(self):
        return sorted(self._walk("", []))


def demo_routes():
    books = Router(prefix="/books")
    books.add("", "list_books")
    books.add("/{id}", "get_book", deps=["etag"])
    admin = Router(prefix="/admin", deps=["admin"])
    admin.add("/stats", "stats")
    v1 = Router(prefix="/api/v1")
    v1.include(books)
    v1.include(admin, deps=["auth"])
    app = Router(deps=["request_id"])
    app.include(v1)
    app.add("/healthz", "healthz")
    return app.routes()
''',
         'Store routes and children. Then walk recursively, carrying the prefix so far and the deps so far, and add each layer&#39;s own part as you go down. Remember to put demo_routes in your solution, built exactly as the test expects.',
         'This is the include context FastAPI combines when it expands an included router: prefixes join from the outside in and dependencies run in the same order, which is why a router level admin check runs before the route&#39;s own dependencies.')

K.must('Layout', 'create_app() in app/main.py builds the app. One APIRouter per area in app/api/routers, shared Annotated aliases in app/api/deps.py, settings in app/core/config.py, models and session in app/db, Pydantic schemas apart from SQLAlchemy models, services without HTTP.')
K.must('Routers', 'APIRouter(prefix="/books", tags=["books"], dependencies=[Depends(check)]). include_router joins prefixes. Router dependencies are checks, their values are dropped. FastAPI 0.168: max_body_size on app, router or route gives 413, and app.routes holds included routers lazily, so read app.openapi()["paths"].')
K.must('Settings', 'class Settings(BaseSettings) with SettingsConfigDict(env_prefix="APP_", env_file=".env", env_nested_delimiter="__"). Precedence: arguments, environment, .env, defaults. SecretStr, no default for required secrets, @lru_cache get_settings and Depends(get_settings).')
K.must('Lifespan and health', '@asynccontextmanager async def lifespan(app): open, yield, close. FastAPI(lifespan=lifespan), app.state for shared objects. Liveness is cheap, readiness checks the database. SIGTERM runs the shut down part.')
K.must('Errors', 'RFC 9457 problem+json: type, title, status, detail, instance. Handlers for AppError, RequestValidationError, starlette HTTPException and Exception. Middleware added last runs first. The 500 handler runs outside your middleware.')
K.must('Auth wiring', 'security.py holds current_user from chapter 6.1. CurrentUser = Annotated[User, Security(current_user)]. Scopes on routers with dependencies=[Security(current_user, scopes=[...])]. Tests: app.dependency_overrides[current_user].')

T = K.topic(
    slug='py-fastapi-project', topic='py-fastapi-project',
    step=(1, 'A FastAPI service with a real database', 'py-p1', 'Turn FastAPI into a service a team can run: a real project layout with settings, lifespan, one error model and wired auth, then SQLAlchemy 2.1 and Alembic on PostgreSQL.', 'Advanced'),
    title='A real FastAPI project: layout, settings, lifespan, errors and auth', short='A real FastAPI project', badge='1.1', minutes=110,
    lead='Grow a FastAPI app from one file into a project a team can run: routers and an app factory, settings from the environment, a lifespan that opens the database, one error format for every answer, and the login from chapter 6.1 wired in once.',
    desc='A FastAPI project layout with create_app, APIRouter prefixes, tags and router dependencies, FastAPI 0.168 max_body_size and lazy router includes, pydantic-settings with env_prefix, .env, nested settings, SecretStr and lru_cache, the lifespan with a real PostgreSQL engine and health checks, a real Uvicorn server stopped with SIGTERM, RFC 9457 problem details from exception handlers, middleware order and request ids, auth from py-api-security wired with Security and Annotated aliases, setup on Windows, macOS and Linux, and the maths of time budgets and connection limits.',
    summary='Routers and create_app, pydantic-settings, lifespan and health checks, RFC 9457 errors, middleware order, auth wired once.',
    keywords=['FastAPI project', 'APIRouter', 'create_app', 'pydantic-settings', 'lifespan', 'health check', 'RFC 9457', 'problem details', 'middleware', 'max_body_size'],
    recap='<p>A project gives every part one place: routers for areas, settings from the environment, a lifespan for pools, one problem+json error shape and auth as router dependencies, all built by a factory that tests can call.</p>',
    added='2026-12-25', leet=leet_items())
