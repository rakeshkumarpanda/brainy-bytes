"""Boxes the JMeter topic files use on top of cvkit, coreaikit, pykit, mlkit, cykit and gakit.

    jplan(key, title, xml, notes, cmd)   a real JMeter test plan. The page shows the plan as the tree you see in the
                                JMeter GUI, a download link for <key>.jmx, the command line, and the real console
                                output and results table of running it with Apache JMeter 5.6.3 against the Brainy
                                Shop practice server (app/shop.py). Runs are cached in runs.json, keyed by the plan
                                and the command, so a page only runs JMeter again when its plan changes.
    jtree(node)                 the GUI style tree of a plan, without running it
    term(lines)                 a terminal session (from pykit)
    ossteps(...)                one setup task with a panel for each operating system (from mlkit)
    see(sid, tid, title, why)   a card that links to a chapter of another subject or of this one
    setup, lab, stack           from gakit
    cfg(title, rows)            a table of settings: rows are (setting or field, value, what it means)
    gotcha(text)                a common trap from real projects

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import csv as _csv
import hashlib
import html as _h
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time

from cvkit import table
from gakit import setup, lab, stack  # noqa: F401  (re-exported for the topic files)
from mlkit import ossteps  # noqa: F401
from pykit import term, show, STATE  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
JM_HOME = os.environ.get('JMETER_HOME', '/tmp/claude-0/jm/apache-jmeter-5.6.3')
RUNS = os.path.join(HERE, 'runs.json')
OUT = os.path.join(ROOT, 'content', 'jmeter', 'files')
PLANNED = {'jm-' + s for s in (
    'intro types metrics process install gui first config threads http recorder controllers timers assert listeners '
    'csv extract correlation groovy api jdbc cli report distributed monitor ci analysis workload tuning cloud careers').split()}
_cat = None
_runs = None
USED = set()
_shop = None


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'jmeter' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def cfg(title, rows):
    return f'<div class="jm-cfg"><b>{title}</b>' + table(['Field', 'Value', 'What it means'], [list(r) for r in rows], 'jm-cfgt') + '</div>'


def gotcha(text):
    return f'<div class="jm-gotcha"><b>Real project trap</b><div>{text}</div></div>'


# ---------- the GUI style tree ----------
ICON = {
    'TestPlan': ('plan', 'Test Plan'), 'ThreadGroup': ('users', 'Thread Group'), 'SetupThreadGroup': ('users', 'setUp Thread Group'),
    'PostThreadGroup': ('users', 'tearDown Thread Group'), 'OpenModelThreadGroup': ('users', 'Open Model Thread Group'),
    'com.blazemeter.jmeter.threads.concurrency.ConcurrencyThreadGroup': ('users', 'Concurrency Thread Group'),
    'HTTPSamplerProxy': ('sampler', 'HTTP Request'), 'JSR223Sampler': ('sampler', 'JSR223 Sampler'), 'DebugSampler': ('sampler', 'Debug Sampler'),
    'JDBCSampler': ('sampler', 'JDBC Request'), 'ConfigTestElement': ('config', 'HTTP Request Defaults'), 'HeaderManager': ('config', 'HTTP Header Manager'), 'AuthManager': ('config', 'HTTP Authorization Manager'),
    'CookieManager': ('config', 'HTTP Cookie Manager'), 'CacheManager': ('config', 'HTTP Cache Manager'), 'CSVDataSet': ('config', 'CSV Data Set Config'),
    'CounterConfig': ('config', 'Counter'), 'Arguments': ('config', 'User Defined Variables'), 'JDBCDataSource': ('config', 'JDBC Connection Configuration'),
    'JSONPostProcessor': ('post', 'JSON Extractor'), 'RegexExtractor': ('post', 'Regular Expression Extractor'), 'BoundaryExtractor': ('post', 'Boundary Extractor'),
    'HtmlExtractor': ('post', 'CSS Selector Extractor'), 'JSR223PostProcessor': ('post', 'JSR223 PostProcessor'), 'JSR223PreProcessor': ('pre', 'JSR223 PreProcessor'),
    'ResponseAssertion': ('assert', 'Response Assertion'), 'JSONPathAssertion': ('assert', 'JSON Assertion'), 'DurationAssertion': ('assert', 'Duration Assertion'),
    'SizeAssertion': ('assert', 'Size Assertion'), 'JSR223Assertion': ('assert', 'JSR223 Assertion'),
    'ConstantTimer': ('timer', 'Constant Timer'), 'UniformRandomTimer': ('timer', 'Uniform Random Timer'), 'GaussianRandomTimer': ('timer', 'Gaussian Random Timer'),
    'ConstantThroughputTimer': ('timer', 'Constant Throughput Timer'), 'PreciseThroughputTimer': ('timer', 'Precise Throughput Timer'), 'SyncTimer': ('timer', 'Synchronizing Timer'),
    'GenericController': ('logic', 'Simple Controller'), 'LoopController': ('logic', 'Loop Controller'), 'TransactionController': ('logic', 'Transaction Controller'),
    'IfController': ('logic', 'If Controller'), 'WhileController': ('logic', 'While Controller'), 'ForeachController': ('logic', 'ForEach Controller'),
    'OnceOnlyController': ('logic', 'Once Only Controller'), 'ThroughputController': ('logic', 'Throughput Controller'), 'RandomController': ('logic', 'Random Controller'),
    'SwitchController': ('logic', 'Switch Controller'), 'RunTime': ('logic', 'Runtime Controller'), 'CriticalSectionController': ('logic', 'Critical Section Controller'),
    'ResultCollector': ('listen', 'Listener'), 'BackendListener': ('listen', 'Backend Listener'),
}
KIND = {'plan': 'Test plan', 'users': 'Thread group', 'sampler': 'Sampler', 'config': 'Config element', 'post': 'Post processor',
        'pre': 'Pre processor', 'assert': 'Assertion', 'timer': 'Timer', 'logic': 'Logic controller', 'listen': 'Listener'}


def _tree_items(node):
    kind, label = ICON.get(node.tag, ('config', node.tag))
    if node.tag == 'ResultCollector':
        label = {'SummaryReport': 'Summary Report', 'ViewResultsFullVisualizer': 'View Results Tree'}.get(node.gui, 'Listener')
    off = '' if node.enabled else ' jt-off'
    kids = ''.join(_tree_items(k) for k in node.kids)
    inner = f'<ul>{kids}</ul>' if kids else ''
    return (f'<li class="jt-{kind}{off}"><span class="jt-n"><i class="jt-i" title="{KIND[kind]}"></i><b>{_h.escape(node.name)}</b>'
            f'<small>{label}</small></span>{inner}</li>')


def jtree(root, title='The test plan as JMeter shows it'):
    legend = ''.join(f'<span class="jt-{k}"><i class="jt-i"></i>{v}</span>' for k, v in KIND.items() if k != 'plan')
    return f'<div class="jtree"><div class="jt-h">{title}</div><ul class="jt-root">{_tree_items(root)}</ul><div class="jt-leg">{legend}</div></div>'


# ---------- running plans with real JMeter ----------
def _load_runs():
    global _runs
    if _runs is None:
        _runs = json.load(open(RUNS, encoding='utf-8')) if os.path.exists(RUNS) else {}
    return _runs


def save_runs(prune=False):
    runs = _load_runs()
    if prune:
        for k in list(runs):
            if k not in USED:
                del runs[k]
    json.dump(runs, open(RUNS, 'w', encoding='utf-8'), indent=1, sort_keys=True, ensure_ascii=False)
    open(RUNS, 'a').write('\n')


def _port_open(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(('127.0.0.1', port)) == 0


def shop(workers=8, work_ms=20, port=8080):
    """start (or restart with other settings) the practice server"""
    global _shop
    want = (workers, work_ms, port)
    if _shop and _shop[0] == want and _shop[1].poll() is None:
        return
    if _shop:
        _shop[1].terminate()
        _shop[1].wait()
    for _ in range(50):
        if not _port_open(port):
            break
        time.sleep(0.1)
    p = subprocess.Popen(['python3', os.path.join(HERE, 'app', 'shop.py'), '--port', str(port), '--workers', str(workers), '--work-ms', str(work_ms)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _shop = (want, p)
    for _ in range(100):
        if _port_open(port):
            return
        time.sleep(0.05)
    raise SystemExit('the Brainy Shop practice server did not start')


def _pct(vals, p):
    """JMeter's Aggregate Report percentile (jorphan StatCalculator): the value at rank Math.round(p/100 * n)"""
    v = sorted(vals)
    if not v:
        return 0
    import math
    k = min(len(v), max(1, math.floor(p / 100 * len(v) + 0.5)))
    return v[k - 1]


def aggregate(jtl_rows):
    """rows of a CSV .jtl to an Aggregate Report: label, samples, average, median, 90 pct, 95, 99, min, max, error %, throughput"""
    by = {}
    order = []
    for r in jtl_rows:
        lb = r['label']
        if lb not in by:
            by[lb] = []
            order.append(lb)
        by[lb].append(r)

    def row(lb, rs):
        el = [int(r['elapsed']) for r in rs]
        ts = [int(r['timeStamp']) for r in rs]
        span = (max(t + e for t, e in zip(ts, el)) - min(ts)) / 1000 or 1
        err = sum(r['success'] != 'true' for r in rs)
        return [lb, len(rs), round(sum(el) / len(el)), _pct(el, 50), _pct(el, 90), _pct(el, 95), _pct(el, 99), min(el), max(el),
                f'{100 * err / len(rs):.2f}%', f'{len(rs) / span:.1f}/sec']
    rows = [row(lb, by[lb]) for lb in order]
    rows.append(row('TOTAL', jtl_rows))
    return rows


def run_plan(key, xml, args=(), server=None, extra_files=None, timeout=600):
    """run a plan with real JMeter in CLI mode and return the record {console, table, cmd, when}"""
    runs = _load_runs()
    server = server or {}
    sig = hashlib.sha1(json.dumps([xml, list(args), server, extra_files or {}], sort_keys=True).encode()).hexdigest()[:16]
    rk = f'{STATE["slug"]}/{key}'
    USED.add(rk)
    if rk in runs and runs[rk]['sig'] == sig:
        return runs[rk]
    if not os.path.exists(os.path.join(JM_HOME, 'bin', 'jmeter')):
        raise SystemExit(f'JMeter is not installed at {JM_HOME}. Set JMETER_HOME (see tools/jmeter-build/README.md)')
    if server is not False:
        shop(**server)
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, key + '.jmx'), 'w', encoding='utf-8').write(xml)
        for name, text in (extra_files or {}).items():
            open(os.path.join(d, name), 'w', encoding='utf-8').write(text)
        cmd = ['jmeter', '-n', '-t', key + '.jmx', '-l', 'results.jtl', *args]
        env = dict(os.environ, JVM_ARGS='-Xms256m -Xmx512m')
        t0 = time.time()
        r = subprocess.run([os.path.join(JM_HOME, 'bin', 'jmeter'), *cmd[1:], '-j', 'jmeter.log'], cwd=d, capture_output=True,
                           text=True, timeout=timeout, env=env)
        took = time.time() - t0
        lines = [ln for ln in r.stdout.split('\n') if ln.strip() and not re.match(r'(Picked up|WARN|.*FileSystemPreferences|INFO: Created user pref)', ln)]
        con = []
        for ln in lines:
            ln = re.sub(r'\(\d{13}\)', '', ln).rstrip()
            ln = re.sub(r'@ \d{4} \w{3} \d+ [\d:]+ UTC', '@ <time>', ln)
            con.append(ln)
        rows = list(_csv.DictReader(open(os.path.join(d, 'results.jtl'), encoding='utf-8'))) if os.path.exists(os.path.join(d, 'results.jtl')) else []
        if r.returncode or not rows:
            raise SystemExit(f'JMeter run of {rk} failed (exit {r.returncode}):\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}\n' + open(os.path.join(d, 'jmeter.log')).read()[-3000:])
        logs = [ln for ln in open(os.path.join(d, 'jmeter.log'), encoding='utf-8').read().split('\n') if ' INFO o.a.j.p.j.s.J' in ln or 'JSR223' in ln]
        fails = sorted({(x['label'], x['responseCode'], (x['failureMessage'] or x['responseMessage'])[:140]) for x in rows if x['success'] != 'true'})
        rec = {'sig': sig, 'cmd': ' '.join(cmd), 'console': con, 'table': aggregate(rows), 'fails': [list(f) for f in fails][:8],
               'log': [re.sub(r'^\S+ \S+ ', '', ln)[:200] for ln in logs][:12], 'seconds': round(took, 1), 'samples': len(rows),
               'when': time.strftime('%Y-%m-%d')}
        if os.path.isdir(os.path.join(d, 'report')):
            rec['report'] = True
        runs[rk] = rec
        save_runs()
        return rec


def _result_html(rec, show_log=True, expect_fail=False):
    con = _h.escape('\n'.join(['$ ' + rec['cmd']] + rec['console']))
    head = ['Label', 'Samples', 'Average ms', 'Median', '90%', '95%', '99%', 'Min', 'Max', 'Error %', 'Throughput']
    tbl = table(head, [[_h.escape(str(c)) for c in r] for r in rec['table']], 'jm-agg')
    fl = ''
    if rec['fails']:
        fl = '<div class="jm-fails"><b>Failed samples in this run</b><ul>' + ''.join(
            f'<li><b>{_h.escape(a)}</b> code {_h.escape(b or "none")}: {_h.escape(c)}</li>' for a, b, c in rec['fails']) + '</ul></div>'
        if not expect_fail:
            raise SystemExit(f'run {rec["cmd"]} has failed samples but expect_fail is not set: {rec["fails"]}')
    lg = ''
    if show_log and rec['log']:
        lg = f'<div class="pl pl-t"><div class="pl-h"><span>From jmeter.log</span><small>log</small></div><pre class="pl-b">{_h.escape(chr(10).join(rec["log"]))}</pre></div>'
    return (f'<div class="jm-run"><div class="jm-run-h">Real run: Apache JMeter 5.6.3 in CLI mode against Brainy Shop on localhost, '
            f'{rec["samples"]} samples in {rec["seconds"]} seconds</div>'
            f'<div class="pl pl-t"><div class="pl-h"><span>Terminal</span><small>shell</small></div><pre class="pl-b">{con}</pre></div>'
            f'{lg}<div class="jm-agg-h">Aggregate Report worked out from results.jtl</div>{tbl}{fl}'
            '<p class="jm-note">Your numbers will be different, because they depend on your computer. The shape (which request is slow, where errors appear) is what to compare.</p></div>')


def write_file(name, text):
    d = os.path.join(OUT, STATE['slug'])
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, name), 'w', encoding='utf-8').write(text)
    WRITTEN.add(os.path.join(STATE['slug'], name))


WRITTEN = set()


def jplan(key, title, root, notes=None, args=(), server=None, extra_files=None, run=True, show_xml=False, expect_fail=False, show_log=True):
    """root is a jmx.Node TestPlan tree built with jmx.tplan(). Writes files/<slug>/<key>.jmx for download."""
    import jmx
    xml = jmx.render(root)
    write_file(key + '.jmx', xml)
    for name, text in (extra_files or {}).items():
        write_file(name, text)
    n = ''
    if notes:
        n = '<ol class="pl-notes jm-notes">' + ''.join(f'<li><b>{_h.escape(k)}</b> {v}</li>' for k, v in notes) + '</ol>'
    dl = (f'<div class="py-dlrow"><a class="py-dl" href="./files/{STATE["slug"]}/{key}.jmx" download>Download {key}.jmx</a>'
          + ''.join(f'<a class="py-dl" href="./files/{STATE["slug"]}/{f}" download>Download {f}</a>' for f in (extra_files or {}))
          + f'<span>Open it in JMeter with File, Open, or run it with <code>jmeter -n -t {key}.jmx -l results.jtl</code> while Brainy Shop is running.</span></div>')
    xs = show(f'{key}.jmx (the XML JMeter saves)', xml, lang='xml') if show_xml else ''
    out = f'<div class="jm-plan"><div class="jm-plan-h">{title}</div>{jtree(root)}{n}{dl}{xs}</div>'
    if run:
        rec = run_plan(key, xml, args, server, extra_files)
        out += _result_html(rec, show_log, expect_fail)
    return out


def shop_card():
    """the download card of the practice server"""
    return ('<div class="ck-nb"><div class="ck-nb-i">.py</div><div class="ck-nb-t"><b>Brainy Shop, the practice server</b>'
            '<span>A tiny web shop with HTML pages, a login with a csrf token, and a JSON API with a bearer token. Every test plan in this subject runs against it.</span>'
            '<small>It needs only Python 3.8 or newer. Run python3 shop.py and it listens on http://localhost:8080. Add --workers 4 --work-ms 30 to make it slower and watch queues grow. Never load test a site you do not own.</small></div>'
            '<a class="ck-nb-a" href="./files/shop.py" download>Download shop.py</a></div>')


def shot(img, caption):
    """a real screenshot of the JMeter GUI from screens/gui.py (content/jmeter/img/<img>)"""
    if not os.path.exists(os.path.join(ROOT, 'content', 'jmeter', 'img', img)):
        raise SystemExit(f'screenshot {img} is missing: run tools/jmeter-build/screens/gui.py under Xvfb')
    return (f'<figure class="py-shot jm-shot"><img src="./img/{img}" alt="{_h.escape(caption)}" loading="lazy">'
            f'<figcaption>{caption} Real screenshot of Apache JMeter 5.6.3 (Darcula theme) on Linux.</figcaption></figure>')
