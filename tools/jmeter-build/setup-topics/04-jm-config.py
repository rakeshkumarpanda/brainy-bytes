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
<h3>The switches in a new house</h3>
<p>You move into a new house. The electrician has set everything: how long the light in the stairwell stays on, at what temperature the heating comes on. In the cellar there is a large cabinet with hundreds of small screws. On the door hangs a sign: &ldquo;Please do not turn anything in here. When the installation is renewed, everything is set back.&rdquo;</p>
<p>But next to it there is a small box that belongs to you. What you set there applies, and it is not touched by any fitter.</p>
<p>With JMeter the large cabinet is called jmeter.properties, and your small box is user.properties. Both are ordinary text files in the folder bin.</p>
{table(['File in bin', 'What it holds', 'Do you edit it'], [
    ['<code>jmeter.properties</code>', 'Every JMeter setting with its default and a comment', 'No. Copy the line to user.properties'],
    ['<code>user.properties</code>', 'Your own changes. Loaded after jmeter.properties', 'Yes'],
    ['<code>system.properties</code>', 'Java system properties, for example SSL or proxy settings', 'Only when needed'],
    ['<code>saveservice.properties</code>', 'How test plans and results are saved as XML', 'No'],
    ['<code>reportgenerator.properties</code>', 'Defaults of the HTML dashboard report, like Apdex limits', 'Copy changes to user.properties'],
    ['<code>log4j2.xml</code>', 'Logging levels and where jmeter.log is written', 'Sometimes'],
    ['<code>setenv.sh</code> or <code>setenv.bat</code>', 'Your own Java memory and options (you create it)', 'Yes, see Setup 1.1']])}
<h3>Reading the sign on the door</h3>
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
<p>It could hardly be said more clearly. &ldquo;This file should not be modified.&rdquo; And yet it is the most frequent mistake of all. Somebody finds a tip on the internet, &ldquo;Set this value to 10 in jmeter.properties,&rdquo; does it, and it works. A year later a colleague unpacks a new version, and all the reports suddenly look different. Nobody knows why, since nobody wrote down that a screw had been turned.</p>
<p>If all the changes are in user.properties, you can see them at a glance. Usually it is no more than ten lines. When you change to a new version, you take the ten lines with you.</p>
{steps('Change a setting the safe way', [
    'Open <code>bin/jmeter.properties</code> in a text editor and search for the setting, for example <code>summariser.interval</code>.',
    'Read the comment above it. A line that starts with <code>#</code> is switched off and shows the default.',
    'Copy the line into <code>bin/user.properties</code> and remove the <code>#</code>, for example <code>summariser.interval=10</code>.',
    'Save and restart JMeter. Properties are read only when JMeter starts.'])}
<h3>An example with one single line</h3>
<p>Let us go through the four steps with a real wish. During a run JMeter prints a line every 30 seconds saying how far it is. With a test of two minutes this is too seldom. You would like to have it every 10 seconds.</p>
<p>You open jmeter.properties, but only in order to read. You search for &ldquo;summariser&rdquo;. You find a line with a # in front of it: #summariser.interval=30. The # means that this line is asleep. It only shows you what applies if nobody says anything.</p>
<p>You copy the line into user.properties, take away the #, and turn the 30 into a 10. Save. Start again. This is it. In future you will do this with every setting, and it always takes one minute.</p>
{gotcha('Editing jmeter.properties works today but disappears when you unzip a new JMeter. Keep all your changes in user.properties, and keep a copy of that file in Git with your test plans.')}
''', kw=['jmeter.properties', 'user.properties', 'system.properties', 'saveservice.properties', 'reportgenerator.properties', 'log4j2.xml', 'bin folder', 'configuration'])

K.lesson('order', 'Which value wins: the loading order', f'''
<h3>Who has the last word about the heating</h3>
<p>In a rented house the manufacturer has set the heating to 19 degrees. The landlord turned it to 20. You have turned it to 21 in your flat. And now your grandmother is visiting, goes to the radiator and turns it to 24, for this evening.</p>
<p>How warm is it? 24. Whoever was the last one there has the last word. And tomorrow, when grandmother has gone, it is 21 again.</p>
<p>JMeter reads its settings in the same way, from the general to the particular. First the manufacturer, then your file, then what is said for this one run.</p>
{viz('jmprops')}
<h3>Try to win</h3>
<p>In the animation you can enter the number of users in three places. At the start the manufacturer has nothing, your file says 10, and the command says 50. It is 50. The last one wins.</p>
<p>Now delete the 50. It is 10. Then delete the 10 as well, and leave everything empty. It is 1. Where does this one come from? It is written in the plan itself, in the round brackets: __P(users,1). It is the emergency setting for the case that nobody has said anything at all. It is not the strongest voice but the weakest. Many people believe the opposite, because it is in the plan and the plan is so important.</p>
{steps('The order from the JMeter user manual', [
    '<code>-p propfile</code>: if given, this file is used instead of jmeter.properties.',
    '<code>jmeter.properties</code> (or the -p file) is loaded.',
    '<code>-j logfile</code>: logging is set up.',
    '<code>user.properties</code> is loaded.',
    '<code>system.properties</code> is loaded.',
    'All other command line options are processed: <code>-q</code> extra files, then <code>-J</code>, <code>-G</code>, <code>-D</code> single values.'])}
{run('merge')}
<h3>Four files and a winner</h3>
<p>The program puts four of them on top of each other. After jmeter.properties it is 1, after user.properties 10, after the additional file 20, after the command line 50. In the last line is the result: users 50, the interval 30, env &ldquo;test&rdquo;.</p>
<p>Look at the last two. The interval comes from the first file, and env from the third. So it is not one file that wins but each single setting for itself. It is like with four transparent sheets lying on top of each other. You look from above. Where the top sheet has nothing, you see through to the one below.</p>
{note('user.properties is found in the current folder first, then in the bin folder. That is why running jmeter from inside your project folder can pick up a user.properties that sits there.', 'tip')}
<h3>What you do when a value is wrong</h3>
<p>You start a test and it has 20 users and not 50. Go through the sheets from the top. Is it in the command, and spelled correctly? -Jusers=50 and not -J users=50 and not -jusers=50. The small j has a completely different meaning: it determines the name of the log file. Is there an additional file? What is in user.properties? With this order you find it within two minutes.</p>
''', kw=['property precedence', 'loading order', '-p propfile', '-q addprop', '-J', 'override'])

K.lesson('cli', 'Command line options for settings', f'''
<h3>A slip of paper for today</h3>
<p>Grandmother does not call the heating engineer. She turns the knob. For everything that only applies to this one run there are knobs on the command line.</p>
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
<h3>The four that you really need</h3>
<p>-J sets one single value. This is the one that you will use nearly every day.</p>
<p>-q takes a whole file with values. This is a good habit for different places: a file for the test environment, one for the rehearsal, one for the real thing. In each there is the address, the number of users, the duration. In the command there is then only the name of the file, and nobody can mix up an address with a number of users from elsewhere.</p>
<p>-L makes JMeter more talkative, for a certain topic. When a request does not do what it should, then with -Ljmeter.protocol.http=DEBUG you get to know every detail about it. But only with one user. With 500 the notes would be larger than the test.</p>
<p>-j gives the diary a name. If you run three tests one after another, they otherwise all write into the same jmeter.log, and in the evening you no longer know which line belongs to which.</p>
{term(['$ jmeter -n -t shop.jmx -l results.jtl -q env-test.properties -Jusers=4 -Jloops=3', '$ jmeter -n -t shop.jmx -l results.jtl -Ljmeter.protocol.http=DEBUG -j debug.log', '$ jmeter -?          (prints every option)'], 'Typical runs')}
<h3>Reading the first command aloud</h3>
<p>jmeter -n -t shop.jmx -l results.jtl -q env-test.properties -Jusers=4 -Jloops=3</p>
<p>&ldquo;Without a window. The test is in shop.jmx. Write the results into results.jtl. Take the settings for the test environment. But today with 4 users and 3 rounds.&rdquo;</p>
<p>If you can read a command as a sentence, you can also write it. And it is a complete description of the experiment. Copy it into your report. Then anybody can repeat it a year later. With a test that somebody clicked together in the window this is not possible.</p>
''', kw=['command line options', '-J', '-G', '-D', '-q', '-L', '-j', 'proxy', '-f'])

K.lesson('P', 'Make a plan configurable with __P', f'''
<h3>A recipe for &ldquo;n&rdquo; people</h3>
<p>In a cookery book it says, &ldquo;For 4 people: 400 g of rice.&rdquo; If you cook for seven, you have to work it out and write it down. In a better one it says, &ldquo;100 g of rice per person.&rdquo; Now it is right for everybody.</p>
<p>A plan in which &ldquo;5&rdquo; is written in the field for the number of users is the first kind. A plan in which ${{__P(users,1)}} is written there is the second. It reads, &ldquo;Take what somebody has given as users. If nobody has said anything, take 1.&rdquo;</p>
{cfg('Thread Group fields that read properties', [
    ('Number of Threads (users)', '${__P(users,1)}', 'Property users, or 1 when it is not set'),
    ('Ramp-up period (seconds)', '${__P(ramp,1)}', 'Property ramp, or 1'),
    ('Loop Count', '${__P(loops,1)}', 'Property loops, or 1'),
    ('HTTP Request Defaults, Server Name', '${host}', 'A variable filled from ${__P(host,localhost)}')])}
<h3>Why the emergency setting should be small</h3>
<p>After the comma comes the value for the case that nobody says anything. Take a small one, 1 or 2. Imagine that a new colleague opens the plan, does not know anything about properties, and simply presses the green arrow. With 1 nothing happens. With 500 they have just set off a load test, perhaps against the wrong server. A safety catch should be on when nobody is thinking about it.</p>
{jplan('config', 'A plan that reads its settings from properties', CONFIG, notes=[
    ('User Defined Variables', 'host and port read from properties, with localhost and 8080 as defaults.'),
    ('HTTP Request Defaults', 'Uses ${host} and ${port}, so one switch moves the whole test to another server.'),
    ('setUp: print settings', 'A JSR223 Sampler in a setUp Thread Group writes the values it sees to jmeter.log.'),
    ('Shoppers', 'Threads, ramp-up and loops all come from __P.')],
    args=('-q', 'env-test.properties', '-Jusers=4', '-Jloops=3'), extra_files={'env-test.properties': ENV_FILE})}
<h3>A run with two opinions</h3>
<p>In this run two voices contradict each other. The file env-test.properties says 2 users and 1 round. The command says 4 and 3. Look at the line from the log:</p>
<p>&ldquo;env=test users=4 loops=3 host=localhost&rdquo;</p>
<p>For users and loops the command has won. For env and host it did not say anything, so the file counts. The transparent sheets once more.</p>
<p>Then do the check. 4 users × 3 rounds × 2 requests = 24. In the output it says 24 for the second line and 25 altogether. Who is the 25th? &ldquo;Print settings&rdquo;, the small script at the beginning which wrote the line into the log. It took 566 ms, since the script language had to wake up first. And because it is so slow, it pulls the average of everything up from 22 to 43. Whoever only looks at the last line would think that the shop is twice as slow as it is. So look at the rows and not at the total.</p>
{run('P')}
<h3>The third line</h3>
<p>&ldquo;ramp: 1 (not set, default used)&rdquo;. Nobody had said anything about the ramp. The emergency setting applied. This is fine as long as you know about it. This is precisely why it is such a good idea to have the settings written into the log at the start of each test. Three weeks later nobody remembers whether it was 1 or 60.</p>
{deep('__P, __property and __setProperty', '<p><code>${__P(name,default)}</code> is the short form for reading a property. <code>${__property(name,var,default)}</code> does the same and can also copy the value into a variable named var. <code>${__setProperty(name,value)}</code> sets a property while the test runs, which is how one thread can hand a value to every other thread. In Groovy scripts the same store is reached with <code>props.get("name")</code> and <code>props.put("name", "value")</code>.</p>')}
''', kw=['__P', '__property', '__setProperty', 'configurable plan', 'environment file', 'parameterise threads'])

K.lesson('vars', 'Properties against variables', f'''
<h3>The notice board and the pocket</h3>
<p>30 pupils go on an excursion. On the notice board in the bus it says, &ldquo;Return: 17:30.&rdquo; There is one board, and everybody sees the same. If the teacher crosses it out and writes 18:00, it is 18:00 for all of them.</p>
<p>In addition each child has a slip in their pocket with the number of their locker. Everybody&rsquo;s slip has the same heading, &ldquo;My locker&rdquo;, and on each there is a different number. If Lena crosses out her number, nothing changes for Ben.</p>
<p>The board is a property. The slip in the pocket is a variable.</p>
{viz('jmvars')}
<h3>Who notices anything</h3>
<p>In the animation three users are running, and the first one changes something. First it is a variable with the name cart. Only user 1 has the C-9 now. With the other two the pocket is still empty. This is right, since it is his basket.</p>
<p>Then take the second suggestion, a property. Now everybody sees the C-9. With a basket this would be a disaster. All three would put their things into the same one.</p>
<p>And change it to the third possibility, __setProperty. It is the same as the second, only written differently, as a function and not as a line in a script.</p>
{table(['', 'Variable', 'Property'], [
    ['Belongs to', 'One thread (one virtual user)', 'The whole JMeter process'],
    ['Read it with', '<code>${name}</code> or <code>vars.get("name")</code>', '<code>${__P(name)}</code> or <code>props.get("name")</code>'],
    ['Set it with', 'User Defined Variables, CSV Data Set, extractors, <code>vars.put</code>', 'Property files, <code>-J</code>, <code>__setProperty</code>, <code>props.put</code>'],
    ['Good for', 'Tokens, ids, CSV rows, anything per user', 'Host, users, duration, a value shared by all'],
    ['Value type', 'Text (vars.putObject stores any object)', 'Text in files, any object in props.put']])}
<h3>A question that decides it</h3>
<p>Ask yourself: &ldquo;Would it be a problem if everybody had the same?&rdquo; With the address of the server, no. A property. With a password or an order number, yes. A variable.</p>
<p>There are cases in between. At the beginning of the test one user signs in and gets a pass which everybody is supposed to use. They have it in their pocket as a variable, and nobody else can see it. So it has to be pinned to the board. With __setProperty this is one line. This is the most frequent reason why somebody wonders, &ldquo;But I have saved it, why is it empty?&rdquo; It is in somebody else&rsquo;s pocket.</p>
{gotcha('User Defined Variables are read once at the start, before threads begin. A function like ${__Random(1,10)} in them is worked out one time and the same value is shared by every thread. Put random values in the sampler itself instead.')}
<h3>The dice that is only thrown once</h3>
<p>The box above describes a trap that is worth thinking about. You write in User Defined Variables: number = ${{__Random(1,10)}}, and expect that everybody gets a different number. All of them get a 7. In each round.</p>
<p>The reason is the moment. The list is read once, before the first user comes through the door. The dice is thrown once, a 7, and this 7 is then copied into each pocket. If each of them is to throw for themselves, the dice has to lie where the user passes by each time, so in the request itself.</p>
''', kw=['properties vs variables', 'vars', 'props', 'thread scope', 'User Defined Variables'])

K.lesson('save', 'Results file and log settings', f'''
<h3>The diary and the logbook</h3>
<p>On a ship there are two books. In one there are the measurements, hour by hour: position, speed, depth. In the other there is what happened: &ldquo;Lamp on the starboard side broken. Storm warning received.&rdquo;</p>
<p>JMeter keeps two books as well. The results file, ending in .jtl, contains one row for each request. The log, jmeter.log, contains events and complaints. If you want to know how fast it was, look in the first. If you want to know why it does not work, look in the second.</p>
{cfg('Useful results file properties (put them in user.properties)', [
    ('jmeter.save.saveservice.output_format', 'csv', 'csv (default) or xml. CSV is far smaller'),
    ('jmeter.save.saveservice.response_data', 'false', 'true saves every response body. Only for debugging'),
    ('jmeter.save.saveservice.url', 'true', 'Save the URL of each sample'),
    ('jmeter.save.saveservice.timestamp_format', 'ms', 'ms (epoch milliseconds) or a date pattern'),
    ('sample_variables', 'SESSION_ID,REFERENCE', 'Add these variables as extra columns'),
    ('summariser.interval', '30', 'Seconds between the summary lines printed in CLI mode')])}
{run('save')}
<h3>How large does such a book get</h3>
<p>The program does the sum. 200 requests per second for half an hour are 360,000. In one row there are about 100 characters:</p>
<p>360,000 × 100 = 36,000,000 bytes, so 36 MB</p>
<p>You can send this by e-mail. If in place of this each answer is saved completely, with about 5,000 characters:</p>
<p>360,000 × 5,000 = 1,800,000,000 bytes, so 1.8 GB</p>
<p>This is 50 times as much. And JMeter has to write it to the disk while it is supposed to be measuring. So saving the content is good for looking for faults with one user, and a trap with 500.</p>
<p>The setting sample_variables is a small treasure. With it you get an additional column, for example the number of the order. If one of 360,000 requests went wrong, you can then say to the developers, &ldquo;It was order 88 213.&rdquo; They find it in their own log within a minute. Without it you only say, &ldquo;One of them went wrong at some time after ten.&rdquo;</p>
{table(['To see more logging', 'How'], [
    ['For one run', '<code>jmeter -n -t plan.jmx -l r.jtl -Ljmeter.protocol.http=DEBUG</code>'],
    ['Always', 'Edit <code>bin/log4j2.xml</code>: the Root logger is at level info'],
    ['In the GUI', 'Options, Log Viewer. Or Options, Log Level, then pick a level'],
    ['Inside a script', '<code>log.info("token=" + vars.get("token"))</code> writes to jmeter.log']])}
<h3>Looking into the logbook</h3>
<p>Get used to opening jmeter.log after each test, even if everything seems to be all right. Search for the words WARN and ERROR. It may say there, &ldquo;Could not read file users.csv&rdquo;. The test ran all the same, with empty names, and everybody was turned away in 5 ms. In the results file you see very fast answers. In the log is the truth.</p>
{note('Before a long test, work out how big the results file will be. Saving response data at high load can fill a disk in minutes and slow JMeter down.', 'warn')}
''', kw=['results file', 'saveservice', 'csv', 'jtl', 'sample_variables', 'summariser', 'jmeter.log', 'log level', 'Log Viewer'])

K.lesson('plugins', 'Install plugins with the Plugins Manager', f'''
<h3>The attachments for the drill</h3>
<p>A drill can drill. With an attachment it can also polish, and with another one stir paint. The manufacturer does not supply them. Others build them, and they fit, since the connection is the same everywhere.</p>
<p>JMeter has such a connection. Whoever wants to can build an additional part and put it into the folder lib/ext. Over the years a whole community has come into being around this. And so that you do not have to gather the parts together yourself, there is a small shop inside JMeter, the Plugins Manager.</p>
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
<h3>The two ways</h3>
<p>With a window it is easy: one file into lib/ext, restart, and in the menu Options there is now a new entry. Tick, apply, done.</p>
<p>On a server without a screen you take the commands. The first two fetch two files. The third makes a small script out of them. From then on &ldquo;install&rdquo; and an abbreviation are enough. jpgc-casutg is the package with additional thread groups that you will need in a later chapter.</p>
{table(['Command', 'What it does'], [
    ['<code>status</code>', 'List installed plugins and versions'],
    ['<code>available</code>', 'List plugins you can install'],
    ['<code>upgrades</code>', 'List plugins with a newer version'],
    ['<code>install id1,id2</code>', 'Install plugins by id, for example jpgc-casutg'],
    ['<code>install-for-jmx plan.jmx</code>', 'Read a plan and install every plugin it uses'],
    ['<code>uninstall id</code>', 'Remove a plugin']])}
<p>The most useful row is the second from the bottom, install-for-jmx. It opens your plan, looks at which additional parts are used in it, and fetches precisely these. For a computer that is set up anew every night this is the best solution. Nobody has to keep a list.</p>
{note('The commands that install or list plugins download the plugin list from jmeter-plugins.org, so the machine needs internet access or a proxy (set it with -Dhttps.proxyHost and -Dhttps.proxyPort in JVM_ARGS). On a locked down machine, copy the jars from Maven Central into lib/ext by hand.', 'tip')}
{gotcha('A plan that uses a plugin element will not open on a JMeter without that plugin. Run install-for-jmx in your CI job before the test, or bake the plugins into your Docker image.')}
<h3>A little restraint</h3>
<p>There are more than a hundred plugins. It is tempting to install 20 of them. But think about who comes after you. If a colleague opens your plan and does not have the parts, they do not see a gap but an error message, and the plan does not open at all. And each part is built by somebody who may lose interest in it one day.</p>
<p>A good rule: only take one if you can say in one sentence what is not possible without it. &ldquo;I need steps, and the built-in group cannot do this.&rdquo; This is a good reason. &ldquo;It has nicer graphs&rdquo; is not one, since you will get graphs from the report.</p>
''', kw=['plugins', 'Plugins Manager', 'lib/ext', 'cmdrunner', 'PluginsManagerCMD', 'install-for-jmx', 'jpgc-casutg', 'Maven Central'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Change a setting in user.properties, not jmeter.properties.</p>',
    '<p>Read users, ramp-up and loops with ${__P(name,default)}. Know variables from properties.</p>',
    '<p>One property file per environment with -q, -J for one run, results file settings sized for the test.</p>',
    '<p>Plans, user.properties and plugins pinned in Git and installed by CI, identical on every load machine.</p>')}
{grow('Copy one setting into user.properties.', 'Make your first plan read -Jusers.', 'Create env-test and env-staging property files.')}
<h3>A second example: a choir on tour</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A choir gives the same concert in eleven towns. The conductor, Mrs Oyelaran, used to have one copy of the programme on which everything was written: the songs, the hall, the time, the number of chairs. For each town she crossed something out and wrote something else over it. In the seventh town nobody could read it any more, and the choir was standing in front of the wrong church.</p>
<p>Now there are three sheets. The first is printed and is never changed: &ldquo;Songs, order, clothes black, 60 minutes.&rdquo; This is the manufacturer&rsquo;s setting. On it, in some places, there are gaps with a suggestion: &ldquo;Place: ______ (if nothing is entered: rehearsal room)&rdquo;. This is __P with its emergency setting. If somebody forgets to fill in the town, the choir goes to the rehearsal room. This is annoying but harmless.</p>
<p>The second sheet belongs to the choir: &ldquo;We take our own music stands. Drinks without ice.&rdquo; It applies everywhere, and it is only half a page.</p>
<p>The third is a small card per town. &ldquo;Hamlet Hill. St Mary&rsquo;s. 19:30. 40 singers.&rdquo; For each town there is one, and on the day itself she takes the right one out of the box. These are the files with -q.</p>
<p>And on the evening itself she may say something, and this counts more than anything else: &ldquo;Two have a cold. Today with 38.&rdquo; On the next day it is 40 again. This is -J.</p>
<p>In the bus there is a board. &ldquo;Departure 22:15.&rdquo; Everybody looks at it. In addition each singer has a card with their own room number in their pocket. Once a new assistant wrote the room numbers on the board, one after another in the same place, because he only had one heading, &ldquo;Room&rdquo;. In the evening 40 people were standing in front of room 214. This was a property that should have been a variable.</p>
<p>After each concert two people write something down. One counts: how many guests, how long was the applause, how many programmes sold. One line per evening. The other writes what happened: &ldquo;Microphone 2 crackles. The piano in Ashford is a quarter tone too low.&rdquo; When the choir comes to Ashford again in the next year, they take along a tuning fork. In the first book there was nothing about it. There it said, &ldquo;210 guests, long applause.&rdquo;</p>
<p>And there is a suitcase with extras: a small drum, bells, a fog machine. The fog machine was used once. It weighs 14 kilos. Mrs Oyelaran asks before each tour, &ldquo;What can we not sing without?&rdquo; The drum comes along.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I will change the numbers in the plan briefly before each run, it is quicker.&rdquo; Today it is quicker. In three weeks you will have six files with the names shop-50.jmx, shop-500.jmx, shop-500-new.jmx and shop-500-new-final.jmx, and one of them contains a correction that is missing in the others. One plan, and the numbers from outside. Then there is only one place at which a mistake has to be repaired, and the command itself says what was run.</p>
''', kw=['beginner', 'expert', 'configuration as code'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the plan from the previous chapter and replace all the fixed numbers in it with __P: users, ramp, rounds, server, port, pause. Give each a harmless emergency setting. Then write two small files, one called &ldquo;small&rdquo; with 2 users and one &ldquo;medium&rdquo; with 20, and run the plan with each of them, and then a third time with &ldquo;medium&rdquo; and -Jusers=5. Before that write down for all three how many samples there will be.</p>
<p>Then write a value into all three fields of the animation and predict what will come out if you delete one after another, from the right to the left.</p>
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
