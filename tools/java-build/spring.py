"""Run real Spring Boot apps while a Java chapter page is built. See SPRING.md in this folder for the whole story.

A boot example (kit.boot) is a small Maven project (pom.xml, application.yaml, Java classes) plus a script of steps:
  mvn    run Maven in the project, offline from the local repository (~/.m2/repository)
  start  start the executable jar with java -jar on a free port from 18000 to 18099 and wait for "Started ..."
         (or for the program to end, for apps that are not web servers or that fail on purpose)
  curl   send a real HTTP request to the running app with curl
  log    show the app's log lines written since the last start or log step
  stop   stop the app with SIGTERM, the same signal Ctrl+C or a container stop sends, and show its last log lines
  sh     any shell command in the project folder, for example jar tf or unzip -l
Each step's real output is recorded. Results are cached by a hash of the files, the steps, the JDK and STAMP, so a
rebuild that changes nothing starts no JVM and needs no network.

Maven runs offline first. When an artifact is missing it runs online once, one Maven at a time across the whole
machine (a lock file), with backoff when Maven Central answers 429. After that, the jars sit in ~/.m2/repository.
  python3 tools/java-build/spring.py prime     resolves every jar of spring/pom.xml once, so later builds stay offline
"""
import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BOOT = '4.2.1'
STAMP = 2  # bump to rerun every Spring example
MVN = os.environ.get('MVN', '/opt/maven/bin/mvn' if os.path.exists('/opt/maven/bin/mvn') else 'mvn')
LOCK = '/tmp/java-build-maven-online.lock'   # shared on purpose: one online Maven at a time on this machine
PORTS = range(18000, 18100)
SHOW_PORT = 8080
PG_PORT = os.environ.get('SPRING_PG_PORT', '5432')  # examples with pg='name' run on the PostgreSQL server at this port
_port_lock = threading.Lock()
_ports_used = set()
REDIS_PORT = os.environ.get('SPRING_REDIS_PORT', '')  # examples with redis=True empty and use the Redis at this port. No default, because they delete everything in it
REDIS_LOCK = threading.Lock()  # one such example at a time, since they share the server
SLOTS = threading.Semaphore(int(os.environ.get('SPRING_JOBS', '2')))  # Spring apps at once (each wants about 1 core)


def pom(artifact, deps, extra_props='', name=None, build_extra='', java='25'):
    """A pom.xml on the Spring Boot parent. deps: list of 'artifactId' (a Boot starter, version managed by Boot) or
    'groupId:artifactId:version[:scope]' or 'groupId:artifactId::scope'."""
    rows = []
    for d in deps:
        p = d.split(':')
        if len(p) == 1:
            rows.append(f'    <dependency>\n      <groupId>org.springframework.boot</groupId>\n      <artifactId>{p[0]}</artifactId>\n    </dependency>')
        else:
            g, a = p[0], p[1]
            v = p[2] if len(p) > 2 and p[2] else ''
            s = p[3] if len(p) > 3 else ''
            rows.append('    <dependency>\n      <groupId>' + g + '</groupId>\n      <artifactId>' + a + '</artifactId>\n'
                        + (f'      <version>{v}</version>\n' if v else '') + (f'      <scope>{s}</scope>\n' if s else '') + '    </dependency>')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>{BOOT}</version>
  </parent>
  <groupId>com.example</groupId>
  <artifactId>{artifact}</artifactId>
  <version>1.0.0</version>
  <name>{name or artifact}</name>
  <properties>
    <java.version>{java}</java.version>{extra_props}
  </properties>
  <dependencies>
{chr(10).join(rows)}
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>{build_extra}
    </plugins>
  </build>
</project>
'''


def free_port():
    with _port_lock:
        for p in PORTS:
            if p in _ports_used:
                continue
            s = socket.socket()
            try:
                s.bind(('127.0.0.1', p))
            except OSError:
                continue
            finally:
                s.close()
            _ports_used.add(p)
            return p
    raise SystemExit('no free port between 18000 and 18099')


def release_port(p):
    with _port_lock:
        _ports_used.discard(p)


def mvn_env(java_home, online):
    e = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'CCR_', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS'))}
    if not online:
        e.pop('JAVA_TOOL_OPTIONS', None)  # proxy settings only matter online
    e['JAVA_HOME'] = java_home
    e['PATH'] = os.pathsep.join([os.path.join(java_home, 'bin'), e.get('PATH', '')])
    e['MAVEN_OPTS'] = '--sun-misc-unsafe-memory-access=allow --enable-native-access=ALL-UNNAMED'
    e.update({'TZ': 'UTC', 'LC_ALL': 'C.UTF-8'})
    return e


NOISE = re.compile(r'^(Picked up |WARNING: (A terminally deprecated|sun\.misc|Please consider|A restricted method|java\.lang\.System::load|Use --enable-native|Restricted methods)).*\n?', re.M)


def mvn(d, args, java_home):
    """Maven offline, then online with backoff if an artifact is missing. Returns (exit code, output)."""
    cmd = [MVN, '-B', '-ntp', '-o', *args]
    p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, env=mvn_env(java_home, False), timeout=600)
    out = NOISE.sub('', p.stdout + p.stderr)
    if p.returncode == 0 or not re.search(r'offline mode|has not been downloaded|Cannot access|could not be resolved|was not found in', out):
        return p.returncode, out
    with open(LOCK, 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        for wait in (0, 20, 60, 120, 240):
            time.sleep(wait)
            q = subprocess.run([MVN, '-B', '-ntp', *args], cwd=d, capture_output=True, text=True, env=mvn_env(java_home, True), timeout=900)
            out = NOISE.sub('', q.stdout + q.stderr)
            if q.returncode == 0 or '429' not in out:
                break
            print(f'  maven central answered 429, waiting before the next try', file=sys.stderr)
    p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, env=mvn_env(java_home, False), timeout=600)
    return p.returncode, NOISE.sub('', p.stdout + p.stderr)


LOGLINE = re.compile(r'^\d{4}-\d\d-\d\dT[\d:.]+(?:Z|[+-]\d\d:\d\d)\s+(\w+)\s+\d+\s+---\s+(?:\[[^\]]*\]\s+)?\[\s*([^\]]*?)\]\s+(?:\[\s*([\w-]*)\s*\]\s+)?(\S+)\s*:\s?(.*)$')


def tidy_log(text, d, port):
    """Shorten Spring log lines: drop the timestamp and process id, keep level, thread, logger and message."""
    out = []
    for ln in text.replace('\r\n', '\n').split('\n'):
        m = LOGLINE.match(ln)
        if m:
            ids = f' [{m.group(3)}]' if m.group(3) else ''  # trace and span, printed when the project has tracing
            ln = f'{m.group(1):5} [{m.group(2)}]{ids} {m.group(4)} : {m.group(5)}'
        out.append(ln)
    s = '\n'.join(out)
    return clean_text(s, d, port)


def clean_text(s, d, port):
    for p in {d, os.path.realpath(d)}:
        s = s.replace(p + '/', '').replace(p, '/home/you/app')
    s = re.sub(r'(?<!\d)' + str(port) + r'(?!\d)', str(SHOW_PORT), s)
    s = re.sub(r'with PID \d+', 'with PID 4242', s)
    s = re.sub(r'started by \w+ in \S+', 'started by you in /home/you/app', s)
    s = re.sub(r'\[io-' + str(SHOW_PORT) + '-exec', f'[nio-{SHOW_PORT}-exec', s)  # Tomcat thread names keep their last 15 characters
    return NOISE.sub('', s).rstrip()


def pg_admin(sql):
    p = subprocess.run(['psql', '-h', 'localhost', '-p', PG_PORT, '-U', 'postgres', '-qAt', '-v', 'ON_ERROR_STOP=1', '-c', sql], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f'PostgreSQL on port {PG_PORT} said: {p.stderr.strip()}\nStart one and set SPRING_PG_PORT, see SPRING.md')


def pick(text, keep, most, head=None, para=None):
    if para:  # keep whole paragraphs (blocks between blank lines) that match, for reports such as the conditions report
        rx = re.compile(para)
        text = '\n\n'.join(b.strip('\n') for b in re.split(r'\n[ \t]*\n', text) if rx.search(b))
    lines = text.split('\n')
    if keep:
        rx = re.compile(keep)
        lines = [x for x in lines if rx.search(x)]
    if head:
        lines = lines[:head]
    if most and len(lines) > most:
        lines = lines[:most] + [f'... ({len(lines) - most} more lines)']
    return '\n'.join(lines)


def redis_cli(d, env):
    """Empty the Redis of the examples, and put a redis-cli on the PATH that finds its port. The page shows the usual port 6379."""
    if not REDIS_PORT:
        raise SystemExit('This example needs a Redis of its own. Start one and set SPRING_REDIS_PORT, see SPRING.md')
    p = subprocess.run(['redis-cli', '-p', REDIS_PORT, 'flushall'], capture_output=True, text=True)
    if p.stdout.strip() != 'OK':
        raise SystemExit(f'Redis on port {REDIS_PORT} said: {(p.stdout + p.stderr).strip()}')
    b = os.path.join(d, '.bin')
    os.makedirs(b, exist_ok=True)
    w = os.path.join(b, 'redis-cli')
    with open(w, 'w') as f:
        f.write(f'#!/bin/sh\nexec {shutil.which("redis-cli")} -p {REDIS_PORT} "$@"\n')
    os.chmod(w, 0o755)
    env.update({'SPRING_DATA_REDIS_PORT': REDIS_PORT, 'PATH': b + os.pathsep + env['PATH']})


def run_boot(spec, d, java_home, write):
    """Run one boot example in folder d and return {'steps': [...], 'code': 0} with the real output of each step."""
    if spec.get('redis'):
        with REDIS_LOCK:
            return run_boot_steps(spec, d, java_home, write)
    return run_boot_steps(spec, d, java_home, write)


def run_boot_steps(spec, d, java_home, write):
    pg, db = spec.get('pg'), ''
    files = spec['files']
    if pg:  # a fresh database for this example alone. The page shows the usual port 5432 and the plain name
        db = f'{pg}_{key(spec, "")[:8]}'
        pg_admin(f'drop database if exists {db} with (force)')
        pg_admin(f'create database {db} owner app')
        files = {n: t.replace(f'localhost:5432/{pg}', f'localhost:{PG_PORT}/{db}') for n, t in files.items()}
    write(d, files)
    port = free_port()
    proc, logf, logpos = None, None, 0
    steps = []
    jhome_bin = os.path.join(java_home, 'bin')
    env = mvn_env(java_home, False)
    env['SERVER_PORT'] = str(port)
    if pg:
        env.update({'PGHOST': 'localhost', 'PGPORT': PG_PORT, 'PGDATABASE': db, 'PGUSER': 'app', 'PGPASSWORD': 'secret'})
    if spec.get('redis'):
        redis_cli(d, env)
    artifact = re.search(r'<artifactId>([^<]+)</artifactId>\s*<version>1\.0\.0</version>', spec['files'].get('pom.xml', '')) or None
    jar = f'target/{artifact.group(1)}-1.0.0.jar' if artifact else ''

    def newlog():
        nonlocal logpos
        logf.flush()
        with open(os.path.join(d, '.app.log'), encoding='utf-8', errors='replace') as f:
            f.seek(logpos)
            s = f.read()
            logpos = f.tell()
        return s

    def sub(s):
        return s.replace(f'localhost:{SHOW_PORT}', f'localhost:{port}').replace('$JAR', jar)

    try:
        with SLOTS:
            for st in spec['script']:
                k, a = st['k'], st.get('a', '')
                shown = st.get('shown')
                code = 0
                if k == 'mvn':
                    args = a.split() if a else ['-q', 'package']
                    code, out = mvn(d, args, java_home)
                    out = clean_text(out, d, port)
                    shown = shown or 'mvn ' + ' '.join(args)
                    if code != 0 and not st.get('fail'):
                        raise SystemExit(f'maven failed in {spec["label"]}:\n{out[-3000:]}')
                elif k == 'start':
                    if proc:
                        raise SystemExit('start while the app is running: stop it first')
                    logf = open(os.path.join(d, '.app.log'), 'a', encoding='utf-8')
                    logpos = os.path.getsize(os.path.join(d, '.app.log'))
                    cmd = [os.path.join(jhome_bin, 'java'), *st.get('jvm', []), '-jar', jar, *a.split(), f'--server.port={port}']
                    proc = subprocess.Popen(cmd, cwd=d, stdout=logf, stderr=subprocess.STDOUT, env={**env, **st.get('env', {})}, start_new_session=True)
                    t0 = time.time()
                    until = re.compile(st.get('until') or r'Started \w+ in [\d.]+ seconds')
                    while time.time() - t0 < 120:
                        time.sleep(0.2)
                        with open(os.path.join(d, '.app.log'), encoding='utf-8', errors='replace') as f:
                            f.seek(logpos)
                            if until.search(f.read()):
                                break
                        if proc.poll() is not None:
                            break
                    else:
                        raise SystemExit(f'{spec["label"]}: the app did not start in 120 s')
                    if st.get('wait_exit'):
                        try:
                            proc.wait(60)
                        except subprocess.TimeoutExpired:
                            raise SystemExit(f'{spec["label"]}: the program did not end')
                    time.sleep(st.get('settle', 0.3))
                    out = tidy_log(newlog(), d, port)
                    if proc.poll() is not None:
                        code = proc.returncode
                        proc = None
                        logf.close()
                    shown = shown or (''.join(f'{x}={shlex.quote(v)} ' for x, v in st.get('env', {}).items()) + 'java -jar ' + jar + (' ' + a if a else ''))
                    if code not in (0, None) and not st.get('fail'):
                        raise SystemExit(f'{spec["label"]}: the app ended with exit code {code}\n{out[-4000:]}')
                elif k == 'curl':
                    p = subprocess.run('curl -sS --max-time 20 ' + sub(a), cwd=d, shell=True, capture_output=True, text=True, env=env, timeout=30)
                    out = p.stdout + (p.stderr if p.returncode else '')
                    if st.get('json'):
                        out = pretty_json(out)
                    out = clean_text(out.replace('\r\n', '\n'), d, port)
                    code = p.returncode
                    shown = shown or 'curl ' + a
                    time.sleep(0.15)
                elif k == 'log':
                    time.sleep(0.3)
                    out = tidy_log(newlog(), d, port)
                    shown = shown or ''
                elif k == 'stop':
                    if proc:
                        os.killpg(proc.pid, signal.SIGTERM)
                        try:
                            proc.wait(40)
                        except subprocess.TimeoutExpired:
                            os.killpg(proc.pid, signal.SIGKILL)
                            proc.wait()
                        code = proc.returncode
                        proc = None
                    out = tidy_log(newlog(), d, port) if logf else ''
                    if logf:
                        logf.close()
                    shown = shown or 'Ctrl+C'
                elif k == 'sh':
                    p = subprocess.run(sub(a), cwd=d, shell=True, capture_output=True, text=True, env=env, timeout=900)
                    out = clean_text(p.stdout + p.stderr, d, port)
                    code = p.returncode
                    shown = shown or a
                else:
                    raise ValueError('unknown boot step ' + k)
                if pg:
                    out = out.replace(db, pg).replace(f'localhost:{PG_PORT}', 'localhost:5432').replace(f'port {PG_PORT}', 'port 5432')
                if spec.get('redis'):
                    out = re.sub(rf'(?<=[:/ ]){REDIS_PORT}\b', '6379', out)
                out = pick(out, st.get('keep'), st.get('max'), st.get('head'), st.get('para'))
                steps.append({'k': k, 'shown': shown, 'out': out, 'code': code, 'note': st.get('note', '')})
    finally:
        if proc and proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        if logf and not logf.closed:
            logf.close()
        release_port(port)
        if pg:
            pg_admin(f'drop database if exists {db} with (force)')
    return {'steps': steps, 'code': 0}


def pretty_json(out):
    head, sep, body = out.partition('\r\n\r\n') if '\r\n\r\n' in out else ('', '', out)
    try:
        body = json.dumps(json.loads(body), indent=2, ensure_ascii=False)
    except ValueError:
        return out
    return head + sep + body if sep else body


def key(spec, java_version):
    return hashlib.sha256(json.dumps([spec['files'], spec['script'], STAMP, BOOT, java_version] + ([spec['pg']] if spec.get('pg') else []) + (['redis'] if spec.get('redis') else []), sort_keys=True).encode()).hexdigest()[:24]


def prime(java_home):
    """Resolve every jar the Spring chapters use, plus the Maven plugins, into ~/.m2/repository."""
    d = os.path.join(HERE, 'spring')
    for args in (['dependency:go-offline'], ['-q', 'package', '-DskipTests']):
        code, out = mvn(d, args, java_home)
        print(' '.join(args), '->', 'ok' if code == 0 else 'FAILED')
        if code:
            print(out[-3000:])
            return code
    subprocess.run(['rm', '-rf', os.path.join(d, 'target')])
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['prime']:
        jh = os.environ.get('JDK25_HOME') or '/usr/lib/jvm/java-25-openjdk-amd64'
        sys.exit(prime(jh))
    print(__doc__)
