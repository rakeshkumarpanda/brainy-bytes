# Setup 1.1: install Java and Apache JMeter on Windows, macOS and Linux. Checked on 2026-12-03 against the JMeter 5.6.3
# user manual "Getting Started" (Java 8 or higher, JDK preferred because HTTPS recording needs keytool, unzip the
# release, no spaces in the path, jmeter.bat and jmeter scripts, setenv.bat and setenv.sh, HEAP default
# "-Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m", lib and lib/ext), downloads.apache.org (only 5.6.3 listed, with .sha512 and
# .asc files), the 6.0.0 changes page on the master branch (JMeter 6 needs Java 17 or later, 21 recommended),
# Eclipse Temurin install docs (winget id EclipseAdoptium.Temurin.21.JDK, Homebrew cask temurin@21), Ubuntu package
# openjdk-21-jdk and the Homebrew jmeter formula. The jmeter -v banner below is from a real run.
from cvkit import Kit, ladder, note, deep, table, viz, eq
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, term, ossteps, gotcha, cfg

chapter('jm-install')
K = Kit()

K.code('sha', r'''
# How a checksum check works: the same file always gives the same SHA-512 fingerprint,
# and one changed byte gives a completely different one.
import hashlib

original = b"apache-jmeter-5.6.3 pretend file contents"
damaged = b"apache-jmeter-5.6.3 pretend file contentz"
a = hashlib.sha512(original).hexdigest()
b = hashlib.sha512(damaged).hexdigest()
print("original:", a[:32], "...")
print("damaged :", b[:32], "...")
print("same file?", a == b)
''')

K.code('heap', r'''
# How many threads fit in a JMeter heap? A rough planning rule from practice:
# measure memory per thread in a small run, then divide. Here: made up numbers.
heap_mb = 4096
reserved_mb = 512              # JMeter itself, listeners, results buffers
per_thread_mb = 1.5            # measured in a smoke run
print("threads that fit:", int((heap_mb - reserved_mb) / per_thread_mb))
''')

K.code('javaver', r'''
# Which Java works with which JMeter?
need = {"5.6.3": 8, "6.0 (in development)": 17}
installed = 21
for jm, minimum in need.items():
    print(f"JMeter {jm:22s} needs Java {minimum}+ -> Java {installed} OK? {installed >= minimum}")
''')

K.lesson('java', 'Step 1: install Java (a JDK)', f'''
{talk('JMeter is a Java program, so Java must be installed first. The JMeter manual says JMeter 5.6.3 works with Java 8 or higher, and it recommends a full JDK rather than only a runtime, because recording HTTPS traffic needs the keytool program that comes with the JDK. The next big version, JMeter 6, is being built now and its change notes say it needs Java 17 or later with 21 recommended. So install Java 21, a long term support version, and you are ready for both. Eclipse Temurin is a free, widely used build of OpenJDK. After installing, set JAVA_HOME to the JDK folder and check with java -version.')}
{ossteps('Install Java 21 (Eclipse Temurin or OpenJDK)',
    '<ol><li>Install Homebrew from brew.sh if you do not have it.</li><li>Install Temurin 21 and point JAVA_HOME at it in your shell profile (~/.zshrc).</li></ol>' + term(['brew install --cask temurin@21', 'echo \'export JAVA_HOME=$(/usr/libexec/java_home -v 21)\' >> ~/.zshrc', 'source ~/.zshrc', 'java -version']),
    '<ol><li>Open PowerShell as a normal user.</li><li>Install Temurin 21 with winget, or download the .msi from adoptium.net and tick "Set JAVA_HOME variable" in the installer.</li><li>Open a new PowerShell window and check.</li></ol>' + term(['winget install EclipseAdoptium.Temurin.21.JDK', 'java -version', 'echo $env:JAVA_HOME']),
    '<ol><li>On Ubuntu or Debian install OpenJDK 21 from the system packages. On Fedora use dnf.</li><li>Set JAVA_HOME in ~/.bashrc.</li></ol>' + term(['sudo apt update', 'sudo apt install openjdk-21-jdk', 'echo \'export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64\' >> ~/.bashrc', 'source ~/.bashrc', 'java -version', '# Fedora: sudo dnf install java-21-openjdk-devel']),
    '<ol><li>Turn on Linux in Settings, Advanced, Developers.</li><li>In the Linux terminal follow the Debian steps.</li></ol>' + term(['sudo apt update', 'sudo apt install openjdk-17-jdk   # use 21 if your Debian version offers it', 'java -version']))}
{run('javaver')}
{note('If java -version prints an old version, another Java is earlier in your PATH. Fix PATH or JAVA_HOME before going on. JMeter uses JAVA_HOME when it is set.', 'warn')}
''', kw=['install Java', 'JDK', 'JAVA_HOME', 'Temurin', 'OpenJDK', 'winget', 'brew', 'apt', 'java -version'])

K.lesson('jmeter', 'Step 2: download, check and unpack JMeter', f'''
{talk('Download JMeter only from the official site, jmeter.apache.org, Download Releases. Take the Binaries file: apache-jmeter-5.6.3.zip for Windows or the .tgz for macOS and Linux. Next to each file there is a .sha512 checksum. Work out the checksum of your download and compare, so you know the file is genuine and not broken. There is no installer. You simply unpack the archive into a folder. The manual warns that a path with spaces can cause problems, especially in client server mode, so use a short folder such as tools on drive C, or a tools folder in your home directory. On a Mac, brew install jmeter also works and installs its own Java.')}
{ossteps('Download, check and unpack JMeter 5.6.3',
    term(['mkdir -p ~/tools && cd ~/tools', 'curl -O https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz', 'curl -O https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512', 'shasum -a 512 apache-jmeter-5.6.3.tgz    # must match the .sha512 file', 'tar -xzf apache-jmeter-5.6.3.tgz', '# or simply: brew install jmeter']),
    '<ol><li>Download apache-jmeter-5.6.3.zip and its .sha512 from jmeter.apache.org.</li><li>Check the hash, then right click the zip, Extract All, to <code>C:\\tools</code>.</li></ol>' + term(['cd $HOME\\Downloads', 'certutil -hashfile apache-jmeter-5.6.3.zip SHA512', 'Get-Content apache-jmeter-5.6.3.zip.sha512', 'Expand-Archive apache-jmeter-5.6.3.zip -DestinationPath C:\\tools']),
    term(['mkdir -p ~/tools && cd ~/tools', 'wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz', 'wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512', 'sha512sum apache-jmeter-5.6.3.tgz && cat apache-jmeter-5.6.3.tgz.sha512', 'tar -xzf apache-jmeter-5.6.3.tgz']),
    term(['mkdir -p ~/tools && cd ~/tools', 'wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz', 'tar -xzf apache-jmeter-5.6.3.tgz']))}
{run('sha')}
{table(['Folder', 'What is inside'], [
    ['bin', 'Start scripts (jmeter, jmeter.bat, jmeter-server), jmeter.properties, user.properties, templates, report template'],
    ['lib', 'Libraries JMeter needs. JDBC drivers and other utility jars go here'],
    ['lib/ext', 'JMeter components and plugins, such as the Plugins Manager jar'],
    ['docs, printable_docs', 'The full user manual offline'],
    ['extras', 'Extra scripts, for example for Ant builds'],
    ['licenses', 'Licence files of everything bundled']])}
''', kw=['download JMeter', 'apache-jmeter-5.6.3', 'checksum', 'SHA-512', 'unzip', 'tar', 'bin', 'lib/ext', 'brew install jmeter'])

K.lesson('path', 'Step 3: PATH, first start and the version check', f'''
{talk('Add JMeter’s bin folder to your PATH so the jmeter command works from any terminal. Then start it. On Windows run jmeter.bat, on macOS and Linux run jmeter. With no options it opens the GUI. jmeter -v prints the version banner and exits, which is a quick check that Java and JMeter work together. Below is the real banner from the JMeter used to build this subject. You may see a few warning lines about logging plugins first. They are harmless.')}
{ossteps('Put JMeter on your PATH and start it',
    term(['echo \'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"\' >> ~/.zshrc', 'source ~/.zshrc', 'jmeter -v', 'jmeter            # opens the GUI']),
    '<ol><li>Search Windows for "environment variables", Edit the system environment variables, Environment Variables.</li><li>Under User variables select Path, Edit, New, and add <code>C:\\tools\\apache-jmeter-5.6.3\\bin</code>.</li><li>Open a new terminal.</li></ol>' + term(['jmeter -v', 'jmeter.bat        # opens the GUI', 'jmeterw.cmd       # opens the GUI without a console window']),
    term(['echo \'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"\' >> ~/.bashrc', 'source ~/.bashrc', 'jmeter -v', 'jmeter            # opens the GUI']),
    term(['echo \'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"\' >> ~/.bashrc', 'source ~/.bashrc', 'jmeter -v']))}
{term(['$ jmeter -v', '    _    ____   _    ____ _   _ _____       _ __  __ _____ _____ _____ ____', '   / \\  |  _ \\ / \\  / ___| | | | ____|     | |  \\/  | ____|_   _| ____|  _ \\', '  / _ \\ | |_) / _ \\| |   | |_| |  _|    _  | | |\\/| |  _|   | | |  _| | |_) |', ' / ___ \\|  __/ ___ \\ |___|  _  | |___  | |_| | |  | | |___  | | | |___|  _ <', '/_/   \\_\\_| /_/   \\_\\____|_| |_|_____|  \\___/|_|  |_|_____| |_| |_____|_| \\_\\ 5.6.3', '', 'Copyright (c) 1999-2024 The Apache Software Foundation'], 'Real output of jmeter -v')}
{viz('jminstall')}
''', kw=['PATH', 'jmeter.bat', 'jmeterw.cmd', 'jmeter -v', 'version', 'GUI start'])

K.lesson('heap', 'Step 4: memory (heap) and the setenv file', f'''
{talk('JMeter runs inside the Java virtual machine, and the memory it may use is called the heap. The default is 1 gigabyte, set by the HEAP variable in the start scripts. Big tests with many threads or big responses need more. Do not edit the jmeter or jmeter.bat script itself. Instead create a small file called setenv.sh on macOS and Linux, or setenv.bat on Windows, in the bin folder. The start script reads it every time. You can also set JVM_ARGS for one run only. Keep the minimum and maximum the same, and leave memory for the operating system: on an 8 gigabyte laptop, 4 gigabytes of heap is plenty.')}
{cfg('Memory settings for JMeter', [
    ('HEAP', '-Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m', 'The default heap: start and maximum 1 GB'),
    ('bin/setenv.sh', 'export HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m"', 'macOS and Linux: read by bin/jmeter at every start'),
    ('bin/setenv.bat', 'set HEAP=-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m', 'Windows: read by bin/jmeter.bat at every start'),
    ('JVM_ARGS', 'JVM_ARGS="-Xms2g -Xmx2g" jmeter -n -t plan.jmx', 'For one run only'),
    ('GC_ALGO', '-XX:+UseG1GC -XX:MaxGCPauseMillis=250 -XX:G1ReservePercent=20', 'The default garbage collector settings')])}
{run('heap')}
{gotcha('A test that stops with java.lang.OutOfMemoryError usually has a View Results Tree listener switched on during load, or a heap that is too small. Switch the listener off, run in CLI mode, and raise HEAP in setenv.')}
''', kw=['heap', 'Xmx', 'setenv.sh', 'setenv.bat', 'JVM_ARGS', 'OutOfMemoryError', 'memory'])

K.lesson('trouble', 'When it does not start: common problems', f'''
{talk('Most install problems have simple causes. If the terminal says java is not recognised, Java is not installed or not on PATH. If JMeter says it needs a newer Java, an old Java comes first in PATH. If the window looks broken or tiny on a high resolution screen, try a different look and feel in Options, Look and Feel. If the path has spaces, move JMeter. On macOS, if the system blocks the app, run it from the terminal. Keep plugin jars only in lib/ext and helper libraries in lib.')}
{table(['Message or problem', 'Cause', 'Fix'], [
    ['java is not recognized', 'No Java on PATH', 'Install the JDK and open a new terminal'],
    ['Unsupported class file major version', 'Java too old for this JMeter or a plugin', 'Use Java 17 or 21, check JAVA_HOME'],
    ['Odd errors in distributed mode', 'Spaces in the install path', 'Move JMeter to a path without spaces'],
    ['OutOfMemoryError', 'Heap too small or heavy listeners', 'Raise HEAP, disable View Results Tree, use CLI mode'],
    ['GUI text very small or blurry', 'Screen scaling', 'Options, Zoom In, or change the look and feel'],
    ['Plugin does not appear', 'Jar in the wrong folder, JMeter not restarted', 'Put it in lib/ext and restart']])}
{see('jmeter', 'jm-gui', 'Tour of the JMeter GUI', 'The next chapter opens JMeter and walks through every part of the window.')}
''', kw=['troubleshooting', 'not recognized', 'Unsupported class file major version', 'look and feel', 'install problems'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner installs Java and JMeter and opens the GUI. A student checks the checksum, sets PATH and the heap. A professional keeps one tested JMeter version per project, with plugins and settings in version control. An expert builds a ready made container image or machine image with Java, JMeter and plugins, so every load generator is identical.')}
{ladder(
    '<p>Install Java, unpack JMeter, double click to start.</p>',
    '<p>JAVA_HOME, PATH, checksum, setenv with the heap.</p>',
    '<p>One pinned version per project, plugins listed, settings in git.</p>',
    '<p>Docker or machine images for identical load generators, automated setup in CI.</p>')}
{grow('Install and start JMeter.', 'Tune the heap and PATH.', 'Build identical load generator images.')}
{deep('why a JDK and not only a JRE', '<p>The HTTP(S) Test Script Recorder creates its own certificate authority to record HTTPS traffic, and it uses the keytool program for that. keytool ships with the JDK. That is why the manual says a JDK is better suited, even though plain test runs only need a runtime.</p>')}
''', kw=['beginner', 'expert', 'Docker image', 'keytool'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Java first</b>: JDK 21 (Temurin or OpenJDK). JMeter 5.6.3 needs Java 8+, JMeter 6 will need 17+.',
    '<b>Download</b> apache-jmeter-5.6.3 from jmeter.apache.org, check the SHA-512, unpack to a path without spaces.',
    '<b>PATH</b>: add the bin folder. jmeter -v checks, jmeter or jmeter.bat opens the GUI.',
    '<b>Heap</b>: default 1 GB. Raise it in bin/setenv.sh or setenv.bat, never by editing the start script.',
    '<b>Folders</b>: plugins in lib/ext, drivers and helper jars in lib.'],
    'Setup 1.2: a tour of the JMeter GUI.')}
{files('Two tasks: compare checksums and pick a heap size.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'JMeter needs which program installed first?', ['Python', 'Java', 'Node.js', 'Docker'], 1, 'It is written in it.', 'Install a JDK, Java 21 is a good choice.')
K.quiz('e', 'On Windows you start the JMeter GUI with', ['jmeter.exe', 'jmeter.bat', 'start.sh', 'run.cmd'], 1, 'A batch file.', 'jmeterw.cmd starts it without a console.')
K.quiz('e', 'Which command prints the JMeter version?', ['jmeter -v', 'jmeter --list', 'java -jmeter', 'jmeter -x'], 0, 'v for version.', 'It prints the banner with 5.6.3.')
K.quiz('m', 'Why check the SHA-512 checksum?', ['To make it faster', 'To be sure the download is genuine and complete', 'To install Java', 'To register'], 1, 'Fingerprint.', 'One changed byte gives a different hash.')
K.quiz('m', 'Where do plugin jars go?', ['bin', 'lib/ext', 'docs', 'extras'], 1, 'Components.', 'Utility jars and JDBC drivers go in lib.')
K.quiz('m', 'The default JMeter heap is', ['256 MB', '1 GB', '8 GB', 'Unlimited'], 1, '-Xmx1g.', 'Set in HEAP in the start script.')
K.quiz('m', 'How should you raise the heap permanently?', ['Edit jmeter.bat', 'Create bin/setenv.sh or setenv.bat with HEAP', 'Reinstall Java', 'Use the GUI'], 1, 'setenv.', 'The start script reads it every time.')
K.quiz('h', 'Why does the manual prefer a JDK over a JRE?', ['Speed', 'HTTPS recording needs the keytool program', 'Licences', 'Colours'], 1, 'Certificates.', 'The recorder creates its own certificate.')
K.quiz('h', 'Which Java will the coming JMeter 6 need?', ['8', '11', '17 or later (21 recommended)', '25 only'], 2, 'Changes page of 6.0.', 'Install 21 now to be ready.')
K.quiz('h', 'Why avoid spaces in the JMeter install path?', ['They look bad', 'They can cause problems, especially in client server mode', 'Java cannot read them', 'They slow tests'], 1, 'The manual warns.', 'Use a short path like <code>C:\\tools</code> or <code>~/tools</code>.')
K.quiz('x', 'Interview: a teammate gets OutOfMemoryError at 500 threads. What do you check?', ['Buy a bigger server', 'Run in CLI mode, disable View Results Tree and other heavy listeners, raise HEAP in setenv, check response sizes, and measure memory per thread in a small run', 'Lower Java version', 'Use more assertions'], 1, 'Listeners and heap.', 'Most OOMs come from listeners kept in the load run.')

K.calc('e', 'A laptop has 16 GB of RAM. You give JMeter half. How many GB of heap?', '8', 'Half of 16.', ['16 GB total.', 'Half.', eq('8 GB')], check=8)
K.calc('e', 'JMeter 6 needs Java 17. You have Java 21. By how many major versions are you ahead?', '4', '21 minus 17.', ['21.', '- 17.', eq('4 versions')], check=4)
K.calc('m', 'Heap 4,096 MB, 512 MB reserved, 1.5 MB per thread. How many threads fit? Whole number.', '2389', '(heap - reserved) / per thread.', ['4,096 - 512 = 3,584.', '3,584 / 1.5 = 2,389.3.', eq('2,389 threads')], check=2389)
K.calc('m', 'A smoke run of 50 threads used 200 MB above idle. How many MB per thread?', '4', 'Memory over threads.', ['200 MB.', '/ 50 threads.', eq('4 MB per thread')], check=4)
K.calc('h', 'At 4 MB per thread and 512 MB reserved, how much heap in MB do 1,000 threads need?', '4512', 'Threads times MB plus reserve.', ['1,000 &times; 4 = 4,000.', '+ 512.', eq('4,512 MB')], check=4512)
K.calc('h', 'A SHA-512 hash is 512 bits. How many hex characters is that?', '128', 'Each hex character is 4 bits.', ['512 bits.', '/ 4.', eq('128 characters')], check=128)

K.assign('same', 'e', 'Do the checksums match?',
         '<p>Write <code>same(a, b)</code> that returns True when two checksum strings match. Ignore case and spaces at the ends.</p>',
         '''
def same(a, b):
    # your code here
    pass
''', [('same("ABC123", "abc123")', True), ('same(" abc ", "abc")', True), ('same("abc", "abd")', False)],
         '''
def same(a, b):
    return a.strip().lower() == b.strip().lower()
''', 'Use strip() and lower() on both.', '<p>Tools print hashes in upper or lower case, so compare them carefully.</p>')
K.assign('heapgb', 'm', 'Pick a heap size',
         '<p>Write <code>heap_gb(ram_gb)</code> that returns a JMeter heap in whole GB: half of the RAM, rounded down, but at least 1 and at most 16.</p>',
         '''
def heap_gb(ram_gb):
    # your code here
    pass
''', [('heap_gb(8)', 4), ('heap_gb(1)', 1), ('heap_gb(64)', 16), ('heap_gb(5)', 2)],
         '''
def heap_gb(ram_gb):
    return max(1, min(16, ram_gb // 2))
''', 'Use // then clamp with max and min.', '<p>Leaving half the memory to the system keeps the load generator healthy.</p>')

K.must('Java', 'Install a JDK (21 recommended). JMeter 5.6.3 needs Java 8+, JMeter 6 will need 17+. Set JAVA_HOME, check java -version.')
K.must('Download', 'apache-jmeter-5.6.3 binaries from jmeter.apache.org. Check the .sha512. Unpack to a path without spaces. Or brew install jmeter.')
K.must('Start', 'Add bin to PATH. jmeter or jmeter.bat opens the GUI, jmeter -v prints the version.')
K.must('Heap', 'Default -Xms1g -Xmx1g. Set HEAP in bin/setenv.sh or setenv.bat. JVM_ARGS for one run.')
K.must('Folders', 'bin scripts and properties, lib for drivers and helper jars, lib/ext for plugins.')

T = K.topic(
    slug='jm-install', topic='jm-install', step=(1, 'Install and meet JMeter', 'jm-s1', 'Install Java and JMeter on your computer and learn your way around the window.', 'Setup and first plan'),
    title='Install Java and JMeter on Windows, macOS and Linux', short='Install Java and JMeter', badge='1.1', minutes=40,
    lead='Every install step for Windows, macOS, Linux and ChromeOS: a Java 21 JDK with JAVA_HOME, downloading and checking JMeter 5.6.3, the folder layout, PATH, the first start and version check, memory with setenv files, and fixes for common problems.',
    desc='install JMeter, install Java, JDK 21, Temurin, OpenJDK, JAVA_HOME, winget, Homebrew, apt, download JMeter 5.6.3, SHA-512 checksum, PATH, jmeter.bat, jmeter -v, heap, setenv.sh, setenv.bat, JVM_ARGS, lib/ext, troubleshooting',
    summary='Install Java and JMeter step by step on every operating system.',
    keywords=['install', 'Java', 'JAVA_HOME', 'heap', 'setenv'],
    recap='<p>Install a Java 21 JDK, download and check JMeter 5.6.3, unpack it to a path without spaces, put bin on PATH, and size the heap in a setenv file.</p>',
    added='2026-12-03')
