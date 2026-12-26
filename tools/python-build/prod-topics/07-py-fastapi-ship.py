# Production web backends 2.3: serving, packing and replacing a FastAPI app. Checked against the uvicorn 0.58.0
# release notes and settings page, the FastAPI 0.168.4 docs (Server Workers, FastAPI in Containers, Behind a Proxy), the uv
# guide for Docker, the Docker reference (CMD, docker stop), the Kubernetes docs (Pod Lifecycle), the SEC press
# release 2013-222 and real runs. The Dockerfile is shown and was not built, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, local, run, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-fastapi-ship')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('ship_block', 'ship_workers', 'ship_signal', 'ship_proxy', 'ship_rolling', 'ship_limits'):
    K.code(key, SRC(key), long=True)

K.lesson('block', 'One blocking line stops everybody', fill('''
[[src]]
<p>A cook has ten pots on the stove. He puts water on, turns to the next pot, and comes back when something boils. Ten dishes are ready in the time of one. Then a guest asks him for the exact minute at which the milk boils, and he stands in front of the milk and stares. Nine pots boil over behind his back.</p>
<p>The event loop in your server is such a cook. It is one thread. It starts a request, and when the request waits for the database, it turns to the next one. This works as long as every wait is announced with <code>await</code>. A line that waits without announcing it holds the cook in place, and we say that it <b>blocks</b>.</p>
<p>The cook would hear the hissing and turn around. The loop hears nothing. While it stands inside your line it cannot even notice that others are waiting, so no timeout fires and no warning appears in the log.</p>
<h3>Why it stays hidden</h3>
<p>On your laptop you send one request at a time. It takes 200 ms with a blocking call and 200 ms with a waiting one. All tests are green. In production ten people come at once, and the tenth waits two seconds. He tells you that the site is slow, and the measurement of the database says that every query was quick. Both are right.</p>
<p>Such lines look innocent. <code>requests.get</code>, <code>time.sleep</code>, a database driver without async, <code>boto3</code>, reading a large file, hashing a password, building a PDF. The first ones wait for something outside. The last ones compute, and that blocks as well, since the loop needs the thread that is busy.</p>
<h3>Two ways to write it right</h3>
<p>The first is a library that knows <code>await</code>, such as httpx or asyncpg. Then all requests wait at the same time and cost almost nothing while they do.</p>
<p>The second is to write <code>def</code> in place of <code>async def</code>. FastAPI sees the difference and runs a plain function in a <b>thread pool</b>, a group of threads that stand ready. The loop hands the work over and is free again. The pool has 40 threads, and all plain endpoints and plain dependencies share them.</p>
<p>The program starts a real server and sends ten requests at once to three endpoints. All of them need 0.2 seconds for their work. In the middle of each round somebody asks for <code>/healthz</code>, which does nothing at all.</p>
[[prog]]
[[notes]]
<p>Ten blocking requests took 2.0 seconds, one after the other. The harmless health check waited the whole time with them. The same line in a plain <code>def</code> was done after 0.2 seconds, and so was the version with await. For ten requests the two are equal.</p>
<p>With a hundred they are not. The version with await still needs 0.2 seconds. The threads needed 0.7. There are 40 of them, so they take 40 requests, then 40 more, then the last 20. Three rounds of 0.2 seconds are 0.6, and the rest is the work of handing them over. The health check was quick in all these cases, since the loop was free.</p>
<h3>Play with the pots</h3>
[[viz]]
<p>With the blocking way every request you add makes all later ones slower, and the health check is always last. With threads the time grows in steps of the pool. With await it does not grow at all, until the partner on the other side has had enough.</p>
<h3>What a platform does with a silent server</h3>
<p>The health check is more than an example. A platform such as Kubernetes calls an address in your app every few seconds. If the answer is too late several times, it believes that the process is dead and restarts it. So one blocking line can lead to a restart of a healthy process, all running requests are lost, and the load moves on to the other copies, which now block even more. From the outside it looks as if the servers fell one after the other for no reason.</p>
<h3>How to find such a line</h3>
<p>Python helps you. If the variable <code>PYTHONASYNCIODEBUG=1</code> is set, the loop measures each step and writes a warning when one takes longer than 0.1 seconds. In the last lines of the output it complained about the blocking request and said nothing about the waiting one. Do this on your laptop and in the test environment. In production it is too slow.</p>
<p>In production you measure the delay of the loop itself. A small task sleeps for 100 ms again and again and notes how much too late it woke up. If it is 300 ms late, somebody was blocking. Put this number into a histogram as in chapter 2.2, and you see the problem before a user does.</p>
<h3>When you compute</h3>
<p>Threads help with waiting. They do little for heavy computing in pure Python, because in the usual build of Python only one thread at a time runs Python code. The threads take turns, and the loop gets its turn late. For work that computes for more than some 50 ms there are two better places: a queue with its own workers, as in chapter 1.4, or a <code>ProcessPoolExecutor</code>. More server processes help too, and that is the next lesson.</p>
<p>Some computing gives the lock back while it runs. Hashing a password with argon2 in C code does, and so do many operations in NumPy. For these a plain <code>def</code> is fine.</p>
<h3>Which way for which endpoint</h3>
<p>If everything that an endpoint calls can be awaited, write <code>async def</code>. If one single call in it blocks, write <code>def</code>, or keep <code>async def</code> and wrap only this call with <code>await run_in_threadpool(f, x)</code> from <code>fastapi.concurrency</code>. If you are not sure, take <code>def</code>. It is never badly wrong, while a mistake in the other direction stops the whole process.</p>
<p>Many people believe that <code>async</code> in front of a function makes it fast. It makes nothing fast. It is a promise to the loop that you will not hold it up, and nobody checks whether you keep it.</p>
<p>Await what can be awaited, give the rest to a thread, and watch how late the loop wakes up.</p>
''', src=src('FastAPI 0.168.4 documentation (Concurrency and async, Server Workers, FastAPI in Containers, Behind a Proxy), the release notes and settings page of uvicorn 0.58.0, the uv guide for Docker, the reference of Docker and the Kubernetes documentation about the life of a pod. How the event loop works inside is in an earlier chapter of this subject. The System Design subject has a chapter about deploying without downtime. You can read it, but you do not need it here.'),
    prog=server('ship_block', 'It starts a real uvicorn and measures from a second process.', needs=('http',)),
    notes=lines(SRC('ship_block'), [
        ('time.sleep(0.2)                       #', 'Stands for any library that does not know await. The loop is held for the whole time.'),
        ('def def_blocking():', 'Without async. FastAPI gives it to the thread pool.'),
        ('await asyncio.sleep(0.2)', 'The same waiting time, and the loop is free in between.'),
        ('"PYTHONASYNCIODEBUG": debug', 'Switches the debug mode of asyncio on or off for the server.'),
        ('health = asyncio.create_task(timed("/healthz", 0.05))', 'Somebody asks for something tiny 50 ms after the others.')]),
    viz=viz('pyloopblock')),
    kw=['event loop', 'blocking', 'async def', 'def', 'thread pool', 'run_in_threadpool', 'PYTHONASYNCIODEBUG', 'health check', 'ProcessPoolExecutor', 'GIL', 'loop delay'])

K.lesson('workers', 'More than one process', fill('''
<p>A bakery has one shop assistant, and the queue reaches the street. The owner hires three more. Now four people are served at once. But each has her own till, and in the evening somebody has to add up four amounts. A customer who says "the same as yesterday, please" gets a blank look, because he spoke to a different assistant yesterday.</p>
<p>A single Python process uses about one processor core for Python code. A machine with four cores and one process leaves three of them idle. So you start several processes that share the same port. In uvicorn they are called <b>workers</b>, and <code>--workers 4</code> starts four of them plus a small parent, the <b>supervisor</b>. It serves no requests. It watches the others and replaces one that dies.</p>
<p>The assistants can call to each other across the shop. Workers cannot. They are separate processes with separate memory, and nothing you store in a variable is seen by the others.</p>
<h3>Four promises, measured</h3>
<p>The program starts the same app with one worker and with four. It sends work that computes and work that only waits. Then it counts visits in a global variable, kills a worker, and replaces all workers while requests come in. Think about which of the two kinds of work will gain from four workers.</p>
[[prog]]
[[notes]]
<p>Start with the last lines. Computing became clearly faster with four workers. Waiting did not, since one loop can wait for two hundred things as well as for fifty. If your service spends its time waiting for a database, more workers change little, and the database is where you should look.</p>
<p>Now the first line. Forty visits were counted, and nobody was told a number near 40. Each worker has its own <code>visits</code>. The same is true for a cache in a dict, for a limit of requests per user, and for a list of open WebSockets as in chapter 2.1. With one worker such code passes every test. What all should know belongs in Redis or into the database.</p>
<p>The third line shows the supervisor. One worker was killed with SIGKILL, as the system does when memory runs out. Two seconds later there were four again, and one of them was new. Its running requests were lost, but the service was not.</p>
<h3>The load is not shared equally</h3>
<p>The second line surprises many people. With 300 requests the busiest worker got more than its quarter. In our runs it was often more than half. No one hands out the requests. All workers listen at the same door, and whoever is awake first takes the next connection. A connection that stays open then belongs to this worker for all its requests.</p>
<p>For many short requests this does no harm. With a few long ones it can happen that two of them meet in the same worker while another one is idle. A proper load balancer in front of separate containers can count and choose. This is one of the reasons why many teams run one process per container.</p>
<h3>How many</h3>
<p>For computing, about as many as you have cores. More than that only take turns. For waiting, one or two are enough. Memory and database connections set the upper limit, and people forget the second one.</p>
<p>Every worker loads the whole app. 200 MB each is common, and with a model in memory it can be 2 GB each. And every worker has its own connection pool. SQLAlchemy allows 5 connections plus 10 extra by default. Four containers with four workers can therefore open 240 connections, and a PostgreSQL without changes allows 100. Set your own numbers here.</p>
[[viz]]
<p>The step most people forget is the last one. During a deploy the old and the new copies run side by side for a while, each with its pools. A setup that uses 80 of 100 connections on a normal day fails in just this minute, with the message that there are too many clients.</p>
<h3>Several workers in one container or several containers</h3>
<p>If a platform such as Kubernetes starts your containers, let it do the counting. Start one uvicorn per container without <code>--workers</code> and ask for more containers. The platform sees each one, restarts it alone, and measures its memory. The FastAPI documentation gives the same advice.</p>
<p>If you have a single server with Docker Compose or no container at all, nobody else does this job, and <code>--workers</code> is the right tool. A useful exception is a large model that takes minutes to load, where you look for ways to share memory.</p>
<h3>Things the supervisor does for you</h3>
<p>Since uvicorn 0.51 the signal SIGHUP replaces the workers one at a time, and the new one is up before the old one goes. In the program 1,000 requests came in during such a change. At most a handful failed, and in most of our runs none did. The new workers read your files again, so you can deploy this way on a single server. The settings of the parent process stay as they were.</p>
<p>If the app cannot start at all, for example because a setting is missing, uvicorn ends with the exit code 3. The supervisor understands this code and stops as well. Before version 0.50 it could start a broken worker again and again for ever.</p>
<p>Memory that slowly grows is common in long running processes. <code>--limit-max-requests 10000</code> ends a worker after so many requests, and the supervisor starts a fresh one. Add <code>--limit-max-requests-jitter 1000</code>, a random extra, or all workers will retire at the same moment. It is a bandage. Look for the leak as well.</p>
<p>Older guides start uvicorn under gunicorn with the class <code>uvicorn.workers.UvicornWorker</code>. That module is deprecated since uvicorn 0.30, because uvicorn has had a supervisor of its own since then. A new project does not need gunicorn for FastAPI.</p>
<p>It is a common belief that more workers are always safer. Each one costs memory, connections and a share of the caches. A service with 32 workers on 4 cores is slower than one with 4, and it brings the database down with it.</p>
<p>Take one worker per core for computing, few for waiting, keep no state in memory, and work out the connections for the minute of the deploy.</p>
''', prog=server('ship_workers', 'It starts uvicorn four times and needs signals, so on Windows run it inside WSL. Exact times differ from machine to machine, therefore it only prints what stays true.', needs=('http',)),
    notes=lines(SRC('ship_workers'), [
        ('visits = 0', 'Exists once in every process.'),
        ('limits=httpx.Limits(max_keepalive_connections=0)', 'A new connection for each request. With open connections a client would always meet the same worker.'),
        ('os.kill(min(before), signal.SIGKILL)', 'Kills one worker without a warning.'),
        ('server.send_signal(signal.SIGHUP)', 'Goes to the parent, which then replaces all workers one after the other.'),
        ('broken = start(app="main:typo")', 'An app that does not exist. It stands for every failure at the start.')]),
    viz=viz('pyworkersize')),
    kw=['worker', '--workers', 'supervisor', 'process', 'SIGHUP', 'connection pool', 'max_connections', 'memory', 'exit code 3', '--limit-max-requests', 'jitter', 'gunicorn', 'load balancer'])

K.lesson('container', 'A container that stops when it is asked', fill('''
<p>You lend a friend your tent. If you give him only the cloth, he will stand in a field without poles. So you pack a bag with everything: cloth, poles, pegs and a hammer. He opens it anywhere and it works. You do not pack your whole cellar, although the tent lived there.</p>
<p>A <b>container image</b> is such a bag for a program. It holds the Python version, the packages with exact versions, and your code. A <b>container</b> is a running copy of it. The recipe is a text file called <code>Dockerfile</code>. The server needs no Python any more, and what ran in the test runs in production, byte for byte.</p>
<p>A tent can be put up in the wrong way and still stands. A container that is started in the wrong way also seems to work. The fault only shows when it should stop, and we will measure that below.</p>
<h3>The recipe</h3>
<p>This file is for the project from chapter 1.1. It was not built on the machine that made these pages, since it has no Docker. The pieces come from the guides of uv and FastAPI.</p>
[[docker]]
<p>There are two parts, each starting with <code>FROM</code>. The first has the tool uv and builds the environment. The second takes the finished environment and the code, and leaves uv and its cache behind. This is called a <b>multi-stage build</b>. The image becomes smaller, and a tool that is not there cannot be misused by an attacker.</p>
<h3>Why the order of the lines matters</h3>
<p>Docker stores the result of every line as a <b>layer</b> and uses it again if nothing changed before it. The dependencies change once a week, your code twenty times a day. So the list of packages is copied first and installed, and the code comes after it. A change in the code then builds in seconds. If you copy everything first, each comma that you change installs all packages again.</p>
<p><code>--locked</code> tells uv to use exactly the versions of <code>uv.lock</code> and to stop if the file does not fit the project. Without a lock file two builds of the same code can give two different programs.</p>
<h3>Not as root</h3>
<p>Without the line <code>USER</code> the program runs as root inside the container. The walls of a container are thinner than those of a virtual machine. If an attacker finds a hole in your app, root makes his next step easier. A separate user without rights costs two lines.</p>
<p>Secrets have no place in the image. Everyone who can load the image can read every layer, also a file that a later line deletes. Pass passwords when the container starts, as environment variables or as mounted files. A file <code>.dockerignore</code> with <code>.env</code>, <code>.git</code> and <code>.venv</code> keeps them from slipping in by accident.</p>
<h3>Who hears the stop signal</h3>
<p>When a platform wants to stop a container, it sends the signal <b>SIGTERM</b> to the process with number 1 in it. This means: finish what you are doing and go. Then it waits, Docker for 10 seconds and Kubernetes for 30 by default. Whoever is still there gets SIGKILL, which cannot be caught.</p>
<p>So everything depends on who is number 1. If you write <code>CMD ["uvicorn", "app.main:app"]</code>, with brackets, it is uvicorn. If you write <code>CMD uvicorn app.main:app</code>, Docker starts a shell and the shell starts uvicorn. A start script does the same. The program plays both cases with a real shell. A request of one second is running when the signal comes.</p>
[[prog]]
[[notes]]
<p>In both cases the running request was finished. The difference is what came after. In the first case only the shell was told. The server was still there one second later and knew nothing. In a container it would go on taking new requests until SIGKILL cuts them all off. It also printed nothing, so the code after <code>yield</code> in the lifespan never ran. With <code>exec</code> the shell replaces itself by uvicorn, the signal arrives, the server finishes, and the pool is closed.</p>
<h3>Play with the patience</h3>
[[viz]]
<p>With the shell in between, the full waiting time was lost on every stop, and at the end the requests were still cut. If your containers always take exactly 10 or 30 seconds to stop, this is nearly always the reason.</p>
<p>The third example shows the other limit. A request that takes longer than the platform waits is cut off even if everything is right. Exports of ten minutes do not belong in a request, but into a job that can be repeated, as in chapter 1.4. For open streams set <code>--timeout-graceful-shutdown 20</code>. After 20 seconds uvicorn ends what is left by itself, and there is still time to close the pool.</p>
<h3>Check it before you ship</h3>
<p>Two addresses are useful for the platform. <code>/livez</code> says that the process is alive and asks nobody else. <code>/readyz</code> says that it can serve, so it may do a quick <code>SELECT 1</code>. Do not mix them up. If the first one asks the database, a short pause of the database makes the platform restart all your healthy containers at once.</p>
<p>Build the image once in the pipeline, give it the hash of the commit as its tag, test it, and bring this very image to production. If you build again for production, you have tested something else. The tag <code>latest</code> tells nobody what is running.</p>
<h3>What the layers look like in numbers</h3>
<p>Say that installing the packages takes 40 seconds and copying the code takes one. With the list first, a change in the code uses the stored layer of the packages, and the build takes about a second plus the time to pack. With everything copied at once, the same change makes the first copied layer new, and every layer after it as well, so each build costs the 40 seconds. At twenty builds a day that is more than 13 minutes of waiting for each developer, caused by the order of two lines.</p>
<p>It matters for the servers too. A server that already has yesterday's image downloads only the layers that changed. If this is the thin layer with your code, a new version arrives in a moment. If it is the layer with all packages, every deploy moves hundreds of megabytes to every machine.</p>
<h3>When you need no container</h3>
<p>For one app on one server, uv, a lock file and a systemd service are enough. systemd restarts it, collects its log and sends SIGTERM to the right process. Containers pay off when several machines or several people are involved.</p>
<p>A frequent mistake is to believe that a container makes a program safe or scalable. It makes it repeatable. That is worth a lot, and everything else is still your work.</p>
<p>Pack only what is needed, pin the versions, run as a normal user, and make sure that your server is the one that hears the signal.</p>
''', docker=show('Dockerfile', '''FROM python:3.14-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
ENV UV_PYTHON_DOWNLOADS=0 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project

FROM python:3.14-slim
RUN useradd --system --uid 10001 app
WORKDIR /srv
COPY --from=build /srv/.venv .venv
COPY app ./app
ENV PATH=/srv/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]''', {
        2: 'Takes one program out of the image of uv, with a fixed version.',
        3: 'Use the Python of the image, compile the files now, copy instead of linking out of the cache.',
        5: 'Only the two lists. As long as they do not change, the next line comes from the cache.',
        9: 'A user without a password and without rights.',
        13: 'Without a buffer the log lines appear at once.',
        16: 'With brackets, so uvicorn is process 1. The host 0.0.0.0 is needed, because 127.0.0.1 is only reachable inside the container.'}, lang='shell'),
    prog=server('ship_signal', 'It needs a shell and signals, so on Windows run it inside WSL.', needs=('http',)),
    notes=lines(SRC('ship_signal'), [
        ('print("lifespan: pool closed", flush=True)', 'What you would do here in real life: close the pool, send the last spans.'),
        ('["sh", "-c", script]', 'The shell stands for process number 1 of a container.'),
        ('process.send_signal(signal.SIGTERM)', 'Only this one process gets it, just as in a container.'),
        ('os.killpg(process.pid, signal.SIGKILL)', 'The hard end that the platform would bring later.'),
        ('f"exec {UVICORN}"', 'One word of difference. The shell becomes uvicorn.')]),
    viz=viz('pystopsignal')),
    kw=['Docker', 'Dockerfile', 'image', 'multi-stage build', 'layer', 'uv sync --locked', 'non-root', 'SIGTERM', 'SIGKILL', 'PID 1', 'exec', 'CMD', 'readiness', 'liveness', '--timeout-graceful-shutdown'])

K.lesson('proxy', 'Behind a proxy: who is really calling', fill('''
<p>In a large office the porter takes all letters. He writes the sender on a yellow note and sticks it on the envelope. For you, upstairs, every letter comes from the porter, so you read the note. This works while only the porter has yellow notes. One day a visitor brings his own pad, writes "from the director" on a note, and walks past the desk.</p>
<p>Your app is upstairs. Between it and the browser stands a <b>reverse proxy</b>, for example nginx, Caddy, Traefik or the load balancer of a cloud. It handles HTTPS, hides your servers, spreads the load and holds slow clients. uvicorn itself should not be open to the internet.</p>
<p>The proxy makes a new connection to your app. So your app sees the address of the proxy as the client, and it sees plain HTTP although the browser used HTTPS. A porter would tell you if a note looked false. Your app believes every note, unless you tell it whom to trust.</p>
<h3>What goes wrong without the note</h3>
<p>If each client looks like 10.0.0.5, a limit of 100 requests per minute and address locks out all your users together. The log is useless in a dispute. And links that the app builds begin with <code>http://</code>. A redirect sends the browser from HTTPS back to HTTP, the proxy redirects to HTTPS, and the user sees "too many redirects".</p>
<h3>The yellow notes</h3>
<p>The proxy adds headers. <code>X-Forwarded-For</code> has the address of the client. If several proxies stand in a row, each adds the address that it saw at the end of the list. <code>X-Forwarded-Proto</code> has the scheme, http or https. uvicorn reads both and corrects the request, but only if the connection comes from an address that it trusts. By default that is only the own machine. The option <code>--forwarded-allow-ips</code> changes it.</p>
<p>The program plays the proxy and uses three settings. It sends an honest request, and one from a client who has already written a false address into the header before the proxy added the true one. The true address is 203.0.113.9.</p>
[[prog]]
[[notes]]
<p>In the first case uvicorn does not trust the sender of the headers and ignores them. Every client is 127.0.0.1, and the links begin with http. This is what you see when you put the app into a container and forget the option, because the proxy then comes from a different address.</p>
<p>In the second case all is right. The liar gains nothing. uvicorn reads the list from the end, skips the addresses that it trusts, and takes the first one that it does not know. This is the one that your own proxy wrote.</p>
<p>In the third case the setting is a star, meaning everybody. The honest client is fine, so all tests pass. The liar is now 10.0.0.1. When all addresses are trusted, the first one in the list wins, and that is the one written by the client. He can invent a new address for each request, and your limit per address no longer exists. If you let certain addresses into an admin page, he picks one of these.</p>
<h3>Read one list by hand</h3>
<p>Take a longer case and follow it with a finger. A visitor sits at 203.0.113.9. He writes <code>X-Forwarded-For: 10.0.0.1</code> himself. His request first meets the load balancer of the cloud at 10.0.0.20. It adds the address it saw, so the list is now "10.0.0.1, 203.0.113.9". The balancer passes it to your nginx at 10.0.0.5. nginx adds the address that it saw, which is the balancer, and the list becomes "10.0.0.1, 203.0.113.9, 10.0.0.20". Then nginx connects to uvicorn.</p>
<p>You have told uvicorn to trust 10.0.0.5 and 10.0.0.20. It first looks at the connection itself. It comes from 10.0.0.5, which is trusted, so the list may be read. It starts at the end. 10.0.0.20 is trusted, so it goes one step to the left. 203.0.113.9 is not trusted, and there it stops. That is the client. The invented 10.0.0.1 is never looked at.</p>
<p>Now forget one of the two proxies in the setting. uvicorn trusts only 10.0.0.5, stops at 10.0.0.20, and every visitor of the site has the address of the balancer. Nothing breaks, no error appears. You only see it in the log, and in the angry mails of users who are locked out by a limit that somebody else has used up.</p>
<p>And trust the whole range 10.0.0.0/8 while your own office uses such addresses too. A colleague who comes from 10.4.4.4 is then taken for a proxy, and uvicorn walks past him to whatever he wrote on his note. So name the network of the proxies as narrowly as you can.</p>
<h3>Which value to use</h3>
[[table]]
<p>The star is right in exactly one situation: nobody except your proxy can reach the port, and the proxy throws away what the client wrote. Many clouds promise the first and do not do the second. Look it up, and test it with one line of curl that sends a false header from outside.</p>
<h3>A prefix in front</h3>
<p>Sometimes the app lives under a path, such as <code>https://shop.example/api</code>, and the proxy cuts <code>/api</code> off before it passes the request on. Then the page <code>/docs</code> looks for its schema at the wrong place. <code>--root-path /api</code> or <code>FastAPI(root_path="/api")</code> tells the app what stands in front of it, and the links are right again.</p>
<h3>Times that must fit together</h3>
<p>A proxy keeps connections to your app open and uses them again. uvicorn closes a connection that has been idle for 5 seconds. If the proxy sends a request in just this moment, it finds a closed door and reports 502. It happens rarely and at random, without any line in your log, because the request never arrived. Let the app wait longer than the proxy, for example <code>--timeout-keep-alive 75</code> behind a proxy that gives up after 60.</p>
<p>The proxy has a limit for the whole answer as well, often 60 seconds. An endpoint that needs longer is cut with 504 while your code goes on working for nobody. And a proxy likes to collect small pieces of an answer, which ruins the streams from chapter 2.1.</p>
<h3>What belongs to whom</h3>
<p>Give the proxy what is the same for all apps: certificates, the change from HTTP to HTTPS, compression, the maximum size of a body, static files. Keep in the app what needs knowledge about users and data: permissions, limits per account, checks of the content.</p>
<p>Many believe that <code>request.client.host</code> is a fact. It is a claim, as good as the chain that brought it to you. Use it for logs and rough limits. Never let it be the only key to a door.</p>
<p>How do you notice that something is wrong here. Count the different client addresses in your access log for an hour. If there is only one, the notes are ignored. If there are addresses that begin with 10 or 192.168, somebody believes a liar or a second proxy is missing in the list.</p>
<p>Trust the addresses of your own proxies and nobody else, and test it once with a lie.</p>
''', prog=server('ship_proxy', 'The program itself plays the proxy. The addresses 203.0.113.9 and 192.0.2.1 are reserved for examples.', needs=('http',)),
    notes=lines(SRC('ship_proxy'), [
        ('str(request.url_for("who"))', 'The app builds a link to itself and needs scheme and host for it.'),
        ('LIAR = {**FROM_PROXY', 'The client wrote 10.0.0.1. The proxy added the true address at the end.'),
        ('"--forwarded-allow-ips", trusted', 'From whom uvicorn accepts the headers.'),
        ('case("trusts everybody (*)", "*")', 'Comfortable, seen in many guides, and dangerous.')]),
    table=table(['Your setup', '--forwarded-allow-ips', 'Why'], [
        ['proxy on the same machine', 'leave it out', 'the default already trusts 127.0.0.1 and ::1'],
        ['proxy in a Docker or cluster network', 'the network, for example 10.0.0.0/8', 'the address of the proxy changes, the network does not'],
        ['two proxies of your own in a row', 'both, separated by a comma', 'otherwise the outer proxy looks like the client'],
        ['the port is open to everybody', 'fix that first', 'whoever comes past the proxy brings his own notes']])),
    kw=['reverse proxy', 'nginx', 'X-Forwarded-For', 'X-Forwarded-Proto', '--forwarded-allow-ips', 'root_path', 'keep-alive', '502', '504', 'client IP', 'HTTPS', 'spoofing'])

K.lesson('rolling', 'Replacing it while people use it', fill('''
<p>A shop moves next door. The careless way is to lock the old door in the morning and unlock the new one when the shelves are filled. The careful way is to fill the new shelves first, open the door, and leave someone at the old counter for a while, because friends still tell each other the old address.</p>
<p>A <b>rolling deploy</b> is the careful move. New copies start next to the old ones. When a new one is ready, an old one leaves, until all are changed. The users notice nothing, at least in theory.</p>
<p>In the shop someone sees a lost customer and waves him over. A load balancer sends a request to a closed port, gets an error, and hands it on to the user. There is no second look, so the order of the steps has to be right.</p>
<h3>The gap nobody mentions</h3>
<p>Two mistakes are possible. The first is easy to see: the old copy stops before the new one is ready. A readiness check solves it. The platform waits until <code>/readyz</code> of the new copy answers before it sends anything there.</p>
<p>The second hides better. When an old copy gets SIGTERM, the load balancer has to be told not to use it any more. In Kubernetes both happen at the same time and independently, and the news has to reach every node. For a moment the balancer sends new requests to a server that has already closed its port. A server that stops <em>quickly</em> makes this worse.</p>
<p>The program does three deploys, with two servers and 50 requests per second. Its balancer learns half a second late that a server has gone. Before you look, guess in which of the three nobody gets an error.</p>
[[prog]]
[[notes]]
<p>All three end with version 2, so each of them would be reported as a success. The first lost requests while the new servers were starting. The second did what most guides say, new one first, and lost requests as well, because the old ones closed their door before the balancer knew. Only the third had 0 failures.</p>
<h3>The lame duck</h3>
<p>The third way uses <code>--timeout-lame-duck 1</code>, an option that uvicorn has since version 0.57 of December 2026. After SIGTERM the server goes on serving for this time. It adds <code>Connection: close</code> to its answers, so clients with an open connection come back through the balancer. Then it closes the port, finishes what is running, and ends. The name comes from politics, for someone who is still in office although the successor has been elected.</p>
<p>Before this option people used a trick, and you will see it in many projects. In Kubernetes a <code>preStop</code> hook sleeps for some seconds before SIGTERM is sent. It has the same effect and works with every program.</p>
[[viz]]
<p>The errors last exactly as long as the balancer is late and the old copy does not wait. How long this should be depends on your platform. 5 to 10 seconds are usual. Add this time to the time of your longest request, and the sum must be below the patience of the platform, or SIGKILL ends the story early.</p>
<h3>Two versions at once</h3>
<p>During the change both versions serve. A user can load a page from the new one and send its form to the old one. Both read the same tables and the same queue. So each version must be able to live with the one before it. For the database you know the steps from chapter 1.2: first add, then use, much later remove. The same is true for messages in the queue and for the fields of your API.</p>
<p>Run the migration once, as a step of its own before the new copies start. If it stands in the start command of the container, four copies start it four times at the same moment.</p>
<h3>When old and new meet by accident</h3>
<p>On 1 August 2012 the trading company Knight Capital brought new code to the router that sends its orders to the exchange. According to the <a href="https://www.sec.gov/news/press-release/2013-222" target="_blank" rel="noopener">American regulator SEC</a> it was deployed incorrectly, and an old, defective function woke up. While it handled 212 small orders of customers, the router sent more than 4 million orders to the market within 45 minutes. The company lost over 460 million dollars. The SEC said that it did not have the controls that would have limited the damage.</p>
<p>Three habits would have helped. Look after each deploy whether every copy runs the version that you mean. Remove old code instead of leaving it asleep. And have a switch that stops everything, which a tired person can find.</p>
<h3>Small steps and a way back</h3>
<p>Tests do not find everything. A <b>canary</b> is one new copy that gets 5 percent of the traffic for ten minutes, while you compare its errors and its p99 with those of the old ones. If it is worse, you take it away, and 95 percent of the users never saw it. You need the version as a label on your metrics for that.</p>
<p>The way back must be as easy as the way forward: start the image from yesterday. It works only if the database still fits yesterday's code. Practise it on a quiet day. While something burns is a bad moment to find out that nobody has the right to do it.</p>
<h3>What it costs</h3>
<p>During a rolling deploy you need room for at least one more copy, in memory and in database connections. It takes minutes rather than seconds. For an internal tool with ten users a break of five seconds at noon is cheaper than all of this, and you can say so.</p>
<p>Many believe that a deploy without errors on the dashboard was without errors. Requests that hit a closed port never reached your app, so your app counts nothing. Look at the numbers of the balancer or send test traffic during a deploy, as the program does.</p>
<p>Start the new one, wait until it is ready, let the old one serve a little longer, and keep the way back open.</p>
''', prog=server('ship_rolling', 'It starts four servers for each way and takes about 25 seconds.', needs=('http',)),
    notes=lines(SRC('ship_rolling'), [
        ('await asyncio.sleep(0.5)                       # open', 'The time at the start. Until it is over, the port is closed.'),
        ('("--timeout-lame-duck", "1")', 'Only in the third way. The default is 0.'),
        ('targets[targets.index(s)] = fresh                # sends', 'The first way: traffic goes to a server that is still starting.'),
        ('await fresh.ready()', 'The readiness check.'),
        ('await asyncio.sleep(0.5)                             # the news', 'The balancer is late. In this half second the old address is still in use.')]),
    viz=viz('pyrollout')),
    kw=['rolling deploy', 'zero downtime', 'readiness', 'load balancer', '--timeout-lame-duck', 'preStop', 'canary', 'rollback', 'Knight Capital', 'Connection: close', 'migration'])

K.lesson('limits', 'Too many guests, and the settings that matter', fill('''
<p>A small restaurant has five tables. On a festival evening a hundred people come. One landlord lets them all in. They stand between the tables, everybody waits for three hours, and most have left before their food is ready. The other one says at the door that he is full. Those people are annoyed for a moment and eat elsewhere, and the guests inside have a good evening.</p>
<p>A server that receives more than it can do has the same choice. If it takes everything, all of them wait, also those who came first. If it refuses a part, the rest is served as always. Refusing on purpose is called <b>load shedding</b>.</p>
<p>A guest who sees the crowd goes home. A browser waits until its timeout, and then the user presses reload. Now there are two requests, and nobody wants the first answer any more. The server still works for it. Overload feeds itself in this way.</p>
<h3>How fast a queue grows</h3>
<p>It is worth doing this once with a pencil. A server can finish 50 requests per second, and 100 arrive. After the first second 50 are done and 50 wait. After the second second another 100 have come and another 50 are done, so 100 wait. After four seconds 200 wait. Whoever arrives now has 200 people in front of him, and at 50 per second his turn comes after 4 seconds. After a minute 3,000 wait, and the newcomer needs a minute.</p>
<p>The server worked at full speed the whole time. It never became slower. All that time is spent standing in line. And when the rush ends, the queue does not vanish. If the load falls to 40 per second, only 10 per second are taken off the queue, and 3,000 waiting requests need five more minutes. People call this "the server has not recovered yet", although it is only working through old requests, most of which nobody waits for any more.</p>
<p>A little below the limit the same thing happens in small. Requests do not come evenly spaced. Three come together, then none for a while. At half load such a small group is gone before the next one comes. At 95 percent there is hardly any free time in which to catch up, so groups pile on top of each other. This is why a service gets slow well before it is full, and why you plan for 60 or 70 percent and not for 100.</p>
<p>So a limit has to be short. A long queue looks generous and helps nobody. A place in it is only worth something if its turn comes before the user has given up.</p>
<h3>With and without a door</h3>
<p>The app in the next program has five places and needs 0.1 seconds for each request, so it can do 50 per second. It receives 100 per second for four seconds. The first server takes everything. The second is started with <code>--limit-concurrency 20</code>.</p>
[[prog]]
<p>Without a limit all 400 requests got an answer, and the slowest waited about 4 seconds. In a real rush that lasts ten minutes the waiting time would grow to minutes. With the limit about half were refused, each within a tenth of a second. The accepted ones were done in less than 0.6 seconds. Both servers did the same amount of useful work. Only the second one did it for people who were still there.</p>
<p>The status is 503, service unavailable. A good client waits a little, with a random part in the pause, and tries again. A load balancer can try another copy. Choose the limit from what you know: with 5 places and 0.1 seconds, 20 requests inside mean at most 0.4 seconds of waiting. Open WebSockets and idle connections count too, so a chat server needs a much larger number.</p>
<h3>The settings on one page</h3>
<p>uvicorn has more than forty options. These are the ones that you should have decided once. All of them can also be set as environment variables, such as <code>UVICORN_WORKERS</code>.</p>
[[table]]
<h3>A start command to begin with</h3>
[[cmd]]
<p>Read the three times together. The server serves 5 seconds more after SIGTERM and then gives running requests up to 20. That is 25, and the platform waits 30. If somebody lowers the last number to 15, the other two are worthless, and nobody will get a warning.</p>
<h3>What changed in 2026</h3>
<p>Guides from last year are still useful, and some lines in them are out of date. Since 0.50 any failure at the start ends with exit code 3. Since 0.51 SIGHUP replaces workers without a gap. Since 0.55 uvicorn needs Python 3.11 or newer, and answers over open connections with several workers no longer lose about 40 ms. Since 0.57 there is the lame duck. A new parser written in Zig, called zttp, is an experiment, and HTTP/2 needs it. Since 0.58 uvicorn takes this parser by itself if the package <code>zttp</code> is installed. So do not install it by accident, or write <code>--http httptools</code> to be sure.</p>
<p>The command <code>fastapi run</code> starts uvicorn for you with sensible values, and knows <code>--workers</code> and <code>--forwarded-allow-ips</code>. For the finer options call uvicorn directly.</p>
<h3>What does not help</h3>
<p>People like to change the event loop or the parser and hope for a miracle. uvloop is installed with <code>uvicorn[standard]</code> and is taken by itself. It makes the empty part of a request faster. If your endpoint waits 30 ms for a query, you win less than one percent. The order that pays off is another one: blocking lines, number of queries, indexes, pool, then workers, then everything else.</p>
<h3>Before the first real user</h3>
<p>Go through this list once, with somebody who asks questions. Every line of it is a lesson of these seven chapters.</p>
[[check]]
<p>Each point can be tested in a few minutes on a quiet day. Kill a worker. Stop the database for ten seconds. Send a false header. Deploy during a load test. What you have tried yourself will not frighten you at night.</p>
<h3>When this is too much</h3>
<p>A platform that runs containers for you, whether it is a large cloud or a small provider, takes over the balancer, the certificates and the rolling change. You still have to answer the same questions, only in its form: how many copies, how much memory, which address is the readiness check, how long it waits before it kills. Now you know what these fields mean.</p>
<p>The widespread belief is that a server should never refuse anybody. A server that never refuses fails everybody at once. Saying no early, to a few, is how it stays up for the rest.</p>
<p>Set a limit for everything that can grow, make the times fit into each other, and try the failure before it happens.</p>
''', prog=server('ship_limits', 'It starts the same app twice and sends 400 requests to each.', needs=('http',)),
    table=table(['Option', 'Default', 'What it is for'], [
        ['--limit-concurrency', 'no limit', 'refuse with 503 above this number of connections or tasks'],
        ['--timeout-graceful-shutdown', 'no limit', 'how long running requests may take after the stop'],
        ['--timeout-lame-duck', '0', 'how long to go on serving after the stop signal'],
        ['--timeout-keep-alive', '5 s', 'how long an idle connection stays open, longer than the proxy'],
        ['--forwarded-allow-ips', '127.0.0.1, ::1', 'whose X-Forwarded headers are believed'],
        ['--limit-max-requests with -jitter', 'no limit', 'fresh workers against growing memory'],
        ['--no-access-log', 'log is on', 'when you write your own line per request']]),
    cmd=show('start command in a container', '''uvicorn app.main:app --host 0.0.0.0 --port 8000 \\
  --no-access-log --limit-concurrency 200 \\
  --timeout-keep-alive 75 --forwarded-allow-ips 10.0.0.0/8 \\
  --timeout-lame-duck 5 --timeout-graceful-shutdown 20''', {2: 'Our own log line from chapter 2.2 replaces the access log. The number 200 is a start, find yours with a load test.', 3: 'The proxy gives up after 60 seconds and comes from this network.', 4: '5 + 20 = 25 seconds, below the 30 seconds of the platform.'}, lang='shell'),
    check=table(['Question', 'Where you learned it'], [
        ['The app refuses to start without its settings', '1.1'],
        ['Migrations run once, before the new version, and fit the old one', '1.2'],
        ['Tests run against the real database in the pipeline', '1.3'],
        ['Work that must not be lost is in a queue and can run twice', '1.4'],
        ['Streams end cleanly when the server stops', '2.1'],
        ['One goal, one alarm, one id through all logs', '2.2'],
        ['Stop signal, readiness, limits and the way back were tried out', '2.3']])),
    kw=['load shedding', 'overload', '503', '--limit-concurrency', 'uvicorn options', 'timeouts', 'uvloop', 'HTTP/2', 'fastapi run', 'checklist', '2026'])

lc(2406, 'Divide Intervals Into Minimum Number of Groups', 'divide-intervals-into-minimum-number-of-groups', 'm', 'How many workers are needed at once', 'Every interval is a request, and two that overlap need two places. The answer is the largest number that run at the same moment, so count up at each start and down after each end.', r"""
def minGroups(intervals):
    events = []
    for a, b in intervals:
        events.append((a, 1))
        events.append((b + 1, -1))
    now = most = 0
    for _, step in sorted(events):
        now += step
        most = max(most, now)
    return most
""", [('minGroups([[5, 10], [6, 8], [1, 5], [2, 3], [1, 10]])', 3), ('minGroups([[1, 3], [5, 6], [8, 10], [11, 13]])', 1)])
lc(2141, 'Maximum Running Time of N Computers', 'maximum-running-time-of-n-computers', 'h', 'How long a fixed number of copies can be kept running', 'Guess a time and check whether the batteries are enough for it. A battery can give at most this time to one computer. Whether it works only changes once, so halve the range.', r"""
def maxRunTime(n, batteries):
    low, high = 0, sum(batteries) // n
    while low < high:
        t = (low + high + 1) // 2
        if sum(min(b, t) for b in batteries) >= n * t:
            low = t
        else:
            high = t - 1
    return low
""", [('maxRunTime(2, [3, 3, 3])', 4), ('maxRunTime(2, [1, 1, 1, 1])', 2)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>The programs of this chapter need only Python. Signals such as SIGHUP exist on Linux and macOS, so on Windows work inside WSL. For the container you need Docker.</p>
[[setup]]
<p>If the last command ends in about a second, your server hears the signal. If it takes ten, a shell is in between.</p>
[[lab]]
[[leet]]
''', setup=setup('Your app in a container', [
        ('Windows', 'wsl --install, restart, then install Docker Desktop and switch on the WSL integration in its settings'),
        ('macOS', 'Install Docker Desktop, or: brew install colima docker, then colima start'),
        ('Linux', 'Install Docker Engine from docs.docker.com for your distribution'),
        ('Keep things out of the image', 'Write .env, .git, .venv and __pycache__ into a file named .dockerignore, one per line'),
        ('Build', 'docker build -t bookshop:dev .'),
        ('Run', 'docker run --rm --name bookshop -p 8000:8000 --env-file .env bookshop:dev'),
        ('Stop it and take the time, in a second terminal', 'time docker stop bookshop')]),
    lab=lab('ship your bookshop', '<p>1. Start your app with PYTHONASYNCIODEBUG=1 and click through it. Repair each line about which the loop complains. 2. Start it with four workers and look for state that lives in memory. 3. Write the Dockerfile, build it, change one line of your code and build again. The second time should take seconds. 4. Change CMD to the form without brackets, measure docker stop, and change it back. 5. Put Caddy or nginx in front and print the client address. Send a false X-Forwarded-For and make sure that it has no effect. 6. Run the load test from chapter 2.2 while you replace the container, first in the quick way, then with a second container and the lame duck. Count the failures in both. 7. Go through the checklist of the last lesson and write down the two points that are still open.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>Two problems about how many things run at once and how long the supply lasts.</p>')),
    kw=['setup', 'Docker', 'WSL', 'docker build', 'docker stop', '.dockerignore', 'lab', 'LeetCode'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'A line that waits without await stops the whole process. Await it, or write def and let a thread do it. The debug mode of asyncio finds such lines.',
    'More workers help with computing and not with waiting. They share no memory, and each has its own connection pool.',
    'Pack the app in two stages with a lock file, as a normal user, and with CMD in brackets, so that uvicorn hears SIGTERM.',
    'Behind a proxy trust only the addresses of your own proxies. A star lets every client invent his address.',
    'For a change without errors the new copy must be ready first, and the old one must serve on until the balancer knows.',
    'Refuse what you cannot do in time. Lame duck plus graceful shutdown must be shorter than the patience of the platform.'],
    'Next: chapter 3.1, the same questions for Django, where one attribute in a template can start a hundred queries.'),
    ladder=ladder('<p>Start an app with uvicorn and say what a worker, an image and a container are.</p>',
        '<p>Find a blocking line, write a clean Dockerfile, and set the proxy headers right.</p>',
        '<p>Work out workers, memory and connections for a service, and replace it under load without a failed request.</p>',
        '<p>Take over a service that drops requests at every deploy and restarts itself under load. Name the reasons from the numbers, change the start command and the order of the deploy, and prove it with a load test during a release.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: read a forwarded address safely, check a plan for workers, and find the errors of a deploy.')),
    kw=['summary', 'recap'])

K.quiz('e', 'An async endpoint calls time.sleep(1). What happens to other requests in this process?', ['They all wait for that second', 'They run in other threads', 'Nothing, sleep gives the loop back', 'They are answered with 503'], 0, 'Who runs the endpoint?', 'The loop is one thread, and it is held inside the call. Only await asyncio.sleep gives it back.')
K.quiz('e', 'What does FastAPI do with an endpoint written with a plain def?', ['It runs it in a thread pool', 'It runs it on the event loop', 'It starts a new process', 'It refuses to start'], 0, 'What did the second endpoint of the program show?', 'Plain functions go to a pool of 40 threads. The loop stays free, and the health check was quick.')
K.quiz('e', 'You count visits in a global variable and start four workers. What do users see?', ['Different counts, because each worker has its own', 'The right count', 'An error at the start', 'Always 0'], 0, 'Do processes share memory?', 'Each process has its own copy of the variable. Shared state belongs in Redis or the database.')
K.quiz('m', 'A service waits 95 percent of its time for the database. You go from 1 to 4 workers. What changes?', ['Very little, and the database gets more connections', 'It becomes four times as fast', 'It becomes slower by four times', 'The queries become quicker'], 0, 'What did /wait show?', 'One loop can wait for hundreds of queries at once. More workers help when Python itself computes.')
K.quiz('m', 'Your container always takes exactly 10 seconds to stop. What is the most likely reason?', ['A shell is process number 1 and does not pass the signal on', 'The image is too large', 'The app has too many workers', 'The database is slow'], 0, 'What happens after 10 seconds?', 'Docker waits 10 seconds and then kills. The server never heard of the stop. Use the form with brackets or exec.')
K.quiz('m', 'Why are pyproject.toml and uv.lock copied into the image before the code?', ['So that a change in the code does not install all packages again', 'Because uv cannot read them later', 'To make the image smaller', 'For security'], 0, 'Think of the layers.', 'Docker uses a stored layer as long as nothing before it changed. The code changes often, the lists rarely.')
K.quiz('m', 'Behind nginx in another container all clients have the same address. What do you set?', ['--forwarded-allow-ips with the network of the proxy', '--workers 4', '--limit-concurrency', '--host 127.0.0.1'], 0, 'Whose notes does uvicorn believe by default?', 'By default only the own machine is trusted, so the headers from another container are ignored.')
K.quiz('m', 'Which check should ask the database?', ['The readiness check', 'The liveness check', 'Both', 'Neither, that is forbidden'], 0, 'What does the platform do when each of them fails?', 'A failed readiness check only takes the copy out of the traffic. A failed liveness check restarts it, and a restart does not repair a database.')
K.quiz('h', 'The new copy is ready before the old one stops, and still some requests fail at each deploy. Why?', ['The balancer still sends to the old copy after it has closed its port', 'The new copy is slower', 'The old copy has too many threads', 'The requests are too large'], 0, 'Who learns what, and when?', 'The stop signal and the news for the balancer travel separately. The old copy has to serve on for a while.')
K.quiz('h', 'With --forwarded-allow-ips "*", which address does the app see when a client sends X-Forwarded-For: 10.0.0.1 himself?', ['10.0.0.1, the one he invented', 'The one added by the proxy', 'The address of the proxy', 'None, the request is refused'], 0, 'Look at the last line of the program.', 'If all addresses are trusted, the first one in the list counts, and the client wrote that one.')
K.quiz('h', '4 containers, 4 workers, pool_size 5 and max_overflow 10. PostgreSQL allows 100. What will happen on a busy day?', ['Connections are refused, because up to 240 are wanted', 'Nothing, the pool shares them', 'PostgreSQL opens more by itself', 'Only the first container works'], 0, 'Multiply.', '16 processes with up to 15 connections each. Use smaller pools or a pooler in between.')
K.quiz('x', 'The platform waits 30 s. Lame duck is 10 s, graceful shutdown 25 s. What can go wrong?', ['Requests still running after 30 s are cut off by SIGKILL, and the lifespan does not finish', 'Nothing, 25 is less than 30', 'The server refuses to start', 'The balancer sends requests twice'], 0, 'The two follow each other.', 'They add up to 35 seconds. The hard end comes at 30, before uvicorn has cleaned up.')

K.calc('e', '12 requests come at once to an async endpoint with a blocking call of 0.3 s. After how many seconds is the last one done?', '3.6', 'One after the other.', ['The loop does one at a time.', '12 &times; 0.3.', eq('3.6 s')], check=12 * 0.3, tol=0.01)
K.calc('e', 'The same call stands in a plain def, and the pool has 40 threads. 100 requests come at once. After how many seconds are all done?', '0.9', 'How many rounds are there?', ['40 + 40 + 20 are 3 rounds.', '3 &times; 0.3.', eq('0.9 s')], check=3 * 0.3, tol=0.01)
K.calc('e', '6 workers need 180 MB each. The parent process needs 60 MB. How many MB is that together?', '1140', 'Workers first.', ['6 &times; 180 = 1,080.', '1,080 + 60.', eq('1,140 MB')], check=6 * 180 + 60)
K.calc('m', '5 containers with 2 workers, pool_size 5 and max_overflow 3. How many connections can they open?', '80', 'First per worker.', ['5 + 3 = 8 per worker.', '5 &times; 2 = 10 workers.', '10 &times; 8.', eq('80')], check=5 * 2 * 8)
K.calc('m', 'During a deploy one more container of this kind runs. PostgreSQL allows 100, and 10 should stay free. By how many is the limit of 90 exceeded?', '6', 'Six containers.', ['6 &times; 2 &times; 8 = 96.', '96 &minus; 90.', eq('6')], check=6 * 2 * 8 - 90)
K.calc('m', 'The platform waits 30 s. The old copy should serve on for 6 s, and closing the pool needs 2 s. How many seconds are left for running requests?', '22', 'Take both away.', ['30 &minus; 6 = 24.', '24 &minus; 2.', eq('22 s')], check=30 - 6 - 2)
K.calc('m', '80 requests per second come in, spread evenly over 4 copies. One copy closes its port, and the balancer notices after 1.5 s. How many requests fail?', '30', 'First what this copy gets.', ['80 / 4 = 20 per second.', '20 &times; 1.5.', eq('30 requests')], check=80 / 4 * 1.5)
K.calc('m', 'A server can do 50 requests per second and gets 100 for 60 s, without a limit. How many seconds does a request wait that arrives at the end?', '60', 'How many are in the queue by then?', ['100 &minus; 50 = 50 too many per second.', '50 &times; 60 = 3,000 in the queue.', '3,000 / 50.', eq('60 s')], check=(100 - 50) * 60 / 50)
K.calc('h', '20 places need 50 ms per request. A waiting request should start after at most 100 ms. How large may the limit for running and waiting requests together be?', '60', 'How many are served in 100 ms?', ['In 100 ms each place finishes 2 requests, so 20 &times; 2 = 40 may wait.', '20 are running.', '40 + 20.', eq('60')], check=20 + 20 * 100 / 50)
K.calc('h', 'A canary gets 5 percent of 200 requests per second for 10 minutes, and 8 percent of its requests fail. With a full deploy the same bug would have run for the same time on everything. How many failed requests did the canary save?', '9120', 'Compare both cases.', ['All requests in 10 minutes: 200 &times; 600 = 120,000.', 'Full deploy: 8 percent of them = 9,600. Canary: 5 percent of these = 480.', '9,600 &minus; 480.', eq('9,120')], check=200 * 600 * 0.08 * 0.95, tol=0.01)

K.assign('client_address', 'e', 'Read a forwarded address safely',
         'Write <code>client_address(peer, header, trusted)</code>. <code>peer</code> is the address of the connection, <code>header</code> the text of X-Forwarded-For or None, <code>trusted</code> a set of addresses. If the peer is not trusted or there is no header, return the peer. Otherwise go through the list from the end and return the first address that is not trusted. If all of them are trusted, return the first one in the list. The addresses are separated by commas, with spaces around them.',
         '''def client_address(peer, header, trusted):
    return header.split(",")[0]
''',
         [('client_address("10.0.0.5", "203.0.113.9", {"10.0.0.5"})', '203.0.113.9'), ('client_address("198.51.100.7", "10.0.0.1", {"10.0.0.5"})', '198.51.100.7'),
          ('client_address("10.0.0.5", "1.1.1.1, 203.0.113.9 , 10.0.0.6", {"10.0.0.5", "10.0.0.6"})', '203.0.113.9'), ('client_address("10.0.0.5", None, {"10.0.0.5"})', '10.0.0.5'),
          ('client_address("10.0.0.5", "10.0.0.6, 10.0.0.5", {"10.0.0.5", "10.0.0.6"})', '10.0.0.6')],
         '''def client_address(peer, header, trusted):
    if peer not in trusted or not header:
        return peer
    chain = [a.strip() for a in header.split(",")]
    for address in reversed(chain):
        if address not in trusted:
            return address
    return chain[0]
''',
         'The end of the list was written by your own proxy, the beginning by anybody.',
         'The version you start from takes the first address, as many answers on the internet do. The third example shows how a client would fool it.')
K.assign('check_plan', 'm', 'Check a plan for workers',
         'Write <code>problems(plan)</code>. <code>plan</code> is a dict with containers, extra (more containers during a deploy), workers, mb (per worker), mb_limit (per container), pool, overflow, max_connections, reserved, lame_duck, graceful and kill_after. Return a list with those of the words <code>"memory"</code>, <code>"connections"</code> and <code>"shutdown"</code> that apply, in this order. Memory: the workers of one container need more than the limit. Connections: during a deploy more can be opened than <code>max_connections - reserved</code>. Shutdown: lame duck and graceful shutdown together are not shorter than kill_after.',
         '''BASE = dict(containers=4, extra=1, workers=1, mb=200, mb_limit=512, pool=5, overflow=5,
            max_connections=100, reserved=10, lame_duck=5, graceful=20, kill_after=30)


def problems(plan):
    return []
''',
         [('problems(BASE)', []), ('problems({**BASE, "workers": 4})', ['memory', 'connections']), ('problems({**BASE, "extra": 6})', ['connections']),
          ('problems({**BASE, "graceful": 25})', ['shutdown']), ('problems({**BASE, "containers": 8})', [])],
         '''BASE = dict(containers=4, extra=1, workers=1, mb=200, mb_limit=512, pool=5, overflow=5,
            max_connections=100, reserved=10, lame_duck=5, graceful=20, kill_after=30)


def problems(plan):
    p, found = plan, []
    if p["workers"] * p["mb"] > p["mb_limit"]:
        found.append("memory")
    most = (p["containers"] + p["extra"]) * p["workers"] * (p["pool"] + p["overflow"])
    if most > p["max_connections"] - p["reserved"]:
        found.append("connections")
    if p["lame_duck"] + p["graceful"] >= p["kill_after"]:
        found.append("shutdown")
    return found
''',
         'Write down the three products first, then compare.',
         'With eight containers and one more during the deploy it is exactly 90, which is still allowed. A check like this in the pipeline costs nothing and catches the change that somebody makes on a Friday.')
K.assign('deploy_gaps', 'h', 'Find the errors of a deploy',
         'Write <code>failed_seconds(servers, routes)</code>. <code>servers</code> is a dict from a name to <code>(open, close)</code>, the seconds between which its port is open, with close not included. <code>routes</code> is a list of <code>(from_second, name)</code>, sorted by time: from this second on the balancer sends everything to this server, until the next entry. The last entry is always <code>(end, None)</code>. Return the list of all whole seconds in which requests went to a closed port.',
         '''def failed_seconds(servers, routes):
    return []
''',
         [('failed_seconds({"old": (0, 10), "new": (8, 99)}, [(0, "old"), (12, "new"), (20, None)])', [10, 11]),
          ('failed_seconds({"old": (0, 13), "new": (8, 99)}, [(0, "old"), (12, "new"), (20, None)])', []),
          ('failed_seconds({"old": (0, 5), "new": (7, 99)}, [(0, "old"), (5, "new"), (9, None)])', [5, 6]),
          ('failed_seconds({"a": (0, 4), "b": (3, 6), "c": (6, 99)}, [(0, "a"), (5, "b"), (7, "c"), (8, None)])', [4, 6])],
         '''def failed_seconds(servers, routes):
    failed = []
    for (start, name), (end, _) in zip(routes, routes[1:]):
        opened, closed = servers[name]
        failed += [t for t in range(start, end) if not opened <= t < closed]
    return failed
''',
         'Take each entry together with the next one. Between them the target does not change.',
         'In the first example the old server closed at 10 and the balancer noticed at 12. In the second it served three seconds longer, and nobody saw an error.')

spread(K, 41)

K.must('Blocking', 'Nothing may wait or compute for long on the event loop. await it, write def (40 threads), or give it to a queue. PYTHONASYNCIODEBUG=1 reports steps over 0.1 s.')
K.must('Workers', 'About one per core for computing, few for waiting. No shared memory. Connections = containers &times; workers &times; (pool + overflow), counted during a deploy.')
K.must('Container', 'Two stages, lock file, code last, own user, CMD in brackets, no secrets in layers. SIGTERM goes to process 1, SIGKILL after 10 s (Docker) or 30 s (Kubernetes).')
K.must('Proxy', '--forwarded-allow-ips with your own proxies, never * on an open port. Keep-alive of the app longer than that of the proxy.')
K.must('Deploy', 'New one ready, then SIGTERM for the old one, which serves on (--timeout-lame-duck or preStop). Both versions must fit the same database. Old image ready for the way back.')
K.must('Limits', '--limit-concurrency answers 503 instead of letting everybody wait. Lame duck + graceful shutdown &lt; patience of the platform.')

T = K.topic(
    slug='py-fastapi-ship', topic='py-fastapi-ship',
    step=(2, 'Stream, observe and ship', 'py-p2', 'Send answers piece by piece with streams, Server-Sent Events and WebSockets, see what a running service does with logs, metrics, traces and load tests, then serve it with several workers in a container and replace it without losing a request.', 'Advanced'),
    title='Shipping FastAPI: workers, containers, proxies, zero downtime', short='Workers, containers and deploys', badge='2.3', minutes=130,
    lead='Bring the service to production and keep it there. You find the line that blocks everybody, work out how many processes fit, pack the app so that it stops when it is asked, read the real client address behind a proxy, and replace a running version without a single failed request.',
    desc='Running FastAPI 0.168 with uvicorn 0.58 in production on Python 3.14: blocking calls and the thread pool, number of workers, memory and database connections, SIGHUP, a multi-stage Dockerfile with uv and a non-root user, SIGTERM and process 1, X-Forwarded-For and forwarded-allow-ips, rolling deploys with readiness and the new lame duck option, canary and rollback, load shedding with limit-concurrency. All Python programs were really run.',
    summary='The event loop, workers, Docker with uv, stop signals, proxy headers, rolling deploys without errors and load shedding.',
    keywords=['uvicorn', 'workers', 'Docker', 'deployment', 'zero downtime', 'SIGTERM', 'reverse proxy', 'load shedding', 'rolling deploy', 'FastAPI'],
    recap='<p>Keep the loop free, work out workers and connections, make the server hear SIGTERM, trust only your own proxies, let the old copy serve on, and refuse what you cannot do in time.</p>',
    added='2026-12-26', leet=leet_items())
