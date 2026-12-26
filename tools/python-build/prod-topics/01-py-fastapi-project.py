# Production web backends 1.1: a real FastAPI project. Checked against the FastAPI 0.168.4 source, docs and release
# notes (included routers 0.137.0, request body limits 0.164.0, lifespan dependencies 0.166.0), Starlette 1.11.2
# (order of middleware, body limiter), pydantic-settings 2.16.4, RFC 9457 and Uvicorn 0.58.0, with real runs on
# Python 3.14. Programs that need a database or a real server run on the build machine (pykit.server, see
# tools/python-build/PROD.md). Auth is taught in py-api-security and only wired in here.
import os

from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, local, server, lc, leet, files, leet_items, show, term, fill, lines, spread

chapter('py-fastapi-project')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('one_file', 'app_factory', 'settings_env', 'lifespan_pg', 'serve_real', 'error_model', 'crash_header', 'auth_wired'):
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
      errors.py            AppError and the exception handlers
      security.py          the token check from the API security chapter
      logging.py           log format and the request id
    api/
      deps.py              short Annotated names: DB, CurrentUser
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

K.lesson('idea', 'Why one file stops working', fill('''
[[src]]
<p>Picture a small tea stall. One person boils the water, pours the tea, takes the money and wipes the counter. Nothing is written down, because nothing needs to be. The owner knows where the sugar is. Now the stall becomes a restaurant with three rooms, twelve waiters and a second branch in another town. If everybody still worked the way the tea stall did, a new waiter would ask where the sugar is forty times a day, two waiters would take the same order, and each branch would invent its own prices.</p>
<p>So a restaurant divides the work. A host stands at the door and greets every guest. Each room has its own waiters. The kitchen cooks and does not talk to guests. A printed sheet in the office holds what differs between the branches, such as the opening hours. One card is used for bad news, so that a guest who cannot get the fish reads the same kind of card in every room. And one person unlocks the building in the morning and locks it at night.</p>
<p>A program that answers requests over the network goes through the same change. In the <a href="./py-fastapi.html">FastAPI chapter</a> you wrote an API in one file called <code>main.py</code>. That was the tea stall, and it was the right choice for learning. This chapter builds the restaurant. The host at the door is called <b>middleware</b>, code that every request passes. The rooms are <b>routers</b>, groups of addresses that belong together. The waiter who checks your booking is a <b>dependency</b>, a function that FastAPI calls before yours. The kitchen is your own function for one address, which FastAPI calls a path operation and most people call an <b>endpoint</b>. The office sheet is the <b>settings</b>. The card for bad news is the <b>error model</b>. Unlocking and locking is the <b>lifespan</b>.</p>
<p>The comparison breaks in one place. A restaurant must hire people before it can divide the work. A program does not get slower or more expensive when you cut it into ten files, because Python loads them once at the start and then works with the same functions in memory. Dividing costs only your attention, and that is also the reason not to do it too early.</p>
<h3>What goes wrong, in numbers</h3>
<p>The next program is a one file API with only one endpoint. It sells books, and it already has the three problems that make teams reorganise their code. The program sends itself six requests. For the first five it prints the status code and the names of the fields in the answer. Watch the names.</p>
[[one_file]]
<p>Read the middle column first. A request for nine copies is refused, yet it returns status 200, which means success. A client that looks at the status believes that the order went through. The author wrote <code>return</code> with an error text, and Python has no reason to complain. The unknown book gives 404 and the book that is sold out gives 409, the code for a conflict with the current state. Those two are right.</p>
<p>Now read the keys. The answers use <code>error</code>, <code>detail</code>, and <code>code</code> with <code>message</code>. The mobile app that talks to this API needs three ways to find out what went wrong, and that is after one endpoint. With sixty endpoints and four authors there will be more. Nobody decided this. Each author wrote what looked sensible that day, and no place in the code said how errors look.</p>
<p>The last line shows the second problem. The limit of five copies comes from an environment variable, a named text value that the operating system hands to a program. The program changes that variable to 50, as a test would, and the app still answers with five. The line <code>MAX_COPIES = int(...)</code> ran once, when Python loaded the file. After that the number is fixed. A test cannot give the app another limit without tricks, and neither can a second copy of the app in the same process.</p>
<p>The third problem is not in the output, because it is about people. Every change by every developer touches the same file. Two people who add unrelated endpoints on the same afternoon edit neighbouring lines, and their version control system asks one of them to sort it out by hand.</p>
<h3>The shape that solves it</h3>
<p>We need each answer to have one home. How errors look should be written in one place, so we need an error module. Settings should be created when somebody asks for them, so we need a function that builds them. Tests should get a fresh app, so we need a function that builds the app too. That function is called an <b>app factory</b>, and by custom its name is <code>create_app</code>. Once it exists, the rest falls into place around it: routers are handed to it, middleware is added in it, and nothing important happens merely because a file was imported.</p>
<p>The animation follows one request through the finished project. Choose a request at the top and press Step. Watch how far it gets. A good request travels through every layer to the endpoint and back. A bad one turns around earlier, and the layer where it turns tells you which part of the project refused it.</p>
[[viz]]
<p>Try the request without a token and then the one with a wrong year. Both fail, but at different depths. The missing token is noticed by a dependency. The wrong year gets past the dependencies and is noticed when Pydantic, the library that checks data against types, looks at the body. In both cases the endpoint never runs, so the endpoint may trust everything it receives. That is the real gain of the layers. Each one can rely on the ones before it.</p>
<h3>What it costs, and when to wait</h3>
<p>A project layout has a price. A newcomer who wants to know what <code>POST /orders</code> does opens the router, then the service, then the model, where the tea stall had it on one screen. If your whole API is five endpoints for an internal tool, keep one file and use only two things from this chapter: the settings class and the single error shape. They pay off from the first day. Bring in routers and packages when a second person joins, when a second environment such as a test server appears, or when you scroll for longer than you type.</p>
<p>A common belief is that the big layout is the professional one and the single file is for beginners. The FastAPI documentation itself starts with one file and offers the larger structure for bigger applications. What makes a service professional is that settings, errors and shared resources each have one home. The number of folders follows from that.</p>
[[versus]]
<p>To choose, count people and environments. One person and one environment can live in one file. As soon as either number is two, the right column saves more time than it costs.</p>
''', src=src('FastAPI 0.168.4 source, documentation and release notes, Starlette 1.11.2 source, pydantic-settings 2.16.4, RFC 9457 and Uvicorn 0.58.0. The basics are in <a href="./py-fastapi.html">the FastAPI chapter</a> and logins in <a href="./py-api-security.html">the API security chapter</a>.'),
    one_file=local('one_file', WHY), viz=viz('pyreqflow'),
    versus=versus('One file or a project', ['', 'One main.py', 'A project with create_app()'], [
        ['Settings', 'Constants, read when the file is imported', 'A Settings object, built when asked for and checked at the start'],
        ['Routes', 'Every address in one file', 'One router per area'],
        ['Errors', 'Each endpoint invents its own fields', 'One shape, made in one module'],
        ['Database', 'Opened when the module is imported', 'Opened at the start of the process, closed at its end'],
        ['Tests', 'Share the one global app', 'Call create_app() and swap parts']]))
, kw=['FastAPI project', 'project layout', 'app factory', 'create_app', 'middleware', 'routers', 'dependencies', 'lifespan', 'settings', 'error model'])

K.lesson('layout', 'Routers and the app factory', fill('''
<p>Think of the post in a large office building. A letter is addressed to building 4, floor 2, room 17. The driver only reads the building. The porter only reads the floor. The person on the floor only reads the room. Nobody has to know the whole address book, and when floor 2 is rebuilt, the driver does not notice.</p>
<p>A web address works the same way. In <code>/api/v1/books/7</code> the part <code>/api/v1</code> says which version of the API is meant, <code>/books</code> names the area, and <code>7</code> is one book. In a one file app you write the full address on every function. If you have twenty book endpoints and the team decides that everything moves under <code>/api/v1</code>, you edit twenty lines, and with luck you miss none of them.</p>
<h3>A router is an app without a door</h3>
<p>FastAPI has an object called <code>APIRouter</code>. You use it exactly like the app: <code>@books.get(...)</code> instead of <code>@app.get(...)</code>. The difference is that a router cannot receive requests by itself. It is only a list of endpoints with some properties that hold for all of them. The most useful property is the <b>prefix</b>, a piece of address that goes in front of every path in the router. With <code>APIRouter(prefix="/books")</code> the endpoint writes only what is special about it, for instance <code>"/{book_id}"</code>.</p>
<p>To make the endpoints reachable you hand the router to something bigger with <code>include_router</code>. That something can be the app, or another router. So prefixes can be stacked like the parts of the postal address. The books router goes into a router with the prefix <code>/api/v1</code>, and that one goes into the app. A later version two of the API is then one more router with <code>/api/v2</code>, and both can run side by side while old clients move over.</p>
<p>A router can also carry <b>tags</b>, which group its endpoints on the documentation page, and <b>dependencies</b>. You met dependencies in the FastAPI chapter as function parameters. On a router they are a list, and they run before every endpoint in it. This is the safest way to protect an area. If the admin check stands on the router, an endpoint that a colleague adds next year is protected without anyone thinking of it.</p>
<p>In the animation you can type the prefixes and decide where the check stands. Step through it once with the check on the router, then once with the check nowhere, and look at the last step.</p>
[[viz]]
<p>The path grew from the outside to the inside, and the checks were collected on the way. The final step with no check is the important one. The endpoint works, the tests for it pass, the documentation page looks fine, and anyone on the internet can delete books. A missing check makes no noise. That is why the check should hang on the router and not on the memory of the author.</p>
<h3>The factory</h3>
<p>We still need the place where everything is joined. It is a plain function that creates a FastAPI object, includes the routers and returns the object. Why a function and not just lines at the bottom of <code>main.py</code>? Because a function can be called twice. Every call gives a new app with its own overrides and its own state. A test can ask for one, change it and throw it away. Lines in a module run once per process, and what one test changes, the next one finds.</p>
<p>Here is a complete small project, written in one file so that you can run it, with a comment where each real file would begin. First it prints the routes it built, then it sends seven requests. It proves four things: that the prefixes joined, that the admin check covers its router, that large bodies are stopped, and that the factory gives separate apps.</p>
[[app]]
[[notes]]
<p>Take the first block. The books router wrote an empty path and the prefix <code>/books</code>, and the result is <code>/api/v1/books</code>. The health check has no version, because it was included straight into the app. Load balancers ask for it, and they should not have to change their settings when the API gets a version two.</p>
<p>In the second block, the third request carries a title of 2,000 letters and gets <b>413 Content Too Large</b>. The factory passed <code>max_body_size=1_000</code>, so FastAPI stops at 1,000 bytes. This setting exists since FastAPI 0.164.0 of 18 November 2026. Without it a FastAPI app accepts a body of any size, and tutorials written before that date cannot mention it. The two DELETE requests are identical except for one header. The first is refused with 403 by the router&#39;s check, the second passes and returns 204, which means done and nothing to say. The last request asks for <code>/books</code> without the version and gets 404. Nothing exists at that address, although the router object says <code>/books</code>.</p>
<h3>A layout to start from</h3>
<p>The tree below is one good way to spread these parts over files. Three rules explain most of it. Files in <code>api</code> may know about HTTP, files in <code>services</code> may not. The Pydantic models that describe what goes over the network live apart from the models of the database tables, because the two change for different reasons. And <code>main.py</code> only assembles.</p>
[[tree]]
<p>The second rule deserves an example. Your table of users has a column with the password hash. If one class described both the table and the answer, the hash would be one forgotten option away from the internet. With two classes it cannot leave, because the outgoing class has no such field.</p>
<h3>Under the surface</h3>
<p>Older versions of FastAPI copied every endpoint of a router at the moment you called <code>include_router</code>. An endpoint added to the router afterwards was simply missing. Since version 0.137.0, of 14 June 2026, the app keeps the router itself and works its way through the tree when a request arrives. The order of those two lines no longer matters. The price was paid by programs that walked through <code>app.routes</code> to list all endpoints. That list now contains whole routers. The FastAPI release notes call it an internal detail. If you need a list, read <code>app.openapi()["paths"]</code>, as the program above does. That is the public description of your API and it stays stable.</p>
<p>Inside one router the order still matters. FastAPI tries the endpoints from top to bottom and takes the first that fits. If <code>/{book_id}</code> stands above <code>/newest</code>, a request for <code>/books/newest</code> reaches the first one, and the answer is 422 because the word newest is not a number. Put fixed paths above paths with a variable.</p>
<h3>How this goes wrong</h3>
<p>Two mistakes are common. The first is the circular import: <code>main.py</code> imports the books router, and the books router imports something from <code>main.py</code>, often the app or a settings object. Python then finds a half loaded module and raises an ImportError. The cure is a direction. Routers import from <code>deps</code>, <code>services</code> and <code>core</code>, and nothing ever imports from <code>main</code>.</p>
<p>The second is splitting by kind instead of by area once the project grows: one giant <code>schemas.py</code>, one giant <code>services.py</code>. A change to orders then touches four files that everybody else is editing too. When an area has more than a handful of files, give it a folder of its own, with its router, its schemas and its service together.</p>
<p>So a router groups endpoints and gives them a shared address and shared checks, and a factory joins the routers into an app that can be built as often as you like.</p>
''', viz=viz('pyprefix'), app=local('app_factory', WHY),
    notes=lines(SRC('app_factory'), [
        ('class BookIn', 'What a client may send. The id is not in it, because the server chooses the id.'),
        ('def require_admin', 'A dependency. It returns nothing, it only lets the request pass or raises an error.'),
        ('books = APIRouter', 'The prefix and the tag hold for every endpoint of this router.'),
        ('dependencies=[Depends(require_admin)]', 'The check for the whole router. Its return value would be thrown away.'),
        ('max_body_size=1_000', 'The largest body in bytes, very small here so that you can see it work. A router or a single endpoint may set its own limit.'),
        ('v1.include_router(books)', 'A router goes into a router, and the prefixes join.'),
        ('app = create_app()', 'The one line that a server such as Uvicorn needs. Tests call create_app() themselves.')]),
    tree=show('A FastAPI project tree', TREE, {3: 'The example file lists every setting, so a new developer knows what to set.', 4: 'Real secrets live only on your machine and on the server, never in version control.', 9: 'It assembles and holds no endpoints of its own.', 16: 'Short names that every router imports.', 25: 'Rules such as "an order needs stock". They can be tested without HTTP.', 27: 'Builds the app for tests with the same factory.'}, lang='text')),
    kw=['project layout', 'APIRouter', 'include_router', 'prefix', 'tags', 'router dependencies', 'create_app', 'max_body_size', '413', 'API versioning', 'circular import'])

K.lesson('settings', 'Settings that are checked before the first request', fill('''
<p>A touring theatre plays the same piece in a different hall every week. The text of the play never changes. What changes is on one sheet of paper: the width of the stage, the number of seats, the phone number of the local electrician. The crew reads the sheet in the afternoon. If the width is missing, they find out at three o&#39;clock, with time to make a call. A crew that starts the show without reading it finds out in the second act.</p>
<p>Your code is the play, and it should be the same everywhere. On your laptop it talks to a small local database, on the test server to another one, and in production to the real one. The address of the database, the passwords and the size of a pool are the sheet of paper. They are called <b>configuration</b> or settings. The comparison has a limit: a theatre sheet may lie open on a table, but some settings are secrets, and those need more care than paper.</p>
<h3>Why constants and os.environ are not enough</h3>
<p>The first attempt is usually a constant, <code>DB_PASSWORD = "summer24"</code>. It works, and then it is in version control, where every copy of the project and every past version keep it for ever. Changing the password later does not remove the old one from the history, and moving to the test server means editing code.</p>
<p>The second attempt is an <b>environment variable</b>. The operating system gives each program a list of names and values when it starts, and Python shows it as <code>os.environ</code>. The same code then runs everywhere and only the list differs. This is the advice of the well known Twelve-Factor App guide, and it is right, but plain <code>os.environ</code> has a weakness. Every value is a text. If the server sets <code>DEBUG=false</code>, your program gets the text "false", and in Python any text that is not empty counts as true. <code>if os.environ["DEBUG"]:</code> therefore switches debugging on. And if a name is misspelled, you get a KeyError at the moment the value is first needed, perhaps at night when the first refund is processed.</p>
<p>So we need three more things. The texts have to become real types. Wrong and missing values have to be noticed at the start. And there should be one list of all settings that a new colleague can read. A Pydantic model does all three for request bodies already. The package <b>pydantic-settings</b> uses the same idea for settings: you write a class with typed fields, and creating an object of that class reads the values from outside.</p>
<h3>Where a value can come from</h3>
<p>When you create a <code>Settings()</code> object, the library looks for each field in several places, in a fixed order, and takes the first value it finds. Arguments in the code come first, then environment variables, then a file named <code>.env</code>, and last the default in the class. The <code>.env</code> file is a comfort for your own computer: a small text file with one <code>NAME=value</code> per line, so that you need not set variables by hand each morning. On a server there is usually no such file.</p>
<p>In the animation you can fill each place yourself. Begin with the values given, then empty the environment field, then type the word lots into it. Watch where the search stops, and what happens after it has stopped.</p>
[[viz]]
<p>The case with the word lots teaches more than it seems. The .env file held a perfectly good 2, and yet the program refused to start. The search stops at the first place that has a value, and only then is the value checked. There is no quiet fallback to the next place. That is what you want, because a server that silently ignores its own configuration is very hard to understand.</p>
<h3>The same order in a real program</h3>
<p>The next program writes a .env file, then plays through five situations: only the file, then the file and the environment, then an argument, then two wrong values, and last the way FastAPI code shares one settings object.</p>
[[prog]]
[[notes]]
<p>Situation 1 is a developer&#39;s laptop. The prefix <code>BOOKSHOP_</code> is taken off, so <code>BOOKSHOP_DEBUG=true</code> fills the field <code>debug</code>, and the text became a real True. The prefix keeps two services on one machine apart. The name <code>BOOKSHOP_POOL__SIZE</code> has two underscores in the middle, and that filled the field <code>size</code> inside the field <code>pool</code>. The secret prints as ten stars. It is not encrypted, it only refuses to show itself, and you have to call <code>get_secret_value()</code> to get the text. That single extra word keeps it out of log lines written in a hurry.</p>
<p>Situation 2 is the server. The environment says prod, false and 20, and all three win over the file. The list of allowed web origins was written as JSON, and it arrived as a Python list. Then look at the end of the next line. It says that the database password is visible in the printed settings object. The password sits inside the database address, and an address is not a SecretStr. So one innocent <code>print(settings)</code> would write it into the log. Never log the whole object. If you want to be safe from yourself, keep the password in a SecretStr field of its own and put the address together in one function.</p>
<p>Situation 3 is a test. It passes an argument, which beats everything, and the pool size is 1. Situation 4 has two mistakes at once, a MySQL address and the word lots. Both are listed in one error with the names of the fields. The program did not stop at the first, so you fix both in one go. Situation 5 calls <code>get_settings()</code> twice and gets the same object. The decorator <code>lru_cache</code> remembers the result of the first call, so the environment is read once.</p>
<h3>How the rest of the app gets it</h3>
<p>An endpoint that needs a setting asks for it like any other dependency: <code>settings: Annotated[Settings, Depends(get_settings)]</code>. It would be shorter to write <code>settings = Settings()</code> at the top of a module and import that object. Then we are back at the limit of five copies from the first lesson. The object would be created by an import, before a test had a chance to say anything. With a dependency, a test replaces the function with <code>app.dependency_overrides</code>, and with a factory you can also write <code>create_app(settings)</code> and pass the object in.</p>
<p>Give no default to a value without which the app must not run. In the program, <code>secret_key: SecretStr</code> has none. A forgotten key then stops the start with the words Field required. The dangerous alternative is a default such as "changeme", because the app starts, everything works, and the logins of your real customers are signed with a word that stands in your public repository.</p>
<h3>What it costs and how it fails</h3>
<p>Reading settings takes a few milliseconds at the start and nothing afterwards. The price is a different one: a change needs a restart. For values that people want to change while the service runs, such as switching a feature off, environment variables are the wrong tool, and you should keep those in the database or in a feature flag service.</p>
<p>The most common failure in practice is <code>extra="ignore"</code> together with a spelling mistake. Someone sets <code>BOOKSHOP_DEBG=false</code>, nothing complains, and the default is used. The library cannot know that this variable was meant for it. Print the names of the settings and where each value came from at the start, without the values of secrets, and such a mistake is found in a minute. Another one is the .env file that lands in version control. Put it into <code>.gitignore</code> on the first day, and commit a <code>.env.example</code> with every name and a harmless value.</p>
<p>Some people believe that environment variables are a safe place for secrets. They are safer than code. But every library in your process can read them, and crash reports sometimes include them. Large companies let the platform place secrets in memory or in files that only the service may read, and pydantic-settings can read such files from a secrets folder as well.</p>
[[cards]]
<p>Settings belong outside the code, in one typed class, read once and checked before the first request. If the app starts, its configuration was at least complete and of the right types.</p>
''', viz=viz('pysettings'), prog=local('settings_env', 'It writes a .env file in a temporary folder and changes environment variables, which the page&#39;s Python sandbox does not allow. Install it with <code>pip install pydantic-settings</code>.'),
    notes=lines(SRC('settings_env'), [
        ('env_prefix="BOOKSHOP_"', 'The name of the variable is the prefix plus the name of the field, in capitals.'),
        ('database_url: PostgresDsn', 'A type that only accepts addresses of a PostgreSQL database.'),
        ('secret_key: SecretStr', 'Required, because there is no default.'),
        ('except ValidationError', 'A real app does not catch this. It lets the program end, and the message goes to the log.'),
        ('@lru_cache', 'Remember the result of the first call.')]),
    cards=fxs(fx('Search order', 'argument, environment, .env, secrets folder, default', 'The first place that has a value wins, and only that value is checked.', key=True),
              fx('Name of a nested field', 'PREFIX + FIELD + __ + INNER', 'BOOKSHOP_POOL__SIZE fills settings.pool.size. The two underscores are your choice, set with env_nested_delimiter.'))),
    kw=['pydantic-settings', 'BaseSettings', 'SettingsConfigDict', 'env_prefix', 'env_nested_delimiter', '.env', 'SecretStr', 'PostgresDsn', 'lru_cache', 'twelve factor', 'configuration'])

K.lesson('lifespan', 'Opening and closing: the lifespan and health checks', fill('''
<p>A swimming pool opens at eight. Long before that, somebody has filled it, warmed the water and tested it. At night the reverse happens. The last swimmers finish their lane, then the doors close, then the pumps stop. No one would fill the pool again for each swimmer, and no one would switch the pumps off while people are in the water.</p>
<p>A web service has the same three parts to its day. Before the first request it opens things that are expensive to open. During the day it lends them out. At the end it closes them in the right order. The most important of these things is the <b>connection pool</b>, a small set of open connections to the database. Opening one connection to PostgreSQL means a network connection, a login and a new process on the database server, which takes milliseconds. Asking a question over an open connection can take less than one. So we open a few at the start and let requests borrow them.</p>
<p>The swimming pool misleads in one respect. It opens once a day. A service is started and stopped at every deploy, which is the act of replacing the running version with a new one, and busy teams do that many times a day. Each copy of the program also has its own pool. Starting and stopping are ordinary events here, and they have to be good.</p>
<h3>A dependency that lives as long as the app</h3>
<p>You know dependencies that use <code>yield</code>: the part before <code>yield</code> runs first, the endpoint gets the value, and the part after it cleans up. Normally that happens for each request. Since version 0.166.0, of 9 December 2026, FastAPI can run such a function once for the whole life of the app. You write <code>Depends(open_engine, scope="lifespan")</code>. The part before <code>yield</code> runs at the start, every request receives the same object, and the part after <code>yield</code> runs at the end. The FastAPI documentation now recommends this form.</p>
<p>You will also meet the older one, a function handed over as <code>FastAPI(lifespan=...)</code>. It does the same work, but the object it opens has to be parked on <code>app.state</code> and fetched from there. Even older is <code>@app.on_event("startup")</code>, which is deprecated, meaning that it still works and should not be used in new code.</p>
<h3>Two questions from outside</h3>
<p>A service rarely stands alone. In front of it is usually a <b>load balancer</b>, a program that spreads requests over several copies of your app, and around it a platform such as Kubernetes that starts and restarts those copies. Both need to know how a copy is doing, and they ask by sending a request every few seconds. This is a <b>health check</b>. There are two different questions, and mixing them up causes outages.</p>
<p>The first question is whether the process is alive. If the answer is no, the platform kills it and starts a new one. This is <b>liveness</b>. The second is whether the process can do useful work at this moment. If not, the load balancer sends no traffic, and nobody is killed. This is <b>readiness</b>. A process that waits for its database is alive and not ready.</p>
<p>The animation shows one process from its start to its end on a time line. Play the normal case first. Then let the database go away for two seconds. After that, tick the box that makes the liveness check ask the database too.</p>
[[viz]]
<p>With the plain liveness check, a database that is gone for two seconds cost two seconds without traffic, and then everything went on. With the wrong one, the platform saw a failed liveness check and restarted a process that had nothing wrong with it. Every copy of the service asks the same database, so in reality all of them restart together, and all of them open new connections at the moment the database tries to recover. A short hiccup has become an outage. Keep liveness so simple that it can only fail when the process itself is stuck.</p>
<h3>The real thing, with PostgreSQL</h3>
<p>The next program builds an app whose engine is a lifespan dependency. An <b>engine</b> is the SQLAlchemy object that owns the pool, and the next chapter is about it. The program starts the app, asks both health checks, sends twenty readiness checks at once, stops the app, and then tries to start a second app whose database does not exist.</p>
[[pg]]
[[notes]]
<p>The first line appears before any request was sent. The app asked the database for its version, so we know that the address and the password are right. Then come the two checks. After them, twenty requests at the same moment were answered with 200 although the pool holds only five connections. Each check needs a connection for about a millisecond, so the others wait a moment and take their turn. The pool limits how many work at the same time, not how many can be served.</p>
<p>The line about the disposed engine comes after the last request. And the final line is the case you will be grateful for. The database <code>no_such_db</code> does not exist, the check before <code>yield</code> raised an error, and the app never started. On a real platform the new version would fail its start, the old version would keep serving, and the wrong address would be found by the deploy and not by a customer.</p>
<h3>The same with a real server</h3>
<p>So far the program played the server itself, with a small helper called LifespanManager. Now we use a real one. <b>Uvicorn</b> is the program that accepts network connections and passes each request to your app. The next program starts Uvicorn as a separate process, sends two real requests and then stops it with SIGTERM. That is a signal, a short message from the operating system that politely asks a process to end. Docker, systemd and Kubernetes all send it when they replace a service. This app uses the older <code>lifespan=</code> form, so you can see it once.</p>
[[real]]
<p>Read the server lines from top to bottom. Uvicorn first runs the opening part and only then prints that it is running on port 8000. Until that moment nobody can connect. After the signal it prints Shutting down, waits for open requests, and then runs our closing part. The exit code of the process is -15. A negative number means that the process ended by that signal, and SIGTERM has the number 15. Uvicorn does its cleanup first and then ends itself with the signal, so that the parent process sees the true reason.</p>
<h3>What can still go wrong</h3>
<p>Give the closing part a time limit. By default Uvicorn waits for running requests without an end, while Kubernetes sends SIGKILL after 30 seconds, and SIGKILL cannot be handled. A download that runs for a minute is then cut, and the code after <code>yield</code> never runs. Set <code>--timeout-graceful-shutdown 20</code>, so that the server gives up a little earlier than the platform and can still close its pool.</p>
<p>The second trap is slow work before <code>yield</code>. Loading a large machine learning model for a minute is legal, but the liveness check must not kill the process during that time. Kubernetes has a third check for this, the startup probe, and the other two wait until it has passed once.</p>
<p>The third concerns numbers. Each process has its own pool. PostgreSQL accepts 100 connections by default and keeps 3 of them for administrators. Before you make a pool bigger, multiply: the number of machines, times the processes on each, times the largest pool size.</p>
[[fx]]
[[budget]]
<p>A frequent belief is that readiness should check everything the service talks to, the database, the cache, the payment company and the mail server. Think it through. When the mail server has a bad day, every copy of your shop says not ready, and the load balancer has nowhere to send customers who only want to browse. Check only what you cannot work without at all.</p>
<p>In short, open shared resources once in a lifespan dependency, refuse to start when they are broken, keep liveness trivial, and let readiness tell the truth.</p>
''', viz=viz('pylife'), pg=server('lifespan_pg', 'It opens a real SQLAlchemy engine to PostgreSQL and checks it with SELECT 1.', needs=('pg',)),
    notes=lines(SRC('lifespan_pg'), [
        ('async def open_engine', 'One function holds the opening and the closing. It sits inside create_app, so it knows the address that was passed in.'),
        ('version = (await', 'A first real question to the database. If it fails, the start fails.'),
        ('yield engine', 'Everything above ran at the start. Everything below waits for the end.'),
        ('scope="lifespan"', 'Once per app, not once per request.'),
        ('def live()', 'No database here, on purpose.'),
        ('async with LifespanManager(app)', 'Runs the start and, at the end of the block, the stop. ASGITransport alone does not.')]),
    real=server('serve_real', 'It starts uvicorn as a separate process on a real port and talks to it over HTTP.', needs=('http',)),
    fx=fxs(fx('Connections the database sees', 'machines &times; processes &times; (pool_size + max_overflow) &le; max_connections &minus; 3', 'max_overflow is how many extra connections a pool may open for a short time. The next chapter explains it.', key=True)),
    budget=steps('Worked example: how big can the pool be', [
        'PostgreSQL allows 100 connections, and 3 are kept back. That leaves 97.',
        'The service runs on 2 machines with 4 Uvicorn processes each. That is 8 processes, each with its own pool.',
        'With pool_size = 5 and max_overflow = 5, one process may open 10 connections.',
        '8 &times; 10 = 80 connections at most. The remaining 17 are enough for migrations, a background worker and a person with psql.',
        eq('80 &le; 97, so these settings are safe')])),
    kw=['lifespan', 'Depends scope', 'app.state', 'start up', 'shut down', 'SIGTERM', 'uvicorn', 'health check', 'liveness', 'readiness', 'connection pool', 'graceful shutdown', 'max_connections'])

K.lesson('errors', 'One error shape for the whole API', fill('''
<p>When a parcel cannot be delivered, the postman leaves a card. It is always the same card: a reason with a tick beside it, the date, a parcel number and where to go. Nobody has to learn a new card for each reason. And when you ring the service desk, you read out the number and they find your parcel. The postman does not write his personal thoughts about the van on it.</p>
<p>An API should leave such a card. A client program has to read it, so the fields must always have the same names. A person has to understand it, so it needs a sentence. The support team has to find the case, so it needs a number. And it must not contain what happened inside, because file names and SQL statements help an attacker more than a customer. The comparison ends at the reader. A human can cope with a slightly different card. A program cannot, and one renamed field breaks it.</p>
<h3>A standard card</h3>
<p>You could invent your own fields, and every company did for years. The internet standards body wrote down a common form instead. <b>RFC 9457</b>, "Problem Details for HTTP APIs", from July 2023, describes a JSON object with five fields. <code>type</code> is an address that names the kind of problem. <code>title</code> is a short sentence that is the same for every problem of that kind. <code>status</code> repeats the HTTP status. <code>detail</code> explains this one case. <code>instance</code> says where it happened. You may add fields of your own. The answer is sent with the content type <code>application/problem+json</code>, so a client can tell from the header alone that it holds a problem and not a book.</p>
<p>The field <code>type</code> is the one that programs should look at. Titles get reworded and translated. A client that shows a special page when a book is sold out should compare the type, never the text.</p>
<h3>Raise anywhere, translate in one place</h3>
<p>Now we need a way to produce the card without repeating it. The rule "you cannot buy more than we have" belongs in a service, and services should not know about HTTP. So the service raises an ordinary Python exception of our own, here <code>AppError</code>. FastAPI lets us register an <b>exception handler</b>, a function that is called when an exception of a certain class leaves an endpoint, and that turns it into an answer.</p>
<p>Four handlers cover everything. One is for our own <code>AppError</code>. One is for <code>RequestValidationError</code>, which FastAPI raises when a body or a parameter has the wrong form. One is for <code>HTTPException</code>, which includes the 404 for an address that does not exist. The last is for plain <code>Exception</code>, meaning a bug. That one must say little to the client and everything to the log.</p>
<h3>The request id</h3>
<p>The number on the card is made by middleware. A <b>middleware</b> wraps the whole app. It gets the request before your endpoint, passes it on with <code>call_next</code>, and gets the answer on the way out. Ours invents a short random id, or takes the one the client sent, stores it on the request, and copies it into a header of the answer. Every log line about this request can carry the same id. When a customer reads out these eight characters, you search the log for it and see one request among millions.</p>
<p>The program has two middlewares, four handlers and one endpoint that can fail in every way. The first request is good, and the program prints the order in which the parts ran.</p>
[[model]]
[[notes]]
<p>Start with the order of work. The request id middleware ran first, although it stands second in the file. Each <code>@app.middleware</code> wraps what is already there, like a second envelope around the first, so the one added last is the outermost. The answer passes them in reverse order.</p>
<p>Then compare the failures. The 409, the 422 and the 500 all have the content type of a problem, a title and a request id. The 422 carries an extra field with one entry for each wrong input, so a form can mark both fields at once. The 500 says that something went wrong and asks the customer to quote the id. The real reason, <code>KeyError(&#39;missing&#39;)</code>, appears only in the log line above it, next to the same id. The ids are random and look different each time the page is built, but within one request they match.</p>
<p>One line does not fit. For the 500, the id in the header is None. The next part explains why.</p>
<h3>Why the crash lost its header</h3>
<p>The middleware wrote <code>response = await call_next(request)</code> and set the header on the line after it. When the endpoint raises an exception that nobody expected, <code>call_next</code> does not return a response. The exception flies through this function like through any other, and the line with the header never runs. Further out, a layer that Starlette adds itself catches it. Starlette is the library under FastAPI that handles requests and answers. Its outermost layer, ServerErrorMiddleware, calls our last handler and sends the 500. By then our middleware is behind it.</p>
<p>You may read the advice to write the middleware in another style to solve this. It does not help, because the position is the problem and not the style. Everything added to the app sits inside that outermost layer. The simple cure is to let the handler set the header itself. This program does the same crash twice, without and with that line, and then prints the layers from the outside to the inside.</p>
[[crash]]
<p>The second and the fourth line are the same crash, and only the last one has the id. The list at the end is the real order in FastAPI 0.168.4. Our own middleware appears under the name BaseHTTPMiddleware. Look at what stands outside it: the layer for crashes, one for tracing, and the one that counts the bytes of the body. Inside it is ExceptionMiddleware, which runs the other three handlers. That is why the 409 and the 422 passed through our middleware and got their header, and the 500 did not.</p>
<p>The body limiter also stands outside. When it refuses a request because the length in the header is already too large, it sends the plain text Content Too Large. In our tests that answer had neither our request id nor our problem format. If your clients insist on one format, they must expect this exception, or the proxy in front of the app must set the limit.</p>
<h3>What it costs and what to watch</h3>
<p>Error handling like this adds microseconds. The danger lies in catching too much. If a handler for Exception answers 500 and forgets to write a log line, bugs vanish without a trace. Log first, answer second. The opposite danger is telling too much. While you develop, it is tempting to put <code>str(exc)</code> into the detail. A database error contains the statement and sometimes the values, and those values can be somebody&#39;s address.</p>
<p>Some teams believe that a clean API returns 200 every time and puts the real result into the body. Then every tool between you and the client is blind. Load balancers count no errors, browsers and caches store the failure as if it were good, and retry logic never starts. Use the status code for what it is made for.</p>
[[story]]
<p>One shape, made by four handlers, with an id that also stands in the log. The client learns enough to react, and you learn enough to repair it.</p>
''', model=local('error_model', WHY),
    notes=lines(SRC('error_model'), [
        ('class AppError', 'Raised by business code. It knows the kind of problem and the status, and nothing about JSON.'),
        ('def problem(', 'The only place that builds an error answer.'),
        ('added first, so it sits INSIDE', 'The first middleware is the inner envelope.'),
        ('request.state.request_id =', 'request.state is a place for things that belong to this one request.'),
        ('@app.exception_handler(StarletteHTTPException)', 'Register the Starlette class. FastAPI&#39;s own HTTPException is a child of it, so this catches both, and also the 404 for an unknown path.'),
        ('log.error(', 'The full truth goes to the log, with the id.')]),
    crash=local('crash_header', WHY),
    story=scene('one header that stopped a server', '<p>On 12 February 2024 a security advisory for python-multipart was published, the library that FastAPI uses to read forms (<a href="https://github.com/Kludex/python-multipart/security/advisories/GHSA-2jv5-9r88-3w3p" target="_blank" rel="noopener">CVE-2024-24762</a>). A specially written Content-Type header made a search pattern in the library calculate for minutes. During that time the event loop was held, so the process could answer nobody else. It only affected apps that read form data. The fix came with python-multipart 0.0.7 and FastAPI 0.109.1.</p><p>No error handler helps against this, because no error is raised. Two habits do. Keep dependencies up to date with a tool that reads such advisories, for example pip-audit in your build. And refuse early what you do not need: a body limit, limits on the number of form fields with <code>form_limits</code>, which FastAPI has since 0.165.0, and a time limit in the proxy.</p>')),
    kw=['error model', 'RFC 9457', 'problem details', 'application/problem+json', 'exception_handler', 'RequestValidationError', 'HTTPException', 'middleware order', 'request id', 'ServerErrorMiddleware', 'CVE-2024-24762'])

K.lesson('auth', 'Wiring the login once', fill('''
<p>At a festival you show your ticket at the entrance and get a wristband. After that nobody asks for the ticket. The guard at the main field looks for any band. The guard at the backstage door looks for a red one. The people who run the food stalls do not check anything, they can rely on the guards.</p>
<p>In the <a href="./py-api-security.html">API security chapter</a> you built the ticket office. A user logs in with a password and receives a <b>token</b>, a signed text that says who they are and what they may do. The permissions in it are called <b>scopes</b>, for example <code>books:write</code>. This chapter changes none of that. It answers a smaller question that decides whether a real project is safe: where do the guards stand.</p>
<p>The festival has one advantage over us. Guards see every person who walks past. In an API, a guard only exists where somebody wrote one. A forgotten guard looks the same as an open door that was meant to be open.</p>
<h3>From a copied check to a name</h3>
<p>The simple version puts the check into every endpoint: read the header, decode the token, look at the scopes, raise 401 or 403. After ten endpoints there are ten copies, and one of them has a small difference that nobody intended. So the check becomes one function, <code>current_user</code>, in <code>core/security.py</code>. Endpoints receive its result as a parameter.</p>
<p>That still leaves a long line in every signature: <code>user: Annotated[User, Security(current_user, scopes=["books:write"])]</code>. <code>Security</code> is a form of <code>Depends</code> that can carry scopes. Python lets us give the long type a short name, once, in <code>api/deps.py</code>: <code>Writer = Annotated[User, Security(...)]</code>. Now an endpoint says <code>user: Writer</code>. The gain is more than fewer letters. A reviewer who sees the word Writer knows what is required without reading a scope list, and a change of the rule happens in one line.</p>
<p>For a whole area the guard goes on the router, as in the second lesson. The admin router gets <code>dependencies=[Security(current_user, scopes=["admin"])]</code>, and everything in it is closed.</p>
<h3>Following three people through it</h3>
<p>The program below has a public router, one for the logged in user and one for administrators. A visitor without a token, Ann with the scope <code>books:write</code> and boss with the scope <code>admin</code> try different things. Before you look at the output, follow Ann by hand. She asks for <code>/admin/stats</code>. The router&#39;s guard runs first. It decodes the token and finds her name and one scope. The router needs admin, admin is not in her list, so the answer is 403, and the function <code>stats</code> never starts.</p>
[[prog]]
[[notes]]
<p>The first line needs no login, because the endpoint has no user parameter and its router has no guard. The second has no token and gets <b>401</b>, which means that we do not know who you are. The fifth is Ann at the admin door and gets <b>403</b>: we know who you are, and you may not. Clients treat the two differently. After a 401 an app shows the login page. After a 403 a new login would change nothing.</p>
<p>In the third line look at the owner. Ann did not send her name. It came from the token. If the endpoint had accepted an owner field in the request, Ann could have written boss into it. Take the identity from the token and never from the input. The fourth line lists two books, because the endpoint filtered by that same name.</p>
<p>The line called test override has no token at all and gets 200. The program replaced <code>current_user</code> with a function that returns a made up user. One line in a test does that for every route, because every route uses the same function. That is a reward for having only one guard. The last line proves that the documentation page knows about the login: it found one security scheme, so the page shows one Authorize button.</p>
<h3>Inside a request</h3>
<p>Suppose an admin endpoint also needs to know who is asking, to write it into a log. The router has already run the check, but its result is thrown away. The endpoint simply adds <code>user: CurrentUser</code>. FastAPI notices that the same function is needed again in the same request and reuses results where it can, so a repeated check costs little. FastAPI also runs dependencies before it calls your function but after it has read the body. A stranger with a large upload is therefore refused only after the server has received the bytes, which is one more reason to set a body limit.</p>
<h3>The guard that is not enough</h3>
<p>A scope says what kind of thing a user may do. It says nothing about which one. Ann may change books, but may she change Ben&#39;s book. The guard cannot know, because the owner of book 7 is in the database. This second check belongs into the query itself, <code>WHERE id = :id AND owner_id = :user</code>. If no row comes back, answer 404. Missing this check is the first entry in the OWASP list of API security risks, under the name broken object level authorization, and the security chapter shows it in detail.</p>
<p>Another belief worth correcting is that hiding admin pages from the menu protects them. The menu is drawn by the client. Anyone can send a request to an address they were not shown.</p>
<p>How would you notice a missing guard. Write one test that walks through <code>app.openapi()["paths"]</code>, calls every operation without a token and expects 401, except for a short list of addresses that are meant to be public. A new endpoint without a guard then fails the test on the day it is written. It is ten lines, and it checks the thing people forget.</p>
[[table]]
<p>Read the table from the top when you add an endpoint, and take the first row that fits. If you are unsure, take the stricter one, because a guard that is too strict is reported within a day and one that is missing may never be.</p>
''', prog=local('auth_wired', 'It uses asyncio.run and httpx.AsyncClient. Install everything with <code>pip install "fastapi[standard]" httpx pyjwt</code>.'),
    notes=lines(SRC('auth_wired'), [
        ('SECRET = secrets', 'A random key for this demo. In the project it comes from the settings and is the same in every process.'),
        ('def current_user', 'The one guard. SecurityScopes holds the scopes that the calling route asked for.'),
        ('Writer = Annotated', 'A name for "a logged in user who may write books".'),
        ('admin = APIRouter', 'The guard for a whole router.'),
        ('def add_book(title', 'The owner is taken from the token.'),
        ('dependency_overrides[current_user]', 'What a test does: replace the guard by a function that returns a user.')]),
    table=table(['Need', 'How the project writes it'], [
        ['A whole area for one role', 'APIRouter(prefix="/admin", dependencies=[Security(current_user, scopes=["admin"])])'],
        ['One route that needs a scope', 'user: Writer'],
        ['Any logged in user', 'user: CurrentUser'],
        ['Only the owner of this row', 'user: CurrentUser, and the owner in the WHERE of the query'],
        ['Everybody', 'no user parameter, and the path is on the public list of the test']])),
    kw=['auth', 'Security', 'SecurityScopes', 'OAuth2PasswordBearer', 'router dependencies', 'Annotated', 'CurrentUser', 'dependency_overrides', 'scopes', 'JWT', '401', '403', 'owner check'])

K.lesson('setup', 'Install the tools and build your own', fill('''
<p>All chapters of this part use the same four tools: Python 3.14, uv, PostgreSQL 16 and Redis. <b>uv</b> creates projects and installs packages, much faster than pip. <b>PostgreSQL</b> is the database. <b>Redis</b> is a fast store in memory that chapter 1.4 uses as a queue. Install them once and leave them running.</p>
[[py]][[pg]][[redis]]
<p>Then check each one. The two database commands must answer, because the programs of the next chapters connect to exactly these addresses.</p>
[[check]]
<p>To run a project while you develop, use the FastAPI command. It restarts the server whenever you save a file. For production there is a second form without the restart, and it can start several processes.</p>
[[run]]
[[lab]]
''', py=setup('Python 3.14 and uv', [
        ('Windows', 'winget install --id=astral-sh.uv -e, then open a new terminal and run uv python install 3.14.'),
        ('macOS', 'brew install uv, then uv python install 3.14.'),
        ('Linux', 'Install uv with the command on docs.astral.sh/uv, then uv python install 3.14.'),
        ('Every system', 'uv init bookshop, cd bookshop, uv add "fastapi[standard]" pydantic-settings "sqlalchemy[asyncio]" asyncpg alembic, and uv add --dev pytest pytest-asyncio httpx asgi-lifespan.')]),
    pg=setup('PostgreSQL 16', [
        ('Windows', 'Download the installer from postgresql.org/download/windows and keep port 5432. Choose postgres as the password for these lessons.'),
        ('macOS', 'brew install postgresql@16, then brew services start postgresql@16. Homebrew creates a user with your name, so run createuser -s postgres once.'),
        ('Linux (Ubuntu 24.04)', 'sudo apt install postgresql, which is version 16 there. Then sudo -u postgres psql -c "ALTER USER postgres PASSWORD &#39;postgres&#39;".'),
        ('Every system', 'createdb -h localhost -U postgres bookshop. The programs use postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop unless DATABASE_URL says otherwise.')]),
    redis=setup('Redis, for chapter 1.4', [
        ('Windows', 'Install WSL with wsl --install, and follow the Linux line inside it.'),
        ('macOS', 'brew install redis, then brew services start redis.'),
        ('Linux', 'sudo apt install redis-server. It listens on localhost:6379.')]),
    check=show('Check the tools', '''uv run python --version
psql -h localhost -U postgres -d bookshop -c "SELECT 1"
redis-cli ping''', {1: 'Python 3.14 or newer.', 2: 'Asks for the password and prints a table with the number 1.', 3: 'Prints PONG.'}, lang='shell'),
    run=show('Run the project', '''uv run fastapi dev app/main.py
uv run fastapi run app/main.py --workers 4''', {1: 'Development. The API is at http://127.0.0.1:8000 and its documentation at /docs.', 2: 'Production style, with four processes. Each has its own pool.'}, lang='shell'),
    lab=lab('turn one file into a project', '<p>Take the one file API from <a href="./py-fastapi.html">the FastAPI chapter</a>.</p><p>1. Create the folders of the layout lesson. 2. Move the settings into a Settings class with env_prefix and a SecretStr, and add .env.example. 3. Split the routes into a books router and a health router and include the first under /api/v1. 4. Add the four handlers and the request id middleware, and let the crash handler set the header. 5. Write create_app() and a lifespan dependency that opens the engine. 6. Start it with uv run fastapi dev app/main.py. Send a bad body and a request to a path that does not exist, and check that both answers have the same fields. 7. Stop it with Ctrl+C and watch the engine close. 8. Break the database address in .env and start again. The app must refuse to start.</p>')),
    kw=['setup', 'install', 'uv', 'Python 3.14', 'PostgreSQL 16', 'Redis', 'WSL', 'fastapi dev', 'fastapi run', 'lab'])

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

K.lesson('leetcode', 'LeetCode practice', leet('<p>Problems that use the ideas of this chapter: reading a path word by word, checking a request against a budget, prefixes that add up like nested routers, a router with a memory limit and a duplicate check, and work done once up front like cached settings.</p>'), kw=['LeetCode', 'trie', 'prefix sums', 'queue', 'bisect', 'hashing', 'design'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'One file is fine for one person and one environment. After that, settings, errors and shared resources each need one home.',
    'An APIRouter groups endpoints and gives them a prefix, tags and checks. include_router joins the prefixes. A check on the router also covers endpoints that are written later.',
    'create_app() builds a fresh app on each call, which is what tests need. Nothing important should happen when a file is imported.',
    'pydantic-settings searches arguments, environment, .env and defaults, stops at the first value and checks it. A wrong or missing value stops the start.',
    'A lifespan dependency opens a resource once and closes it at the end. Liveness asks nothing of the database, readiness does.',
    'Four exception handlers make one problem+json shape. The middleware added last runs first, and the handler for crashes runs outside all of them.',
    'The login check is one function with short names for its uses. The owner of a row is checked in the query.'],
    'Next: chapter 1.2, SQLAlchemy 2.1 and Alembic on PostgreSQL.'),
    ladder=ladder(
        '<p>Split one main.py into routers, include them with prefixes, and read settings from a .env file.</p>',
        '<p>Build the app in create_app(), open the engine in a lifespan dependency, return one error shape, and put the login check on routers.</p>',
        '<p>Work out pool sizes from the number of processes, separate liveness from readiness, set body and form limits, and give every log line the request id.</p>',
        '<p>Explain the order of every layer in the ASGI stack, keep the OpenAPI document as a contract that is compared in the build, and test that each operation without a token is refused.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: merge settings in the right order, build an RFC 9457 problem answer, and write a router that joins prefixes and dependencies like include_router.')),
    kw=['summary', 'recap'])

K.quiz('e', 'An APIRouter with prefix="/books" is included in a router with prefix="/api/v1". What is the full path of its route "/{book_id}"?', ['/api/v1/books/{book_id}', '/books/{book_id}', '/api/v1/{book_id}', '/{book_id}/api/v1/books'], 0, 'Read from the outside to the inside.', 'Each layer adds its prefix in front of what is inside it. /books/{book_id} is tempting because that is what the router file shows, but nothing is reachable there.')
K.quiz('e', 'Why does a project build the app in a function create_app() instead of at the top of main.py?', ['A function can be called again, so every test gets its own fresh app', 'Uvicorn only accepts functions', 'It makes requests faster', 'FastAPI objects cannot be created at the top of a file'], 0, 'Think about two tests in one run.', 'Code at the top of a file runs once for each process, and changes made by one test stay for the next. Speed is the same, and Uvicorn accepts a plain app object.')
K.quiz('e', 'The environment has BOOKSHOP_DEBUG=false and the .env file has BOOKSHOP_DEBUG=true. What is settings.debug?', ['False', 'True', 'The text "false"', 'An error, because the two disagree'], 0, 'Which place is asked first?', 'The environment comes before the .env file, and the search stops there. The text is converted to a real bool because the field has that type.')
K.quiz('e', 'What does SecretStr do?', ['It prints as stars and gives the value only through get_secret_value()', 'It encrypts the value in memory', 'It stores the value in a vault', 'It deletes the value after the first read'], 0, 'It protects from a careless print.', 'It hides the value and does not encrypt it. Anyone who can run code in the process can read it.')
K.quiz('m', 'The database is away for 5 seconds. Which check should fail?', ['Readiness only', 'Liveness only', 'Both', 'Neither'], 0, 'One of them leads to a restart.', 'Readiness stops new traffic until the database is back. A failing liveness check would restart healthy processes, which does not repair a database.')
K.quiz('m', 'middleware A is added first with @app.middleware, then middleware B. In which order do they see a request?', ['B, then A', 'A, then B', 'Both at the same time', 'Only B runs'], 0, 'Each new one is an envelope around what is there.', 'The program printed request_id in before timing in, although timing was added first. On the way out the order is reversed.')
K.quiz('m', 'Why did the 500 answer have no X-Request-ID header, although the middleware sets it?', ['The exception passed through the middleware, and a layer outside it wrote the answer', 'Headers are not allowed on a 500', 'The random id was empty', 'The middleware does not run for POST'], 0, 'What does call_next return when the endpoint crashes?', 'It returns nothing, the exception goes through. ServerErrorMiddleware, the outermost layer, calls the handler. So the handler must set the header.')
K.quiz('m', 'A client wants to show a special page when a book is out of stock. Which field of the problem answer should it compare?', ['type', 'title', 'detail', 'instance'], 0, 'Which one is made for programs?', 'The type is a stable name for the kind of problem. Title and detail are texts for people and may be reworded or translated.')
K.quiz('h', 'You set max_body_size on the app and a client sends a body that is too large, with an honest Content-Length header. What does it get?', ['413 with the plain text Content Too Large', '422 with a list of wrong fields', '413 in your problem+json format', '400 after the endpoint has run'], 0, 'The limiter stands outside your handlers.', 'The limiter is outside your middleware and handlers and writes its own short answer. The problem format is tempting, because all the other errors have it.')
K.quiz('h', 'After an upgrade, code that loops over app.routes no longer finds the endpoints of included routers. What should it read?', ['app.openapi()["paths"]', 'app.router.routes[0]', 'app.state.routes', 'Nothing can be done, stay on the old version'], 0, 'Use the public description.', 'Since 0.137.0 the app keeps included routers as whole objects. The release notes call router.routes an internal detail. The OpenAPI document lists every path.')
K.quiz('h', 'Ann has the scope books:write. She sends PATCH /books/7, and book 7 belongs to Ben. What stops her?', ['Only a check of the owner, best inside the query', 'The scope check', 'The signature of the token', 'Pydantic'], 0, 'A scope names a kind of action, not a row.', 'Her token is valid and the scope fits, so every guard lets her pass. The query needs the owner in its WHERE, and no row means 404.')
K.quiz('x', '3 machines run 4 processes each with pool_size=10 and max_overflow=10, against a PostgreSQL with max_connections=100. What happens on a busy day, and what is a sound fix?', ['Up to 240 connections are requested, so new ones are refused. Make the pools smaller or put a connection pooler such as PgBouncer in between', 'Nothing, because the processes share one pool', 'Requests wait, but no connection is refused', 'PostgreSQL raises its limit by itself'], 0, '3 &times; 4 &times; 20.', 'Pools belong to a process and do not know of each other. Each one waits politely only at its own limit, and the database refuses the rest with an error.')

K.calc('e', 'A request spends 2 ms in middleware, 3 ms in dependencies, 20 ms in the endpoint and 1 ms writing JSON. How many ms in total?', '26', 'Add the layers.', ['2 + 3 = 5.', '5 + 20 = 25.', '25 + 1.', eq('26 ms')], check=2 + 3 + 20 + 1)
K.calc('e', 'Of that 26 ms request, what percent is middleware? Round to 1 place.', '7.7', '2 / 26 &times; 100.', ['2 / 26 = 0.0769.', 'Times 100.', eq('&asymp; 7.7 %')], check=round(2 / 26 * 100, 1), tol=0.05)
K.calc('e', 'How many bytes is a 1 MB max_body_size, using 1 MB = 1024 &times; 1024 bytes?', '1048576', '1024<sup>2</sup>.', ['1024 &times; 1024.', '= 1,048,576.', eq('1,048,576 bytes')], check=1024 * 1024)
K.calc('m', '200 requests a second each hold a database connection for 0.02 s. How many connections are busy on average?', '4', "Little's law.", ['busy = rate &times; time.', '200 &times; 0.02.', eq('4 connections')], check=200 * 0.02)
K.calc('m', '2 pods &times; 4 workers, each pool_size 5 and max_overflow 5. Most connections opened?', '80', 'processes &times; (size + overflow).', ['2 &times; 4 = 8 processes.', '5 + 5 = 10 per process.', '8 &times; 10.', eq('80')], check=2 * 4 * (5 + 5))
K.calc('m', 'The client times out after 3 s and the endpoint calls 3 services in a row. With equal timeouts and 0.3 s kept for the rest of the request, how many seconds per call at most?', '0.9', '(3 &minus; 0.3) / 3.', ['3 &minus; 0.3 = 2.7 s for the calls.', '2.7 / 3.', eq('0.9 s each')], check=(3 - 0.3) / 3, tol=0.001)
K.calc('m', 'A routers tree: /api, then /v1, then /books, then /{book_id}. How many characters long is the full path "/api/v1/books/{book_id}"?', '23', 'Count each part.', ['/api = 4, /v1 = 3, /books = 6.', '/{book_id} = 10.', '4 + 3 + 6 + 10.', eq('23')], check=len('/api/v1/books/{book_id}'))
K.calc('h', 'PostgreSQL has max_connections = 100 with 3 reserved. Each process opens at most 12 connections. How many processes fit?', '8', 'Round down 97 / 12.', ['100 &minus; 3 = 97.', '97 / 12 = 8.08.', 'Round down, a part process cannot connect.', eq('8 processes')], check=97 // 12)
K.calc('h', 'A readiness check runs every 10 s on each of 24 processes. How many SELECT 1 queries does the database get per minute?', '144', '24 &times; 6.', ['Every 10 s is 6 times a minute.', '24 &times; 6.', eq('144 a minute')], check=24 * 6)
K.calc('x', '8 processes each keep a pool of 5 idle connections, and in this exercise each idle connection uses 10 MB of server memory. How many MB do the idle connections use?', '400', '8 &times; 5 &times; 10.', ['8 &times; 5 = 40 connections.', '40 &times; 10 MB.', eq('400 MB')], check=8 * 5 * 10)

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

spread(K, 11)

K.must('Layout', 'create_app() in app/main.py joins the parts and holds no endpoints. One router per area. Pydantic schemas apart from database models. Services do not know HTTP. Nothing imports from main.')
K.must('Routers', 'APIRouter(prefix="/books", tags=["books"], dependencies=[Depends(check)]). Prefixes join from the outside in. Router dependencies are checks, their values are dropped. max_body_size (since 0.164.0) works on the app, a router or a route.')
K.must('Settings', 'class Settings(BaseSettings) with env_prefix and env_nested_delimiter. Arguments, environment, .env, defaults: the first value wins and is then checked. No default for what the app cannot run without. Share it with an lru_cache function and Depends.')
K.must('Lifespan and health', 'Depends(open_engine, scope="lifespan") since FastAPI 0.166.0: open, yield, close. Liveness is trivial, readiness asks the database. SIGTERM: finish requests, then close. Set a shutdown time limit below that of the platform.')
K.must('Errors', 'RFC 9457: type, title, status, detail, instance, sent as application/problem+json. Handlers for AppError, RequestValidationError, the Starlette HTTPException and Exception. The crash handler runs outside your middleware, so it sets the request id header itself.')
K.must('Auth wiring', 'One current_user function. CurrentUser and Writer as Annotated names. Scopes on routers with dependencies=[Security(...)]. 401: who are you. 403: you may not. The owner check goes into the query. Tests: app.dependency_overrides[current_user].')

T = K.topic(
    slug='py-fastapi-project', topic='py-fastapi-project',
    step=(1, 'A FastAPI service with a real database', 'py-p1', 'Turn FastAPI into a service that a team can run: a project layout with settings, lifespan, one error shape and a login wired once, then SQLAlchemy 2.1 and Alembic on PostgreSQL, tests on a real database, and background work.', 'Advanced'),
    title='A real FastAPI project: layout, settings, lifespan, errors and auth', short='A real FastAPI project', badge='1.1', minutes=130,
    lead='Grow a FastAPI app from one file into a project that a team can run. You split it into routers and an app factory, check settings before the first request, open the database once, give every error the same shape, and wire the login in one place.',
    desc='A FastAPI project layout with create_app, APIRouter prefixes and router dependencies, request body limits, pydantic-settings with .env files and SecretStr, lifespan dependencies with a real PostgreSQL engine, liveness and readiness checks, a real Uvicorn server stopped with SIGTERM, RFC 9457 problem details from exception handlers, middleware order and request ids, and a login wired once, with setup for Windows, macOS and Linux.',
    summary='Routers and create_app, checked settings, lifespan dependencies and health checks, RFC 9457 errors, middleware order, auth wired once.',
    keywords=['FastAPI project', 'APIRouter', 'create_app', 'pydantic-settings', 'lifespan', 'health check', 'RFC 9457', 'problem details', 'middleware', 'max_body_size'],
    recap='<p>A project gives every part one home: routers for areas, checked settings, a lifespan for shared resources, one error shape, and one login check, all joined by a factory that tests can call.</p>',
    added='2026-12-25', leet=leet_items())
