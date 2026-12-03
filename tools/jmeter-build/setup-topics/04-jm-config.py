# Setup 2.2: configure JMeter. Facts from the JMeter 5.6.3 user manual (get-started.html "Configuring JMeter" and
# "Full list of command-line options", properties_reference.html, functions.html for __P and __setProperty) and from the
# real files in apache-jmeter-5.6.3/bin (the header of jmeter.properties says it should not be modified, only
# user.properties). The Plugins Manager commands were checked by running PluginsManagerCMD.sh help with
# jmeter-plugins-manager 2.0 and cmdrunner 2.3 from Maven Central. The plan below ran for real with -q and -J options.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-config')
K = Kit()

K.code('merge', r'''
# JMeter loads property files in a fixed order. A later value replaces an earlier one.
# This copies that rule with Python dictionaries.
jmeter_properties = {"users": "1", "summariser.interval": "30"}
user_properties = {"users": "10"}
q_file = {"users": "20", "env": "test"}       # -q env-test.properties
command_line = {"users": "50"}                # -Jusers=50

props = {}
for name, source in [("jmeter.properties", jmeter_properties), ("user.properties", user_properties),
                     ("-q file", q_file), ("-J", command_line)]:
    props.update(source)
    print(f"after {name:17s} users = {props['users']}")
print("final:", props)
''')

K.code('P', r'''
# ${__P(name,default)} returns the property, or the default when it is not set.
def P(props, name, default=""):
    return props.get(name, default)

props = {"users": "4", "loops": "3"}
print("users:", P(props, "users", "2"))
print("loops:", P(props, "loops", "1"))
print("ramp :", P(props, "ramp", "1"), "(not set, default used)")
''')

K.code('save', r'''
# Results file settings live in jmeter.save.saveservice.* properties.
# Count how big a results file gets: about 100 bytes per CSV row, much more if response data is saved.
samples = 200 * 60 * 30          # 200 requests per second for 30 minutes
row_csv = 100                    # bytes, default CSV columns
row_xml_with_data = 5_000        # bytes, XML with the response body
print(f"samples: {samples:,}")
print(f"CSV        : {samples * row_csv / 1e6:,.0f} MB")
print(f"XML + data : {samples * row_xml_with_data / 1e9:,.1f} GB")
''')

ENV_FILE = '# env-test.properties: settings for the test environment\nenv=test\nhost=localhost\nusers=2\nloops=1\n'

CONFIG = J.plan('Configurable shop test', [
    J.variables([('host', '${__P(host,localhost)}'), ('port', '${__P(port,8080)}')]),
    J.defaults('${host}', '${port}'),
    J.cookies(),
    J.group('setUp: print settings', users=1, kind='SetupThreadGroup', kids=[
        J.jsr_sampler('Print settings', 'log.info("env=" + props.get("env") + " users=" + props.get("users") + " loops=" + props.get("loops") + " host=" + vars.get("host"))')]),
    J.group('Shoppers', users='${__P(users,1)}', ramp='${__P(ramp,1)}', loops='${__P(loops,1)}', kids=[
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')]),
        J.http('Product list', '/api/products', kids=[J.assert_text('Blue Pen')]),
        J.timer(300)])])

K.lesson('files', 'The settings files in the bin folder', f'''
{talk('JMeter keeps its settings in plain text files inside the bin folder. The biggest one is jmeter dot properties. It holds hundreds of settings, each with a comment that explains it. The first lines of that file say clearly that it should not be modified, because a new JMeter version will replace it and your changes would be lost. Instead, copy the line you want into user dot properties and change it there. Think of jmeter dot properties as the factory settings and user dot properties as your own settings on top.')}
{table(['File in bin', 'What it holds', 'Do you edit it'], [
    ['<code>jmeter.properties</code>', 'Every JMeter setting with its default and a comment', 'No. Copy the line to user.properties'],
    ['<code>user.properties</code>', 'Your own changes. Loaded after jmeter.properties', 'Yes'],
    ['<code>system.properties</code>', 'Java system properties, for example SSL or proxy settings', 'Only when needed'],
    ['<code>saveservice.properties</code>', 'How test plans and results are saved as XML', 'No'],
    ['<code>reportgenerator.properties</code>', 'Defaults of the HTML dashboard report, like Apdex limits', 'Copy changes to user.properties'],
    ['<code>log4j2.xml</code>', 'Logging levels and where jmeter.log is written', 'Sometimes'],
    ['<code>setenv.sh</code> or <code>setenv.bat</code>', 'Your own Java memory and options (you create it)', 'Yes, see Setup 1.1']])}
{show('The first lines of bin/jmeter.properties (JMeter 5.6.3)', """################################################################################
#
#                      THIS FILE SHOULD NOT BE MODIFIED
#
# This avoids having to re-apply the modifications when upgrading JMeter
# Instead only user.properties should be modified:
# 1/ copy the property you want to modify to user.properties from jmeter.properties
# 2/ Change its value there
#
################################################################################""", lang='properties')}
{steps('Change a setting the safe way', [
    'Open <code>bin/jmeter.properties</code> in a text editor and search for the setting, for example <code>summariser.interval</code>.',
    'Read the comment above it. A line that starts with <code>#</code> is switched off and shows the default.',
    'Copy the line into <code>bin/user.properties</code> and remove the <code>#</code>, for example <code>summariser.interval=10</code>.',
    'Save and restart JMeter. Properties are read only when JMeter starts.'])}
{gotcha('Editing jmeter.properties works today but disappears when you unzip a new JMeter. Keep all your changes in user.properties, and keep a copy of that file in Git with your test plans.')}
''', kw=['jmeter.properties', 'user.properties', 'system.properties', 'saveservice.properties', 'reportgenerator.properties', 'log4j2.xml', 'bin folder', 'configuration'])

K.lesson('order', 'Which value wins: the loading order', f'''
{talk('The same property can be set in many places. JMeter reads them in a fixed order and a later value replaces an earlier one. First it reads jmeter dot properties, or another file you give with dash p. Then it sets up logging. Then it reads user dot properties and system dot properties. Last, it handles the other command line options: extra property files with dash q, and single properties with dash capital J. So a value typed on the command line always wins. Try it in the animation: set users in each place and press Play.')}
{viz('jmprops')}
{steps('The order from the JMeter user manual', [
    '<code>-p propfile</code>: if given, this file is used instead of jmeter.properties.',
    '<code>jmeter.properties</code> (or the -p file) is loaded.',
    '<code>-j logfile</code>: logging is set up.',
    '<code>user.properties</code> is loaded.',
    '<code>system.properties</code> is loaded.',
    'All other command line options are processed: <code>-q</code> extra files, then <code>-J</code>, <code>-G</code>, <code>-D</code> single values.'])}
{run('merge')}
{note('user.properties is found in the current folder first, then in the bin folder. That is why running jmeter from inside your project folder can pick up a user.properties that sits there.', 'tip')}
''', kw=['property precedence', 'loading order', '-p propfile', '-q addprop', '-J', 'override'])

K.lesson('cli', 'Command line options for settings', f'''
{talk('Most settings can be changed for one run without touching any file. Dash capital J sets a JMeter property, like dash J users equals 50. Dash capital G sets a global property that is also sent to remote servers in distributed tests. Dash capital D sets a Java system property. Dash q adds a whole property file, which is handy for one file per environment, such as test, staging and production. Dash capital L changes the log level for one part of JMeter. Dash j names the log file. Here are the ones you will use every week.')}
{table(['Option', 'Long form', 'What it does', 'Example'], [
    ['<code>-J</code>', '<code>--jmeterproperty</code>', 'Set one JMeter property', '<code>-Jusers=50</code>'],
    ['<code>-G</code>', '<code>--globalproperty</code>', 'Set a property on the remote servers too', '<code>-Gusers=50</code>'],
    ['<code>-D</code>', '<code>--systemproperty</code>', 'Set a Java system property', '<code>-Dhttps.proxyHost=proxy.local</code>'],
    ['<code>-q</code>', '<code>--addprop</code>', 'Load an extra property file', '<code>-q env-test.properties</code>'],
    ['<code>-p</code>', '<code>--propfile</code>', 'Use this file instead of jmeter.properties', '<code>-p my.properties</code>'],
    ['<code>-S</code>', '<code>--systemPropertyFile</code>', 'Load an extra system property file', '<code>-S sys.properties</code>'],
    ['<code>-L</code>', '<code>--loglevel</code>', 'Log level, for all or one category', '<code>-Ljmeter.util=DEBUG</code>'],
    ['<code>-j</code>', '<code>--jmeterlogfile</code>', 'Name of the run log', '<code>-j run1.log</code>'],
    ['<code>-H -P</code>', '<code>--proxyHost --proxyPort</code>', 'Send traffic through a company proxy', '<code>-H proxy.local -P 3128</code>'],
    ['<code>-f</code>', '<code>--forceDeleteResultFile</code>', 'Delete old results and report folder first', '<code>-f</code>']])}
{term(['$ jmeter -n -t shop.jmx -l results.jtl -q env-test.properties -Jusers=4 -Jloops=3', '$ jmeter -n -t shop.jmx -l results.jtl -Ljmeter.protocol.http=DEBUG -j debug.log', '$ jmeter -?          (prints every option)'], 'Typical runs')}
''', kw=['command line options', '-J', '-G', '-D', '-q', '-L', '-j', 'proxy', '-f'])

K.lesson('P', 'Make a plan configurable with __P', f'''
{talk('A test plan with 5 users typed into the thread group is stuck at 5 users. A good plan reads its numbers from properties instead. The function dollar brace underscore underscore P, with a name and a default, returns the property value, or the default when nobody set it. Put it in the thread group fields, and the same plan runs with 1 user on your laptop and 500 users on the load machine, only by changing dash J on the command line. Below is a real plan built this way. It was run with an environment file env-test dot properties that says 2 users and 1 loop, and with dash J users equals 4 and dash J loops equals 3 on the command line. Look at the log line printed by the setUp thread: the command line won, while env and host came from the file.')}
{cfg('Thread Group fields that read properties', [
    ('Number of Threads (users)', '${__P(users,1)}', 'Property users, or 1 when it is not set'),
    ('Ramp-up period (seconds)', '${__P(ramp,1)}', 'Property ramp, or 1'),
    ('Loop Count', '${__P(loops,1)}', 'Property loops, or 1'),
    ('HTTP Request Defaults, Server Name', '${host}', 'A variable filled from ${__P(host,localhost)}')])}
{jplan('config', 'A plan that reads its settings from properties', CONFIG, notes=[
    ('User Defined Variables', 'host and port read from properties, with localhost and 8080 as defaults.'),
    ('HTTP Request Defaults', 'Uses ${host} and ${port}, so one switch moves the whole test to another server.'),
    ('setUp: print settings', 'A JSR223 Sampler in a setUp Thread Group writes the values it sees to jmeter.log.'),
    ('Shoppers', 'Threads, ramp-up and loops all come from __P.')],
    args=('-q', 'env-test.properties', '-Jusers=4', '-Jloops=3'), extra_files={'env-test.properties': ENV_FILE})}
{run('P')}
{deep('__P, __property and __setProperty', '<p><code>${__P(name,default)}</code> is the short form for reading a property. <code>${__property(name,var,default)}</code> does the same and can also copy the value into a variable named var. <code>${__setProperty(name,value)}</code> sets a property while the test runs, which is how one thread can hand a value to every other thread. In Groovy scripts the same store is reached with <code>props.get("name")</code> and <code>props.put("name", "value")</code>.</p>')}
''', kw=['__P', '__property', '__setProperty', 'configurable plan', 'environment file', 'parameterise threads'])

K.lesson('vars', 'Properties against variables', f'''
{talk('People mix these two up all the time, so here is the rule. A property lives in one place for the whole JMeter, and every thread sees the same value. A variable lives inside one thread. When a thread saves a login token in a variable, only that thread can read it, which is exactly what you want because every user has a different token. Variables come from User Defined Variables, CSV files, extractors and scripts, and you read them with dollar brace name. Properties come from files and the command line, and you read them with underscore underscore P. In the animation, choose whether thread 1 changes a variable or a property and watch who sees the change.')}
{viz('jmvars')}
{table(['', 'Variable', 'Property'], [
    ['Belongs to', 'One thread (one virtual user)', 'The whole JMeter process'],
    ['Read it with', '<code>${name}</code> or <code>vars.get("name")</code>', '<code>${__P(name)}</code> or <code>props.get("name")</code>'],
    ['Set it with', 'User Defined Variables, CSV Data Set, extractors, <code>vars.put</code>', 'Property files, <code>-J</code>, <code>__setProperty</code>, <code>props.put</code>'],
    ['Good for', 'Tokens, ids, CSV rows, anything per user', 'Host, users, duration, a value shared by all'],
    ['Value type', 'Text (vars.putObject stores any object)', 'Text in files, any object in props.put']])}
{gotcha('User Defined Variables are read once at the start, before threads begin. A function like ${__Random(1,10)} in them is worked out one time and the same value is shared by every thread. Put random values in the sampler itself instead.')}
''', kw=['properties vs variables', 'vars', 'props', 'thread scope', 'User Defined Variables'])

K.lesson('save', 'Results file and log settings', f'''
{talk('Two more groups of settings matter on day one. The first decides what goes into the results file. JMeter writes CSV by default with the time stamp, elapsed time, label, response code, success flag, bytes, latency and connect time for each sample. Response bodies are not saved, which keeps the file small. If you need an extra variable in each row, list it in sample underscore variables. The second group is logging. JMeter writes jmeter dot log next to where you start it, at INFO level, and the GUI shows it under Options, Log Viewer, or when you click the warning triangle in the top right corner.')}
{cfg('Useful results file properties (put them in user.properties)', [
    ('jmeter.save.saveservice.output_format', 'csv', 'csv (default) or xml. CSV is far smaller'),
    ('jmeter.save.saveservice.response_data', 'false', 'true saves every response body. Only for debugging'),
    ('jmeter.save.saveservice.url', 'true', 'Save the URL of each sample'),
    ('jmeter.save.saveservice.timestamp_format', 'ms', 'ms (epoch milliseconds) or a date pattern'),
    ('sample_variables', 'SESSION_ID,REFERENCE', 'Add these variables as extra columns'),
    ('summariser.interval', '30', 'Seconds between the summary lines printed in CLI mode')])}
{run('save')}
{table(['To see more logging', 'How'], [
    ['For one run', '<code>jmeter -n -t plan.jmx -l r.jtl -Ljmeter.protocol.http=DEBUG</code>'],
    ['Always', 'Edit <code>bin/log4j2.xml</code>: the Root logger is at level info'],
    ['In the GUI', 'Options, Log Viewer. Or Options, Log Level, then pick a level'],
    ['Inside a script', '<code>log.info("token=" + vars.get("token"))</code> writes to jmeter.log']])}
{note('Before a long test, work out how big the results file will be. Saving response data at high load can fill a disk in minutes and slow JMeter down.', 'warn')}
''', kw=['results file', 'saveservice', 'csv', 'jtl', 'sample_variables', 'summariser', 'jmeter.log', 'log level', 'Log Viewer'])

K.lesson('plugins', 'Install plugins with the Plugins Manager', f'''
{talk('JMeter can do much more with plugins, for example the Concurrency Thread Group used in later chapters. The community Plugins Manager installs them for you. It is one jar file that goes into lib slash ext. After a restart, a new item Plugins Manager appears in the Options menu, where you tick plugins and click Apply Changes and Restart JMeter. On a server without a screen, use the command line version. It needs a helper jar called cmdrunner in the lib folder. One command creates the script PluginsManagerCMD in bin, and then you can install plugins by their id. Install only plugins you need, because every one is more code that can break when you upgrade.')}
{steps('Install the Plugins Manager (GUI)', [
    'Download <code>jmeter-plugins-manager-2.0.jar</code> from the Plugins Manager page or from Maven Central (group kg.apc).',
    'Copy it to <code>lib/ext</code> inside your JMeter folder.',
    'Restart JMeter. Open Options, <b>Plugins Manager</b>.',
    'In the Available Plugins tab tick a plugin, for example Custom Thread Groups, then click <b>Apply Changes and Restart JMeter</b>.'])}
{term(['$ cd apache-jmeter-5.6.3', '$ curl -o lib/cmdrunner-2.3.jar https://repo1.maven.org/maven2/kg/apc/cmdrunner/2.3/cmdrunner-2.3.jar',
       '$ curl -o lib/ext/jmeter-plugins-manager-2.0.jar https://repo1.maven.org/maven2/kg/apc/jmeter-plugins-manager/2.0/jmeter-plugins-manager-2.0.jar',
       '$ java -cp lib/ext/jmeter-plugins-manager-2.0.jar org.jmeterplugins.repository.PluginManagerCMDInstaller',
       '$ bin/PluginsManagerCMD.sh help',
       "Options for tool 'PluginManagerCMD': <command> <paramstr>  where <command> is one of: help, status, available, upgrades, install, install-all-except, install-for-jmx, uninstall.",
       '$ bin/PluginsManagerCMD.sh install jpgc-casutg',
       '$ bin/PluginsManagerCMD.sh install-for-jmx my-plan.jmx'], 'Plugins Manager on the command line (Linux and macOS, use the .bat file on Windows)')}
{table(['Command', 'What it does'], [
    ['<code>status</code>', 'List installed plugins and versions'],
    ['<code>available</code>', 'List plugins you can install'],
    ['<code>upgrades</code>', 'List plugins with a newer version'],
    ['<code>install id1,id2</code>', 'Install plugins by id, for example jpgc-casutg'],
    ['<code>install-for-jmx plan.jmx</code>', 'Read a plan and install every plugin it uses'],
    ['<code>uninstall id</code>', 'Remove a plugin']])}
{note('The commands that install or list plugins download the plugin list from jmeter-plugins.org, so the machine needs internet access or a proxy (set it with -Dhttps.proxyHost and -Dhttps.proxyPort in JVM_ARGS). On a locked down machine, copy the jars from Maven Central into lib/ext by hand.', 'tip')}
{gotcha('A plan that uses a plugin element will not open on a JMeter without that plugin. Run install-for-jmx in your CI job before the test, or bake the plugins into your Docker image.')}
''', kw=['plugins', 'Plugins Manager', 'lib/ext', 'cmdrunner', 'PluginsManagerCMD', 'install-for-jmx', 'jpgc-casutg', 'Maven Central'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner types numbers straight into the thread group. A student moves them to properties with underscore underscore P. A professional keeps one property file per environment and passes it with dash q. An expert keeps user dot properties, the plugin list and the plans together in Git, so any machine can run the same test the same way.')}
{ladder(
    '<p>Change a setting in user.properties, not jmeter.properties.</p>',
    '<p>Read users, ramp-up and loops with ${__P(name,default)}. Know variables from properties.</p>',
    '<p>One property file per environment with -q, -J for one run, results file settings sized for the test.</p>',
    '<p>Plans, user.properties and plugins pinned in Git and installed by CI, identical on every load machine.</p>')}
{grow('Copy one setting into user.properties.', 'Make your first plan read -Jusers.', 'Create env-test and env-staging property files.')}
''', kw=['beginner', 'expert', 'configuration as code'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Never edit jmeter.properties</b>. Copy the line to user.properties.',
    '<b>Order</b>: jmeter.properties (or -p), user.properties, system.properties, then -q, -J, -G, -D. Later wins.',
    '<b>__P</b>: <code>${__P(users,1)}</code> reads a property with a default. Run with <code>-Jusers=50</code>.',
    '<b>Variables</b> belong to one thread. <b>Properties</b> are shared by all threads.',
    '<b>Results</b>: CSV, no response data, add columns with sample_variables. Logs in jmeter.log.',
    '<b>Plugins</b>: jmeter-plugins-manager jar in lib/ext, or PluginsManagerCMD install on servers.'],
    'Building test plans 3.1: thread groups in depth.')}
{files('Two tasks: merge property sources and resolve __P.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Where should you put your own JMeter settings?', ['bin/jmeter.properties', 'bin/user.properties', 'lib/ext', 'The test plan name'], 1, 'Not the factory file.', 'jmeter.properties says it should not be modified.')
K.quiz('e', 'Which option sets one JMeter property for one run?', ['-n', '-J', '-t', '-l'], 1, 'J for JMeter property.', 'For example -Jusers=50.')
K.quiz('e', 'What does ${__P(users,1)} return when users is not set?', ['0', '1', 'An error', 'users'], 1, 'The default.', 'The second argument is the default.')
K.quiz('m', 'users=10 in user.properties and -Jusers=50 on the command line. Which value is used?', ['10', '50', '60', 'The first one read'], 1, 'Command line options come last.', 'Later values override earlier ones.')
K.quiz('m', 'A login token saved by thread 3 in a variable is visible to', ['All threads', 'Only thread 3', 'Only the setUp thread', 'Remote servers'], 1, 'Variables are per thread.', 'Properties are shared.')
K.quiz('m', 'What does -q env-test.properties do?', ['Quits after the test', 'Loads an extra property file', 'Runs quietly', 'Queues the test'], 1, 'Add props.', 'Good for one file per environment.')
K.quiz('m', 'Where does the Plugins Manager jar go?', ['bin', 'lib/ext', 'extras', 'The test plan folder'], 1, 'Extensions folder.', 'Restart JMeter after copying it.')
K.quiz('h', 'Why is -G different from -J?', ['It is the same', '-G properties are also sent to remote servers in distributed tests', '-G sets Java options', '-G is for GUI mode'], 1, 'Global.', 'Used with remote load generators.')
K.quiz('h', '${__Random(1,10)} in User Defined Variables gives', ['A new value for every request', 'One value worked out at the start and shared by all threads', 'An error', 'A value per loop'], 1, 'UDV is processed once.', 'Put random functions in samplers instead.')
K.quiz('h', 'Your CI machine cannot open a plan that uses the Concurrency Thread Group. A good fix is', ['Delete the element', 'Run PluginsManagerCMD install-for-jmx plan.jmx before the test, or ship the jars in the image', 'Use the GUI', 'Use -n twice'], 1, 'Install what the plan needs.', 'install-for-jmx reads the plan.')
K.quiz('x', 'Interview: how do you run the same JMeter plan against test and staging with different loads?', ['Copy the plan and edit numbers', 'Read host, users and duration with __P, keep one property file per environment, and run with -q env.properties plus -J overrides', 'Change jmeter.properties each time', 'Use different JMeter versions'], 1, 'Parameterise with properties.', 'One plan, many environments.')

K.calc('e', 'Plan reads ${__P(users,2)}. No property set. Users?', '2', 'Default.', ['users is not set.', 'So the default is used.', eq('2 users')], check=2)
K.calc('e', '-Jusers=20 -Jloops=5 and 3 samplers. Samples?', '300', 'Multiply.', ['20 &times; 5 = 100.', '&times; 3.', eq('300 samples')], check=300)
K.calc('m', 'users is 10 in user.properties, 30 in a -q file, not on the command line. Users?', '30', 'Later wins.', ['user.properties gives 10.', '-q is read later and gives 30.', eq('30 users')], check=30)
K.calc('m', 'summariser.interval=10 and a 5 minute test. About how many summary lines?', '30', 'Seconds over interval.', ['5 minutes = 300 s.', '300 / 10.', eq('30 lines')], check=30)
K.calc('h', '100 requests per second for 1 hour, 120 bytes per CSV row. Results file size in MB?', '43.2', 'Rows times bytes.', ['Rows: 100 &times; 3,600 = 360,000.', '&times; 120 bytes = 43,200,000.', eq('43.2 MB')], check=43.2)
K.calc('h', 'Same test saving response data of 4,000 bytes per row extra. Size in GB? 2 decimals.', '1.48', 'Add the body.', ['Per row: 120 + 4,000 = 4,120 bytes.', '&times; 360,000 = 1,483,200,000 bytes.', eq('1.48 GB')], check=1.48)

K.assign('merge', 'm', 'Which value wins?',
         '<p>Write <code>resolve(sources)</code>. sources is a list of dictionaries in the order JMeter reads them. Return one dictionary where a later value replaces an earlier one.</p>',
         '''
def resolve(sources):
    # your code here
    pass
''', [('resolve([{"users": "1"}, {"users": "10"}, {"users": "50"}])', {'users': '50'}),
      ('resolve([{"a": "1", "b": "2"}, {"b": "3"}])', {'a': '1', 'b': '3'}),
      ('resolve([])', {})],
         '''
def resolve(sources):
    out = {}
    for s in sources:
        out.update(s)
    return out
''', 'Start empty and update with each source in order.', '<p>This is the rule behind jmeter.properties, user.properties, -q and -J.</p>')
K.assign('fnP', 'm', 'Write __P',
         '<p>Write <code>P(props, text)</code>. text looks like <code>${__P(name,default)}</code> or <code>${__P(name)}</code>. Return the property value, or the default, or an empty string when there is no default.</p>',
         '''
def P(props, text):
    # your code here
    pass
''', [('P({"users": "4"}, "${__P(users,1)}")', '4'), ('P({}, "${__P(users,1)}")', '1'), ('P({}, "${__P(host)}")', ''),
      ('P({"host": "shop.local"}, "${__P(host,localhost)}")', 'shop.local')],
         '''
def P(props, text):
    inner = text[len("${__P("):-2]
    name, _, default = inner.partition(",")
    return props.get(name, default)
''', 'Cut away the wrapper, then split once on the comma.', '<p>JMeter does the same when it sees the function in a field.</p>')

K.must('Files', 'Never edit jmeter.properties. Copy the line to user.properties. system.properties for Java settings, log4j2.xml for logging.')
K.must('Order', 'jmeter.properties (or -p), user.properties, system.properties, then -q, -J, -G, -D. The later value wins.')
K.must('__P', '${__P(name,default)} reads a property. Use it for users, ramp-up, loops, host and duration. Pass -Jname=value.')
K.must('Scope', 'Variables are per thread (${name}, vars). Properties are shared by all threads (__P, props).')
K.must('Plugins', 'jmeter-plugins-manager jar in lib/ext. PluginsManagerCMD install, install-for-jmx, status for servers and CI.')

T = K.topic(
    slug='jm-config', topic='jm-config', step=(2, 'Your first plan and settings', 'jm-s2', 'Build and run a real test plan, then learn how JMeter is configured.', 'Setup and first plan'),
    title='Configure JMeter: properties, variables, logs and plugins', short='Properties, variables and plugins', badge='2.2', minutes=40,
    lead='Learn where JMeter keeps its settings, which value wins when the same property is set twice, how to make a plan read its numbers from the command line, how variables differ from properties, and how to install plugins.',
    desc='JMeter configuration, jmeter.properties, user.properties, system.properties, -J, -G, -D, -q, -p, -L, __P, __property, __setProperty, properties vs variables, vars, props, saveservice, sample_variables, summariser, jmeter.log, Log Viewer, Plugins Manager, PluginsManagerCMD, lib/ext',
    summary='Configure JMeter safely and make test plans read their settings from properties.',
    keywords=['user.properties', '__P', '-J', 'properties vs variables', 'Plugins Manager'],
    recap='<p>Keep changes in user.properties, read numbers with ${__P(name,default)}, pass them with -J or a -q file, and install plugins into lib/ext.</p>',
    added='2026-12-03')
