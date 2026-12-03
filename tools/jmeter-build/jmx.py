"""Write real JMeter test plans (.jmx files) from Python, for the JMeter chapters of Brainy Bytes.

A .jmx file is XML. Every element (a thread group, a sampler, a timer) is followed by a <hashTree> that holds its
children, which is how JMeter stores the tree you see in the GUI. The helpers below build that tree, and plan()
turns it into the text of a .jmx file that Apache JMeter 5.6.3 opens and runs.

    P = render(plan('Shop smoke test', [
            defaults('localhost', 8080),
            group('Shoppers', users=5, ramp=5, loops=2, kids=[
                http('Home page', '/', kids=[assert_text('Brainy Shop')]),
                timer(500),
            ])]))
    open('smoke.jmx', 'w').write(P)

Each helper returns an Node. Property names are the ones JMeter itself writes when it saves a plan.
"""
import zlib
from xml.sax.saxutils import escape

VERSION = '5.6.3'


class Node:
    def __init__(self, tag, gui, cls, name, props, kids=None, enabled=True):
        self.tag, self.gui, self.cls, self.name, self.props = tag, gui, cls, name, props
        self.kids, self.enabled = list(kids or []), enabled

    def xml(self, ind):
        sp = '  ' * ind
        en = '' if self.enabled else ' enabled="false"'
        out = [f'{sp}<{self.tag} guiclass="{self.gui}" testclass="{self.cls}" testname="{escape(self.name, {chr(34): "&quot;"})}"{en}>']
        out += [p(ind + 1) for p in self.props]
        out.append(f'{sp}</{self.tag}>')
        if self.kids:
            out.append(f'{sp}<hashTree>')
            out += [k.xml(ind + 1) for k in self.kids]
            out.append(f'{sp}</hashTree>')
        else:
            out.append(f'{sp}<hashTree/>')
        return '\n'.join(out)


# ---------- property writers: each returns a function of the indent ----------
def S(name, v):
    return lambda i: f'{"  " * i}<stringProp name="{name}">{escape(str(v))}</stringProp>'


def I(name, v):
    return lambda i: f'{"  " * i}<intProp name="{name}">{int(v)}</intProp>'


def L(name, v):
    return lambda i: f'{"  " * i}<longProp name="{name}">{int(v)}</longProp>'


def B(name, v):
    return lambda i: f'{"  " * i}<boolProp name="{name}">{"true" if v else "false"}</boolProp>'


def raw(text):
    def f(i):
        return '\n'.join('  ' * i + ln for ln in text.strip('\n').split('\n'))
    return f


def _args(name, pairs, http=False):
    """an Arguments element: name=value pairs (user defined variables or HTTP parameters)"""
    rows = []
    for k, v in pairs:
        if http:
            rows.append(f'''  <elementProp name="{escape(k)}" elementType="HTTPArgument">
    <boolProp name="HTTPArgument.always_encode">true</boolProp>
    <stringProp name="Argument.value">{escape(str(v))}</stringProp>
    <stringProp name="Argument.metadata">=</stringProp>
    <boolProp name="HTTPArgument.use_equals">true</boolProp>
    <stringProp name="Argument.name">{escape(k)}</stringProp>
  </elementProp>''')
        else:
            rows.append(f'''  <elementProp name="{escape(k)}" elementType="Argument">
    <stringProp name="Argument.name">{escape(k)}</stringProp>
    <stringProp name="Argument.value">{escape(str(v))}</stringProp>
    <stringProp name="Argument.metadata">=</stringProp>
  </elementProp>''')
    inner = '\n'.join(rows)
    gui = '' if http else ' guiclass="ArgumentsPanel" testclass="Arguments"'
    if http:
        gui = ' guiclass="HTTPArgumentsPanel" testclass="Arguments"'
    body = f'<collectionProp name="Arguments.arguments">\n{inner}\n</collectionProp>' if rows else '<collectionProp name="Arguments.arguments"/>'
    return raw(f'<elementProp name="{name}" elementType="Arguments"{gui}>\n  ' + body.replace('\n', '\n  ') + '\n</elementProp>')


# ---------- the plan ----------
def plan(name, kids, variables=(), serial=False, teardown_on_shutdown=True):
    """The Test Plan node. variables are (name, value) pairs of its User Defined Variables."""
    return Node('TestPlan', 'TestPlanGui', 'TestPlan', name, [
        B('TestPlan.functional_mode', False), B('TestPlan.serialize_threadgroups', serial),
        B('TestPlan.tearDown_on_shutdown', teardown_on_shutdown),
        _args('TestPlan.user_defined_variables', list(variables))], kids)


def render(tp):
    """the text of the .jmx file"""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<jmeterTestPlan version="1.2" properties="5.0" jmeter="{VERSION}">\n  <hashTree>\n'
            + tp.xml(2) + '\n  </hashTree>\n</jmeterTestPlan>\n')


def variables(pairs, name='User Defined Variables'):
    rows = '\n'.join(f'''  <elementProp name="{escape(k)}" elementType="Argument">
    <stringProp name="Argument.name">{escape(k)}</stringProp>
    <stringProp name="Argument.value">{escape(str(v))}</stringProp>
    <stringProp name="Argument.metadata">=</stringProp>
  </elementProp>''' for k, v in pairs)
    return Node('Arguments', 'ArgumentsPanel', 'Arguments', name, [raw(f'<collectionProp name="Arguments.arguments">\n{rows}\n</collectionProp>')])


def _loop(loops):
    return raw(f'''<elementProp name="ThreadGroup.main_controller" elementType="LoopController" guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller">
  <stringProp name="LoopController.loops">{loops}</stringProp>
  <boolProp name="LoopController.continue_forever">false</boolProp>
</elementProp>''')


def group(name, users, ramp=1, loops=1, duration=None, delay=None, kids=(), on_error='continue', kind='ThreadGroup', same_user=True):
    """A Thread Group. loops=-1 means loop forever (then set duration in seconds). on_error is continue,
    startnextloop, stopthread, stoptest or stoptestnow. kind can also be SetupThreadGroup or PostThreadGroup."""
    gui = {'ThreadGroup': 'ThreadGroupGui', 'SetupThreadGroup': 'SetupThreadGroupGui', 'PostThreadGroup': 'PostThreadGroupGui'}[kind]
    props = [S('ThreadGroup.num_threads', users), S('ThreadGroup.ramp_time', ramp), _loop(loops),
             S('ThreadGroup.on_sample_error', on_error), B('ThreadGroup.same_user_on_next_iteration', same_user)]
    if duration is not None or delay is not None:
        props += [B('ThreadGroup.scheduler', True), S('ThreadGroup.duration', duration or ''), S('ThreadGroup.delay', delay or '')]
    else:
        props += [B('ThreadGroup.scheduler', False), S('ThreadGroup.duration', ''), S('ThreadGroup.delay', '')]
    return Node(kind, gui, kind, name, props, kids)


def open_model(name, schedule, kids=(), seed=0):
    """The Open Model Thread Group (JMeter 5.5 and later). schedule is text like 'rate(5/sec) random_arrivals(30 sec)'."""
    return Node('OpenModelThreadGroup', 'OpenModelThreadGroupGui', 'OpenModelThreadGroup', name,
                [S('OpenModelThreadGroup.schedule', schedule), S('OpenModelThreadGroup.random_seed', seed),
                 S('ThreadGroup.on_sample_error', 'continue')], kids)


def concurrency(name, target, ramp=0, steps=0, hold=0, unit='S', iterations='', kids=()):
    """Concurrency Thread Group from the Custom Thread Groups plugin (jpgc-casutg). Keeps target threads running.
    ramp and hold are in unit (S seconds or M minutes), steps splits the ramp-up into stairs (0 means smooth)."""
    C = 'com.blazemeter.jmeter.threads.concurrency.ConcurrencyThreadGroup'
    return Node(C, C + 'Gui', C, name, [
        raw('<elementProp name="ThreadGroup.main_controller" elementType="com.blazemeter.jmeter.control.VirtualUserController"/>'),
        S('ThreadGroup.on_sample_error', 'continue'), S('TargetLevel', target), S('RampUp', ramp), S('Steps', steps),
        S('Hold', hold), S('LogFilename', ''), S('Iterations', iterations), S('Unit', unit)], kids)


# ---------- HTTP ----------
def defaults(domain, port=8080, protocol='http', path=''):
    return Node('ConfigTestElement', 'HttpDefaultsGui', 'ConfigTestElement', 'HTTP Request Defaults', [
        _args('HTTPsampler.Arguments', [], http=True), S('HTTPSampler.domain', domain), S('HTTPSampler.port', port),
        S('HTTPSampler.protocol', protocol), S('HTTPSampler.path', path), S('HTTPSampler.connect_timeout', '5000'),
        S('HTTPSampler.response_timeout', '10000')])


def http(name, path, method='GET', params=(), body=None, kids=(), domain='', port='', protocol='', follow=True, enabled=True, embedded=False):
    props = [S('HTTPSampler.domain', domain), S('HTTPSampler.port', port), S('HTTPSampler.protocol', protocol),
             S('HTTPSampler.path', path), S('HTTPSampler.method', method), B('HTTPSampler.follow_redirects', follow),
             B('HTTPSampler.auto_redirects', False), B('HTTPSampler.use_keepalive', True), B('HTTPSampler.DO_MULTIPART_POST', False)]
    if embedded:
        props += [B('HTTPSampler.image_parser', True), B('HTTPSampler.concurrentDwn', True), S('HTTPSampler.concurrentPool', 6)]
    if body is not None:
        props += [B('HTTPSampler.postBodyRaw', True), raw(f'''<elementProp name="HTTPsampler.Arguments" elementType="Arguments">
  <collectionProp name="Arguments.arguments">
    <elementProp name="" elementType="HTTPArgument">
      <boolProp name="HTTPArgument.always_encode">false</boolProp>
      <stringProp name="Argument.value">{escape(body)}</stringProp>
      <stringProp name="Argument.metadata">=</stringProp>
    </elementProp>
  </collectionProp>
</elementProp>''')]
    else:
        props.append(_args('HTTPsampler.Arguments', list(params), http=True))
    return Node('HTTPSamplerProxy', 'HttpTestSampleGui', 'HTTPSamplerProxy', name, props, kids, enabled)


def headers(pairs, name='HTTP Header Manager'):
    rows = '\n'.join(f'''  <elementProp name="" elementType="Header">
    <stringProp name="Header.name">{escape(k)}</stringProp>
    <stringProp name="Header.value">{escape(v)}</stringProp>
  </elementProp>''' for k, v in pairs)
    return Node('HeaderManager', 'HeaderPanel', 'HeaderManager', name, [raw(f'<collectionProp name="HeaderManager.headers">\n{rows}\n</collectionProp>')])


def auth(rows, name='HTTP Authorization Manager'):
    """rows: (base url, username, password, mechanism) where mechanism is BASIC, DIGEST or KERBEROS"""
    items = '\n'.join(f'''  <elementProp name="" elementType="Authorization">
    <stringProp name="Authorization.url">{escape(u)}</stringProp>
    <stringProp name="Authorization.username">{escape(n)}</stringProp>
    <stringProp name="Authorization.password">{escape(p)}</stringProp>
    <stringProp name="Authorization.domain"></stringProp>
    <stringProp name="Authorization.realm"></stringProp>
    <stringProp name="Authorization.mechanism">{m}</stringProp>
  </elementProp>''' for u, n, p, m in rows)
    return Node('AuthManager', 'AuthPanel', 'AuthManager', name, [raw(f'<collectionProp name="AuthManager.auth_list">\n{items}\n</collectionProp>'),
                                                                    B('AuthManager.controlledByThreadGroup', False)])


def cookies(clear_each=True):
    return Node('CookieManager', 'CookiePanel', 'CookieManager', 'HTTP Cookie Manager', [
        raw('<collectionProp name="CookieManager.cookies"/>'), B('CookieManager.clearEachIteration', clear_each),
        B('CookieManager.controlledByThreadGroup', False)])


def cache(clear_each=True):
    return Node('CacheManager', 'CacheManagerGui', 'CacheManager', 'HTTP Cache Manager', [
        B('clearEachIteration', clear_each), B('useExpires', True), B('CacheManager.controlledByThread', False)])


# ---------- data ----------
def csv(filename, names, name='CSV Data Set Config', delimiter=',', recycle=True, stop=False, share='shareMode.all', ignore_first=False):
    return Node('CSVDataSet', 'TestBeanGUI', 'CSVDataSet', name, [
        S('filename', filename), S('fileEncoding', 'UTF-8'), S('variableNames', names), B('ignoreFirstLine', ignore_first),
        S('delimiter', delimiter), B('quotedData', False), B('recycle', recycle), B('stopThread', stop), S('shareMode', share)])


def counter(var, start=1, step=1, end='', fmt='', per_user=False):
    return Node('CounterConfig', 'CounterConfigGui', 'CounterConfig', 'Counter', [
        S('CounterConfig.start', start), S('CounterConfig.end', end), S('CounterConfig.incr', step), S('CounterConfig.name', var),
        S('CounterConfig.format', fmt), B('CounterConfig.per_user', per_user)])


# ---------- extractors (post processors) ----------
def json_extract(var, path, match=1, default='NOT_FOUND', name=None):
    return Node('JSONPostProcessor', 'JSONPostProcessorGui', 'JSONPostProcessor', name or f'Extract {var}', [
        S('JSONPostProcessor.referenceNames', var), S('JSONPostProcessor.jsonPathExprs', path),
        S('JSONPostProcessor.match_numbers', match), S('JSONPostProcessor.defaultValues', default)])


def regex_extract(var, regex, template='$1$', match=1, default='NOT_FOUND', name=None, field='false'):
    return Node('RegexExtractor', 'RegexExtractorGui', 'RegexExtractor', name or f'Extract {var}', [
        S('RegexExtractor.useHeaders', field), S('RegexExtractor.refname', var), S('RegexExtractor.regex', regex),
        S('RegexExtractor.template', template), S('RegexExtractor.default', default), B('RegexExtractor.default_empty_value', False),
        S('RegexExtractor.match_number', match)])


def boundary_extract(var, left, right, match=1, default='NOT_FOUND', name=None):
    return Node('BoundaryExtractor', 'BoundaryExtractorGui', 'BoundaryExtractor', name or f'Extract {var}', [
        S('BoundaryExtractor.useHeaders', 'false'), S('BoundaryExtractor.refname', var), S('BoundaryExtractor.lboundary', left),
        S('BoundaryExtractor.rboundary', right), S('BoundaryExtractor.default', default),
        B('BoundaryExtractor.default_empty_value', False), S('BoundaryExtractor.match_number', match)])


def css_extract(var, selector, attribute='', match=1, default='NOT_FOUND', name=None):
    return Node('HtmlExtractor', 'HtmlExtractorGui', 'HtmlExtractor', name or f'Extract {var}', [
        S('HtmlExtractor.refname', var), S('HtmlExtractor.expr', selector), S('HtmlExtractor.attribute', attribute),
        S('HtmlExtractor.default', default), B('HtmlExtractor.default_empty_value', False), S('HtmlExtractor.match_number', match),
        S('HtmlExtractor.extractor_impl', '')])


# ---------- assertions ----------
def assert_text(*patterns, field='Assertion.response_data', mode=16, name='Response Assertion', ignore_status=False, message=''):
    """mode: 2 contains (regex), 1 matches, 8 equals, 16 substring. Add 4 to negate (NOT), 32 for OR."""
    rows = '\n'.join(f'  <stringProp name="{zlib.crc32(p.encode()) % 10 ** 8}">{escape(p)}</stringProp>' for p in patterns)
    return Node('ResponseAssertion', 'AssertionGui', 'ResponseAssertion', name, [
        raw(f'<collectionProp name="Asserion.test_strings">\n{rows}\n</collectionProp>'), S('Assertion.custom_message', message),
        S('Assertion.test_field', field), B('Assertion.assume_success', ignore_status), I('Assertion.test_type', mode)])


def assert_code(code, name='Status code is ' + '{code}', ignore_status=False):
    return assert_text(str(code), field='Assertion.response_code', mode=8, name=name.format(code=code), ignore_status=ignore_status)


def assert_json(path, expected=None, name=None):
    return Node('JSONPathAssertion', 'JSONPathAssertionGui', 'JSONPathAssertion', name or f'JSON {path}', [
        S('JSON_PATH', path), S('EXPECTED_VALUE', '' if expected is None else expected), B('JSONVALIDATION', expected is not None),
        B('EXPECT_NULL', False), B('INVERT', False), B('ISREGEX', False)])


def assert_duration(ms, name=None):
    return Node('DurationAssertion', 'DurationAssertionGui', 'DurationAssertion', name or f'Faster than {ms} ms', [S('DurationAssertion.duration', ms)])


def assert_size(nbytes, op=3, name=None):
    """op: 1 equal, 2 not equal, 3 greater than, 4 less than, 5 greater or equal, 6 less or equal"""
    return Node('SizeAssertion', 'SizeAssertionGui', 'SizeAssertion', name or 'Size Assertion', [
        S('Assertion.test_field', 'SizeAssertion.response_network_size'), S('SizeAssertion.size', nbytes), I('SizeAssertion.operator', op)])


# ---------- scripting ----------
def _jsr(tag, gui, name, script, lang='groovy', params='', cache=True):
    return Node(tag, 'TestBeanGUI', tag, name, [S('scriptLanguage', lang), S('parameters', params), S('filename', ''),
                                                 S('cacheKey', 'true' if cache else 'false'), S('script', script)])


def jsr_sampler(name, script, **k):
    return _jsr('JSR223Sampler', '', name, script, **k)


def jsr_pre(name, script, **k):
    return _jsr('JSR223PreProcessor', '', name, script, **k)


def jsr_post(name, script, **k):
    return _jsr('JSR223PostProcessor', '', name, script, **k)


def jsr_assert(name, script, **k):
    return _jsr('JSR223Assertion', '', name, script, **k)


def debug(name='Debug Sampler'):
    return Node('DebugSampler', 'TestBeanGUI', 'DebugSampler', name, [B('displayJMeterProperties', False),
                                                                      B('displayJMeterVariables', True), B('displaySystemProperties', False)])


# ---------- timers ----------
def timer(ms, name=None):
    return Node('ConstantTimer', 'ConstantTimerGui', 'ConstantTimer', name or f'Think time {ms} ms', [S('ConstantTimer.delay', ms)])


def uniform_timer(base, rand, name='Uniform Random Timer'):
    return Node('UniformRandomTimer', 'UniformRandomTimerGui', 'UniformRandomTimer', name, [S('ConstantTimer.delay', base), S('RandomTimer.range', rand)])


def gauss_timer(base, dev, name='Gaussian Random Timer'):
    return Node('GaussianRandomTimer', 'GaussianRandomTimerGui', 'GaussianRandomTimer', name, [S('ConstantTimer.delay', base), S('RandomTimer.range', dev)])


def throughput_timer(per_minute, mode=1, name='Constant Throughput Timer'):
    """mode 0 this thread only, 1 all active threads, 2 all active threads in current thread group, 3 all active threads (shared), 4 in group (shared)"""
    return Node('ConstantThroughputTimer', 'TestBeanGUI', 'ConstantThroughputTimer', name, [I('calcMode', mode), S('throughput', per_minute)])


def precise_timer(per_period, period=3600, duration=3600, name='Precise Throughput Timer'):
    return Node('PreciseThroughputTimer', 'TestBeanGUI', 'PreciseThroughputTimer', name, [
        S('allowedThroughputSurplus', 1.0), S('exactLimit', 10000), S('throughput', per_period), I('throughputPeriod', period),
        L('duration', duration), I('batchSize', 1), I('batchThreadDelay', 0), L('randomSeed', 0)])


def sync_timer(group_size, timeout_ms=0, name='Synchronizing Timer'):
    return Node('SyncTimer', 'TestBeanGUI', 'SyncTimer', name, [I('groupSize', group_size), L('timeoutInMs', timeout_ms)])


# ---------- logic controllers ----------
def simple(name, kids):
    return Node('GenericController', 'LogicControllerGui', 'GenericController', name, [], kids)


def loop(name, n, kids):
    return Node('LoopController', 'LoopControlPanel', 'LoopController', name, [S('LoopController.loops', n), B('LoopController.continue_forever', True)], kids)


def transaction(name, kids, parent=False, timers=False):
    return Node('TransactionController', 'TransactionControllerGui', 'TransactionController', name,
                [B('TransactionController.includeTimers', timers), B('TransactionController.parent', parent)], kids)


def if_(name, cond, kids, use_expression=True):
    return Node('IfController', 'IfControllerPanel', 'IfController', name, [
        S('IfController.condition', cond), B('IfController.evaluateAll', False), B('IfController.useExpression', use_expression)], kids)


def while_(name, cond, kids):
    return Node('WhileController', 'WhileControllerGui', 'WhileController', name, [S('WhileController.condition', cond)], kids)


def foreach(name, input_var, output_var, kids, sep=True):
    return Node('ForeachController', 'ForeachControlPanel', 'ForeachController', name, [
        S('ForeachController.inputVal', input_var), S('ForeachController.returnVal', output_var), B('ForeachController.useSeparator', sep)], kids)


def once(name, kids):
    return Node('OnceOnlyController', 'OnceOnlyControllerGui', 'OnceOnlyController', name, [], kids)


def throughput_ctrl(name, percent, kids):
    return Node('ThroughputController', 'ThroughputControllerGui', 'ThroughputController', name, [
        I('ThroughputController.style', 1), B('ThroughputController.perThread', False), I('ThroughputController.maxThroughput', 1),
        raw(f'<FloatProperty>\n  <name>ThroughputController.percentThroughput</name>\n  <value>{float(percent)}</value>\n  <savedValue>0.0</savedValue>\n</FloatProperty>')], kids)


def random_ctrl(name, kids):
    return Node('RandomController', 'RandomControlGui', 'RandomController', name, [I('InterleaveControl.style', 1)], kids)


def switch(name, value, kids):
    return Node('SwitchController', 'SwitchControllerGui', 'SwitchController', name, [S('SwitchController.value', value)], kids)


def runtime(name, seconds, kids):
    return Node('RunTime', 'RunTimeGui', 'RunTime', name, [S('RunTime.seconds', seconds)], kids)


def critical(name, lock, kids):
    return Node('CriticalSectionController', 'CriticalSectionControllerGui', 'CriticalSectionController', name, [S('CriticalSectionController.lockName', lock)], kids)


# ---------- JDBC ----------
def jdbc_config(pool, url, driver, user='', password='', name='JDBC Connection Configuration', size=0, init='', autocommit=True):
    return Node('JDBCDataSource', 'TestBeanGUI', 'JDBCDataSource', name, [
        B('autocommit', autocommit), S('checkQuery', ''), S('connectionAge', '5000'), S('connectionProperties', ''), S('dataSource', pool),
        S('dbUrl', url), S('driver', driver), S('initQuery', init), B('keepAlive', True), S('password', password),
        S('poolMax', size), B('preinit', False), S('timeout', '10000'), S('transactionIsolation', 'DEFAULT'),
        S('trimInterval', '60000'), S('username', user)])


def jdbc(name, pool, query, qtype='Select Statement', variables='', result_var='', params='', types='', kids=()):
    return Node('JDBCSampler', 'TestBeanGUI', 'JDBCSampler', name, [
        S('dataSource', pool), S('query', query), S('queryArguments', params), S('queryArgumentsTypes', types),
        S('queryTimeout', ''), S('queryType', qtype), S('resultSetHandler', 'Store as String'), S('resultSetMaxRows', ''),
        S('resultVariable', result_var), S('variableNames', variables)], kids)


# ---------- listeners ----------
def summary_file(filename, name='Summary Report'):
    return Node('ResultCollector', 'SummaryReport', 'ResultCollector', name, [B('ResultCollector.error_logging', False), raw('''<objProp>
  <name>saveConfig</name>
  <value class="SampleSaveConfiguration">
    <time>true</time>
    <latency>true</latency>
    <timestamp>true</timestamp>
    <success>true</success>
    <label>true</label>
    <code>true</code>
    <message>true</message>
    <threadName>true</threadName>
    <dataType>true</dataType>
    <encoding>false</encoding>
    <assertions>true</assertions>
    <subresults>true</subresults>
    <responseData>false</responseData>
    <samplerData>false</samplerData>
    <xml>false</xml>
    <fieldNames>true</fieldNames>
    <responseHeaders>false</responseHeaders>
    <requestHeaders>false</requestHeaders>
    <responseDataOnError>false</responseDataOnError>
    <saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>
    <assertionsResultsToSave>0</assertionsResultsToSave>
    <bytes>true</bytes>
    <sentBytes>true</sentBytes>
    <url>true</url>
    <threadCounts>true</threadCounts>
    <idleTime>true</idleTime>
    <connectTime>true</connectTime>
  </value>
</objProp>'''), S('filename', filename)])


def view_tree(name='View Results Tree', enabled=True):
    n = summary_file('', name)
    n.gui = 'ViewResultsFullVisualizer'
    n.enabled = enabled
    return n


def backend_influx(url, application, measurement='jmeter', name='Backend Listener'):
    pairs = [('influxdbMetricsSender', 'org.apache.jmeter.visualizers.backend.influxdb.HttpMetricsSender'), ('influxdbUrl', url),
             ('application', application), ('measurement', measurement), ('summaryOnly', 'false'), ('samplersRegex', '.*'),
             ('percentiles', '90;95;99'), ('testTitle', application), ('eventTags', '')]
    return Node('BackendListener', 'BackendListenerGui', 'BackendListener', name, [
        _args('arguments', pairs), S('classname', 'org.apache.jmeter.visualizers.backend.influxdb.InfluxdbBackendListenerClient')])
