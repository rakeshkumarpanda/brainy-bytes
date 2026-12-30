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
<h3>The sewing machine from abroad</h3>
<p>Your aunt sends you a wonderful sewing machine from another country. You unpack it, put it on the table, and it does not run. The plug does not fit your socket. The machine is all right, and so is the socket. What is missing is the thing in between.</p>
<p>JMeter is such a machine. It was written in the language Java, and your computer does not understand Java by itself. In between there has to be a program that translates. It is called the Java Virtual Machine, and it comes with the package that you install in this step.</p>
<p>This has an advantage. The makers of JMeter only have to build one machine. It runs on Windows, on a Mac and on Linux, as long as the adapter is there. This is why this chapter first installs something that you did not ask for.</p>
<h3>JDK or JRE</h3>
<p>There are two sizes of this package. The small one can only run Java programs. The large one, the JDK, contains a few tools in addition. Take the large one. One of these tools is called keytool, and JMeter needs it as soon as you want to record what a browser is doing on an encrypted page. If it is missing, you will find out three chapters later, and by then you will no longer think of the installation.</p>
{run('javaver')}
<h3>Which version</h3>
<p>The program compares two numbers. JMeter 5.6.3 needs at least Java 8. The next large version, on which people are working at the moment, will need at least 17. If you install 21, both lines say &ldquo;True&rdquo;. So you are prepared for today and for later.</p>
<p>Why 21 and not simply the newest one? Every few versions of Java are marked &ldquo;long term support&rdquo;, LTS for short. They get security updates for many years. The ones in between are replaced after half a year. It is like buying tyres. You could take a brand new model of which nobody knows how long it lasts. For something that is only supposed to roll, one takes the proven ones.</p>
{ossteps('Install Java 21 (Eclipse Temurin or OpenJDK)',
    '<ol><li>Install Homebrew from brew.sh if you do not have it.</li><li>Install Temurin 21 and point JAVA_HOME at it in your shell profile (~/.zshrc).</li></ol>' + term(['brew install --cask temurin@21', 'echo \'export JAVA_HOME=$(/usr/libexec/java_home -v 21)\' >> ~/.zshrc', 'source ~/.zshrc', 'java -version']),
    '<ol><li>Open PowerShell as a normal user.</li><li>Install Temurin 21 with winget, or download the .msi from adoptium.net and tick "Set JAVA_HOME variable" in the installer.</li><li>Open a new PowerShell window and check.</li></ol>' + term(['winget install EclipseAdoptium.Temurin.21.JDK', 'java -version', 'echo $env:JAVA_HOME']),
    '<ol><li>On Ubuntu or Debian install OpenJDK 21 from the system packages. On Fedora use dnf.</li><li>Set JAVA_HOME in ~/.bashrc.</li></ol>' + term(['sudo apt update', 'sudo apt install openjdk-21-jdk', 'echo \'export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64\' >> ~/.bashrc', 'source ~/.bashrc', 'java -version', '# Fedora: sudo dnf install java-21-openjdk-devel']),
    '<ol><li>Turn on Linux in Settings, Advanced, Developers.</li><li>In the Linux terminal follow the Debian steps.</li></ol>' + term(['sudo apt update', 'sudo apt install openjdk-17-jdk   # use 21 if your Debian version offers it', 'java -version']))}
<h3>What JAVA_HOME is for</h3>
<p>Once Java has been installed, one more thing has to be done: tell the others where it lives. Many computers have more than one Java. An old one came along with some other program years ago, and a new one was installed yesterday. JAVA_HOME is a note at the front door: &ldquo;The Java that counts is in this folder.&rdquo;</p>
<p>If this note is missing or shows the old address, peculiar things happen. You install 21, and JMeter claims that you have 8. Both of you are right. It asked at the wrong door.</p>
<p>After that open a new window of the terminal. This sentence is in every guide, and everybody ignores it once. A window reads the notes when it is opened. A window that has been open since this morning does not know about a note that you put up five minutes ago.</p>
{note('If java -version prints an old version, another Java is earlier in your PATH. Fix PATH or JAVA_HOME before going on. JMeter uses JAVA_HOME when it is set.', 'warn')}
''', kw=['install Java', 'JDK', 'JAVA_HOME', 'Temurin', 'OpenJDK', 'winget', 'brew', 'apt', 'java -version'])

K.lesson('jmeter', 'Step 2: download, check and unpack JMeter', f'''
<h3>A parcel without a sender</h3>
<p>You order an expensive medicine. The parcel arrives, the box is dented, and the seal is torn. Would you take it? You would at least look closely.</p>
<p>A program that you download is a parcel too. It passed through many hands. Something may have been lost on the way, because your connection broke for a second. Or, very rarely, somebody has exchanged it. How would you notice?</p>
<p>For this purpose there is a seal next to the file, a second, tiny file with the ending .sha512. In it there is a row of 128 characters. They were calculated from the original, from each single byte of it.</p>
{run('sha')}
<h3>What the seal can do</h3>
<p>The program shows it on a small scale. It takes a text, calculates the seal, changes one tiny thing and calculates it again. &ldquo;original: 9c3bb04f...&rdquo; and &ldquo;damaged: f07fad10...&rdquo;. The two have nothing in common any more, although only a trifle was different. &ldquo;same file? False&rdquo;.</p>
<p>This is the clever thing about it. It does not become a little different when a little is changed. It becomes completely different. So you do not have to compare all 128 characters. If the first eight and the last eight are the same, then the parcel is intact.</p>
<p>It only takes ten seconds. And it is a habit that you should have with everything that will later have access to your company&rsquo;s servers. One more thing: the seal has to come from the official site. If somebody gives you the file and the seal together from the same unknown source, then they could have made both.</p>
{ossteps('Download, check and unpack JMeter 5.6.3',
    term(['mkdir -p ~/tools && cd ~/tools', 'curl -O https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz', 'curl -O https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512', 'shasum -a 512 apache-jmeter-5.6.3.tgz    # must match the .sha512 file', 'tar -xzf apache-jmeter-5.6.3.tgz', '# or simply: brew install jmeter']),
    '<ol><li>Download apache-jmeter-5.6.3.zip and its .sha512 from jmeter.apache.org.</li><li>Check the hash, then right click the zip, Extract All, to <code>C:\\tools</code>.</li></ol>' + term(['cd $HOME\\Downloads', 'certutil -hashfile apache-jmeter-5.6.3.zip SHA512', 'Get-Content apache-jmeter-5.6.3.zip.sha512', 'Expand-Archive apache-jmeter-5.6.3.zip -DestinationPath C:\\tools']),
    term(['mkdir -p ~/tools && cd ~/tools', 'wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz', 'wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512', 'sha512sum apache-jmeter-5.6.3.tgz && cat apache-jmeter-5.6.3.tgz.sha512', 'tar -xzf apache-jmeter-5.6.3.tgz']),
    term(['mkdir -p ~/tools && cd ~/tools', 'wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz', 'tar -xzf apache-jmeter-5.6.3.tgz']))}
<h3>No installer, and that is a good thing</h3>
<p>You will look for a setup program and not find one. JMeter is simply unpacked, and there it is. This seems old-fashioned, but it has great advantages. You can have two versions next to each other, in two folders. If you want to get rid of it, you delete the folder. And if you want to take it to another computer, you copy it.</p>
<p>Watch out for the place. No spaces in the path. So do not take the folder &ldquo;Program Files&rdquo; on Windows, but a short one of your own, for example a folder &ldquo;tools&rdquo; directly on the drive C. The reason lies in small scripts in the bin folder which pass the path on to one another. A space tells them, &ldquo;Here the first word ends and the next one begins.&rdquo; Then somebody looks for a folder called &ldquo;Program&rdquo;, and it does not exist. In the beginning everything works, and months later, when you connect several computers, strange errors come. Nobody thinks of the space then.</p>
{table(['Folder', 'What is inside'], [
    ['bin', 'Start scripts (jmeter, jmeter.bat, jmeter-server), jmeter.properties, user.properties, templates, report template'],
    ['lib', 'Libraries JMeter needs. JDBC drivers and other utility jars go here'],
    ['lib/ext', 'JMeter components and plugins, such as the Plugins Manager jar'],
    ['docs, printable_docs', 'The full user manual offline'],
    ['extras', 'Extra scripts, for example for Ant builds'],
    ['licenses', 'Licence files of everything bundled']])}
<h3>Which of these folders you really need</h3>
<p>Out of the six you will use three. bin, since the start scripts and the settings are there. lib/ext, because extensions go there. And lib, if you need a driver for a database one day.</p>
<p>Take a minute and open bin. Among many files you will see jmeter, jmeter.bat and jmeter.properties. You do not have to understand anything yet. It is only good to have been there once. Whoever has seen the cellar of a house while it was light is less afraid when the fuse blows at night.</p>
''', kw=['download JMeter', 'apache-jmeter-5.6.3', 'checksum', 'SHA-512', 'unzip', 'tar', 'bin', 'lib/ext', 'brew install jmeter'])

K.lesson('path', 'Step 3: PATH, first start and the version check', f'''
<h3>The short number in the telephone</h3>
<p>You can dial your mother&rsquo;s number by typing in twelve digits. Or you have stored it, and you say &ldquo;Mum&rdquo;. Both lead to the same telephone.</p>
<p>PATH is this list of short numbers. At the moment you would have to type the complete address to start JMeter, with all the folders. If you add the bin folder to PATH, the word jmeter is enough, no matter which folder you are in.</p>
{ossteps('Put JMeter on your PATH and start it',
    term(['echo \'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"\' >> ~/.zshrc', 'source ~/.zshrc', 'jmeter -v', 'jmeter            # opens the GUI']),
    '<ol><li>Search Windows for "environment variables", Edit the system environment variables, Environment Variables.</li><li>Under User variables select Path, Edit, New, and add <code>C:\\tools\\apache-jmeter-5.6.3\\bin</code>.</li><li>Open a new terminal.</li></ol>' + term(['jmeter -v', 'jmeter.bat        # opens the GUI', 'jmeterw.cmd       # opens the GUI without a console window']),
    term(['echo \'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"\' >> ~/.bashrc', 'source ~/.bashrc', 'jmeter -v', 'jmeter            # opens the GUI']),
    term(['echo \'export PATH="$HOME/tools/apache-jmeter-5.6.3/bin:$PATH"\' >> ~/.bashrc', 'source ~/.bashrc', 'jmeter -v']))}
<h3>What happens when you type &ldquo;jmeter&rdquo;</h3>
<p>The terminal gets the word. It does not know any jmeter. So it goes through the list in PATH, folder by folder, and asks each time, &ldquo;Is there a jmeter here?&rdquo; As soon as it finds one, it takes it and stops looking.</p>
<p>From this follow two things that you will need sometime. If it is in no folder, you get &ldquo;command not found&rdquo;. This does not mean that JMeter is missing. It means that it is not in any of the folders on the list. And if there are two, the first one wins. If you have an old JMeter from Homebrew and a new one in tools, then the order in the list decides on which one starts. In the listings above, the new folder is therefore put at the front.</p>
{term(['$ jmeter -v', '    _    ____   _    ____ _   _ _____       _ __  __ _____ _____ _____ ____', '   / \\  |  _ \\ / \\  / ___| | | | ____|     | |  \\/  | ____|_   _| ____|  _ \\', '  / _ \\ | |_) / _ \\| |   | |_| |  _|    _  | | |\\/| |  _|   | | |  _| | |_) |', ' / ___ \\|  __/ ___ \\ |___|  _  | |___  | |_| | |  | | |___  | | | |___|  _ <', '/_/   \\_\\_| /_/   \\_\\____|_| |_|_____|  \\___/|_|  |_|_____| |_| |_____|_| \\_\\ 5.6.3', '', 'Copyright (c) 1999-2024 The Apache Software Foundation'], 'Real output of jmeter -v')}
<h3>The first sign of life</h3>
<p>jmeter -v prints a large sign made of letters, with the number 5.6.3 at the end, and stops. This looks like a toy. In truth you have checked four things with it at once: Java is there, Java is new enough, JMeter was unpacked properly, and PATH is right. If you see this sign, you have done the difficult part.</p>
<p>Remember this command. If somebody rings you up in a year&rsquo;s time and says, &ldquo;JMeter does not work,&rdquo; your first question is, &ldquo;What does jmeter -v say?&rdquo;</p>
{viz('jminstall')}
<h3>All seven layers at a glance</h3>
<p>In the animation you can go through the entire installation for your own system. Choose Windows, a Mac or Linux, and how much memory JMeter should get. At each step you see the exact command.</p>
<p>Think of it as a tower. At the very bottom Java. On top of it the note with JAVA_HOME. Then the parcel with the seal. Then the folder without spaces. Then the short number. Then the memory. And at the top JMeter. If something at the top does not work, then the cause is nearly always further down. So do not look at the top. Begin at the bottom and check each layer. This order will save you hours, and not only here.</p>
''', kw=['PATH', 'jmeter.bat', 'jmeterw.cmd', 'jmeter -v', 'version', 'GUI start'])

K.lesson('heap', 'Step 4: memory (heap) and the setenv file', f'''
<h3>The desk of the postman</h3>
<p>A postman sorts letters at a table. With 200 letters a small table is enough. With 20,000 they fall down at the sides. He can be as quick as he likes. The table is too small.</p>
<p>The table of JMeter is called the heap. It is the part of the memory that it is allowed to use. If you do not say anything, it is 1 gigabyte, even if your computer has 32. Java never takes more than it has been allowed.</p>
<p>What is lying on this table? For each virtual user a bit of space: their cookies, their variables, the answer that they have just received. Then the results, before they are written into the file. And, if somebody is not careful, every single answer that has come during the whole test.</p>
{run('heap')}
<h3>A rough calculation</h3>
<p>The program works out how many users fit in. 4,096 MB are there. 512 are set aside for JMeter itself. For each user it assumes 1.5 MB.</p>
<p>(4,096 − 512) ÷ 1.5 = 2,389</p>
<p>The number of 1.5 is made up, and this is said in the program as well. It depends on your plan. If the answers are small, it can be 0.3. If each user downloads a photograph of 8 MB, it is more. How do you find out your own number? Run your plan with 50 users and look at how much memory is used, then with 100. The difference divided by 50 is what one user needs. It takes ten minutes. With this you know beforehand whether 2,000 will fit, and do not find out at 1,400.</p>
{cfg('Memory settings for JMeter', [
    ('HEAP', '-Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m', 'The default heap: start and maximum 1 GB'),
    ('bin/setenv.sh', 'export HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m"', 'macOS and Linux: read by bin/jmeter at every start'),
    ('bin/setenv.bat', 'set HEAP=-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m', 'Windows: read by bin/jmeter.bat at every start'),
    ('JVM_ARGS', 'JVM_ARGS="-Xms2g -Xmx2g" jmeter -n -t plan.jmx', 'For one run only'),
    ('GC_ALGO', '-XX:+UseG1GC -XX:MaxGCPauseMillis=250 -XX:G1ReservePercent=20', 'The default garbage collector settings')])}
<h3>Where to enter it, and where not</h3>
<p>It is tempting to open the start script and change the number in it. It would work. When you install the next version, it is gone, and nobody remembers what was changed.</p>
<p>So there is a place of its own for this. Create a small file with the name setenv.sh or setenv.bat in the folder bin. The start script looks at each start whether it exists, and reads it. When you change the version, you take this one file with you. For a single run, without a file, there is JVM_ARGS in front of the command.</p>
<p>Set the minimum and the maximum to the same value. If you allow 1 to 4 gigabytes, Java begins with a small table and gets a larger one several times during the test. Each time everything has to be put down and picked up again. This takes a moment, and in this moment your stopwatch stands still.</p>
<p>And do not take everything. If your laptop has 8 gigabytes and you give JMeter 7, then there is nothing left for the operating system. It begins to move things to the disk, and everything becomes a hundred times slower. Four are enough.</p>
{gotcha('A test that stops with java.lang.OutOfMemoryError usually has a View Results Tree listener switched on during load, or a heap that is too small. Switch the listener off, run in CLI mode, and raise HEAP in setenv.')}
<h3>A cause and not a lack</h3>
<p>If the error &ldquo;OutOfMemoryError&rdquo; comes, most people make the table larger. Sometimes this is right. But look first at what is lying on it. In nine of ten cases it is the View Results Tree. This is an element that keeps every single answer so that you can look at it later. With ten users this is wonderful. With a million answers no table in the world is large enough. A larger heap only means that it falls over after 20 minutes and not after five.</p>
''', kw=['heap', 'Xmx', 'setenv.sh', 'setenv.bat', 'JVM_ARGS', 'OutOfMemoryError', 'memory'])

K.lesson('trouble', 'When it does not start: common problems', f'''
<h3>When the lamp stays dark</h3>
<p>The lamp does not light up. A sensible person does not take it apart at once. They look at whether the plug is in. Then whether the fuse is all right. Then whether the bulb is broken. From the simple to the difficult.</p>
{table(['Message or problem', 'Cause', 'Fix'], [
    ['java is not recognized', 'No Java on PATH', 'Install the JDK and open a new terminal'],
    ['Unsupported class file major version', 'Java too old for this JMeter or a plugin', 'Use Java 17 or 21, check JAVA_HOME'],
    ['Odd errors in distributed mode', 'Spaces in the install path', 'Move JMeter to a path without spaces'],
    ['OutOfMemoryError', 'Heap too small or heavy listeners', 'Raise HEAP, disable View Results Tree, use CLI mode'],
    ['GUI text very small or blurry', 'Screen scaling', 'Options, Zoom In, or change the look and feel'],
    ['Plugin does not appear', 'Jar in the wrong folder, JMeter not restarted', 'Put it in lib/ext and restart']])}
<h3>Going through the table with a detective&rsquo;s eye</h3>
<p>&ldquo;java is not recognized&rdquo;. The adapter is missing, or the window is too old. New window, java -version, look.</p>
<p>&ldquo;Unsupported class file major version&rdquo;. This sentence sounds terrible and means something harmless: this part was built for a newer Java than the one you have. Nearly always there is an old Java about somewhere. echo $JAVA_HOME tells you which door it is knocking at. By the way, there are numbers in the message. 52 stands for Java 8, 61 for 17, 65 for 21. If it says 61, then somebody wants 17.</p>
<p>&ldquo;Odd errors in distributed mode&rdquo;. The space in the path. You know this one already.</p>
<p>The tiny writing in the window has nothing to do with an error at all. Your screen is sharper than the program expects. Under Options you will find Zoom In.</p>
<p>And the plugin that does not appear: usually it was put into lib and not into lib/ext, or JMeter was not started again after that.</p>
<h3>How to ask for help</h3>
<p>If none of this helps, somebody else may know. But help them. Do not write, &ldquo;It does not work.&rdquo; Write what you typed, what came back, word for word, which system you have, and what jmeter -v and java -version say. In the folder from which you started it there is also a file called jmeter.log. The last 20 lines of it nearly always contain the real reason.</p>
<p>While you are collecting all of this, something remarkable will happen quite often. You will notice the mistake yourself. It is the same as when you explain a problem to somebody and stop in the middle of the sentence.</p>
{see('jmeter', 'jm-gui', 'Tour of the JMeter GUI', 'The next chapter opens JMeter and walks through every part of the window.')}
''', kw=['troubleshooting', 'not recognized', 'Unsupported class file major version', 'look and feel', 'install problems'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Install Java, unpack JMeter, double click to start.</p>',
    '<p>JAVA_HOME, PATH, checksum, setenv with the heap.</p>',
    '<p>One pinned version per project, plugins listed, settings in git.</p>',
    '<p>Docker or machine images for identical load generators, automated setup in CI.</p>')}
{grow('Install and start JMeter.', 'Tune the heap and PATH.', 'Build identical load generator images.')}
{deep('why a JDK and not only a JRE', '<p>The HTTP(S) Test Script Recorder creates its own certificate authority to record HTTPS traffic, and it uses the keytool program for that. keytool ships with the JDK. That is why the manual says a JDK is better suited, even though plain test runs only need a runtime.</p>')}
<h3>A second example: setting up a mobile kitchen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A charity wants to cook for 400 people at a flood. It gets a field kitchen as a gift, a huge gas cooker on wheels. Selma is to get it running. She has never seen anything like it.</p>
<p>She does not begin with the cooker. She looks at what it needs. Gas, with a certain pressure. In the shed there are two bottles, an old one and a new one. The connection of the old one fits as well, but the pressure is too low, the flame would go out. On the bottle there is a number. She takes the new one, and on the old one she hangs a sign, &ldquo;Not for the field kitchen.&rdquo; Otherwise somebody will grab it in the dark. This is JAVA_HOME.</p>
<p>The regulator for the gas comes by post, in a parcel that has been opened. She calls the manufacturer and reads out the serial number. It is right. If it had not been, she would have sent it back. With gas one does not guess.</p>
<p>Then she looks for a place. Somebody suggests the corner between the wall and the container. It is protected from the wind. But the hose would have to go through a gap, and it would be bent. As long as only one flame is burning, this does not matter. With all six it would be a problem, on the first evening on which it counts. She takes the open place. This is the path without spaces.</p>
<p>Next to the cooker she hangs a board with the hooks for the lighter, the key and the extinguisher. Nobody should have to search. This is PATH.</p>
<p>Then she lights one single flame. It burns blue. She puts on a pot with two litres of water, and after a few minutes it is boiling. She does not cook for 400. She only wanted to know whether everything between the bottle and the pot is all right. This is jmeter -v.</p>
<p>And then she does the sum. A pot holds 50 litres, a portion is half a litre, so 100 people per pot. There are three pots. For 400 people it is not enough, she would have to cook twice. She borrows a fourth. If she had not calculated this now, she would have found out with 100 hungry people in front of her. This is the heap.</p>
<p>One thing goes wrong all the same. On the first evening there is a strange smell. Everybody wants to look at the cooker. Selma goes to the bottle first, and then along the hose, from the bottom to the top. At the second joint she finds it. It takes three minutes. She had only kept to the order.</p>
<p>In the evening she writes everything on one sheet of paper, with the numbers and a sketch. In the next year somebody else is standing there. He needs 40 minutes for what took her two days.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Installing is a chore that has nothing to do with testing.&rdquo; Half of all strange results come from here. An old Java, too small a heap, a version that nobody wrote down. If two people run the same plan and get different numbers, the first question is, &ldquo;What do you have installed?&rdquo; So write it down: which Java, which JMeter, how much heap. Three lines. They belong in every report.</p>
''', kw=['beginner', 'expert', 'Docker image', 'keytool'])

K.lesson('recap', 'Chapter summary', f'''
<p>Install Java and JMeter according to the steps for your system. When the large sign with 5.6.3 has appeared, write a small card with the following: which Java, where it lies, which JMeter, where it lies, how much heap, and which file you entered it in. Then let somebody else set it up on a second computer using only your card. Each question that they ask belongs on the card.</p>
<p>After that provoke a fault on purpose. Remove the bin folder from PATH, open a new window and type jmeter. Read the message calmly. Now you will recognise it when it comes at an inconvenient moment.</p>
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
