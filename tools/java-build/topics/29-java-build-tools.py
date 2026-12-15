# Chapter 29: building Java projects with Maven and Gradle. Why build tools exist, the standard folder layout, coordinates,
# the pom.xml, the Maven lifecycle and plugins, dependency scopes and the dependency tree, version conflicts, Gradle with the
# Kotlin DSL, tasks and configurations, wrappers, multi module builds and BOMs, and a CI pipeline. Every build here really runs.
from kit import part, j, sh, show, say, quiz, calc, panel

MODULE = ('🛠️', 'Professional Java', 'projava', 'The tools of a working Java developer: dates and time zones, Maven and Gradle builds, tests with JUnit and Mockito, and the design patterns teams use every day.')

POM = '''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>

  <!-- the coordinates: who made it, what it is called, which version -->
  <groupId>com.shop</groupId>
  <artifactId>tipcalc</artifactId>
  <version>1.0.0</version>
  <packaging>jar</packaging>

  <properties>
    <maven.compiler.release>25</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>

  <dependencies>
    <dependency>
      <groupId>org.apache.commons</groupId>
      <artifactId>commons-lang3</artifactId>
      <version>3.20.0</version>
    </dependency>
    <dependency>
      <groupId>org.junit.jupiter</groupId>
      <artifactId>junit-jupiter</artifactId>
      <version>6.1.3</version>
      <scope>test</scope>
    </dependency>
  </dependencies>
</project>
'''

TIP = '''package com.shop;

import org.apache.commons.lang3.StringUtils;

public class Tip {
    public static double tip(double bill, int percent) {
        return Math.round(bill * percent) / 100.0;
    }

    public static void main(String[] args) {
        System.out.println(StringUtils.center(" Tip calculator ", 30, '*'));
        System.out.println("Tip on 850 at 10%: " + tip(850, 10));
    }
}
'''

TIPTEST = '''package com.shop;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;

class TipTest {
    @Test
    void tenPercent() {
        assertEquals(85.0, Tip.tip(850, 10));
    }
}
'''

GRADLE = '''plugins {
    application                       // adds compile, test, jar and run tasks
}

group = "com.shop"
version = "1.0.0"

java {
    toolchain { languageVersion = JavaLanguageVersion.of(25) }
}

repositories {
    mavenCentral()
}

dependencies {
    implementation("org.apache.commons:commons-lang3:3.20.0")
    testImplementation("org.junit.jupiter:junit-jupiter:6.1.3")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

application {
    mainClass = "com.shop.Tip"
}

tasks.test {
    useJUnitPlatform()
}
'''

SRC = {'src/main/java/com/shop/Tip.java': TIP, 'src/test/java/com/shop/TipTest.java': TIPTEST}
MVN = dict(SRC, **{'pom.xml': POM})
GRD = dict(SRC, **{'build.gradle.kts': GRADLE, 'settings.gradle.kts': 'rootProject.name = "tipcalc"\n'})

CODES = {
    'pom': show(POM, 'pom.xml: the whole description of a small Maven project', lang='html', note='The file used by the real builds below',
                result='Coordinates, the Java version, one library for the app and one only for tests.'),
    'layout': sh(MVN, 'find . -type f | sort', 'The standard folder layout every Maven and Gradle project shares', shown='$ find . -type f | sort', keep=['src/main/java/com/shop/Tip.java', 'src/test/java/com/shop/TipTest.java']),
    'mvnpkg': sh(MVN, 'mvn -B -ntp package 2>&1 | grep -E "^\\[INFO\\] (--- |Building jar|Tests run:|BUILD|Compiling)" && ls target/*.jar',
                 'mvn package runs every phase up to package', shown='$ mvn package', keep=[], replace=[(r'/tmp/\S*/target', 'target')]),
    'mvnfail': sh(dict(MVN, **{'src/test/java/com/shop/TipTest.java': TIPTEST.replace('85.0, Tip.tip(850, 10)', '80.0, Tip.tip(850, 10)')}),
                  'mvn -B -ntp package 2>&1 | grep -E "^\\[(ERROR|INFO)\\] (Tests run:|BUILD|  TipTest|Failures)" | head -5',
                  'A failing test stops the build before a jar is made', shown='$ mvn package', keep=['src/test/java/com/shop/TipTest.java']),
    'tree': sh(MVN, 'mvn -B -ntp dependency:tree 2>&1 | grep -E "^\\[INFO\\] (com\\.shop|[+|\\\\ ])" | sed "s/^\\[INFO\\] //" | grep -v "from pom"',
               'mvn dependency:tree shows every library, including the ones your libraries need', shown='$ mvn dependency:tree', keep=[]),
    'gradle': sh(GRD, 'gradle --no-daemon --console=plain build run 2>&1 | grep -vE "^(Consider enabling|$|BUILD SUCCESSFUL|[0-9]+ actionable|To honour|Daemon will)"',
                 'gradle build run: the same project built by Gradle', shown='$ gradle build run', keep=['build.gradle.kts', 'settings.gradle.kts']),
    'gradledeps': sh(GRD, 'gradle --no-daemon -q dependencies --configuration testRuntimeClasspath 2>&1 | grep -E "^[+|\\\\]"',
                     'Gradle configurations: what is on the test runtime classpath', shown='$ gradle -q dependencies --configuration testRuntimeClasspath', keep=[]),
    'wrapper': sh(GRD, 'gradle --no-daemon -q wrapper && find gradlew gradle -type f | sort && grep distributionUrl gradle/wrapper/gradle-wrapper.properties',
                  'The wrapper pins the Gradle version inside the project', shown='$ gradle wrapper', keep=[]),
    'multi': show('''
<!-- parent pom.xml of a multi module project -->
<modules>
  <module>shop-core</module>
  <module>shop-api</module>
</modules>

<dependencyManagement>              <!-- versions decided once, for every module -->
  <dependencies>
    <dependency>
      <groupId>org.junit</groupId>
      <artifactId>junit-bom</artifactId>
      <version>6.1.3</version>
      <type>pom</type>
      <scope>import</scope>         <!-- a BOM: one version for the whole JUnit family -->
    </dependency>
  </dependencies>
</dependencyManagement>
''', 'A parent POM with modules and a BOM', lang='html', result='Every module inherits the same versions, so shop-core and shop-api never disagree.'),
    'gradlemulti': show('''
// settings.gradle.kts
rootProject.name = "shop"
include("shop-core", "shop-api")

// gradle/libs.versions.toml, the version catalog
[versions]
junit = "6.1.3"
[libraries]
commons-lang3 = "org.apache.commons:commons-lang3:3.20.0"
junit-bom = { module = "org.junit:junit-bom", version.ref = "junit" }

// shop-api/build.gradle.kts
dependencies {
    implementation(project(":shop-core"))     // another module of the same build
    implementation(libs.commons.lang3)        // from the catalog
    testImplementation(platform(libs.junit.bom))
}
''', 'The same idea in Gradle: included builds and a version catalog', lang='js', result='Modules depend on each other with project(...) and share versions through libs.versions.toml.'),
    'ci': show('''
# .github/workflows/build.yml
name: build
on: [push, pull_request]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-java@v5
        with:
          distribution: temurin
          java-version: 25
          cache: maven                 # reuses ~/.m2 between runs
      - run: ./mvnw -B verify          # the wrapper, so CI uses the same Maven as you
''', 'A CI pipeline that builds and tests on every push', lang='yaml', result='GitHub Actions installs JDK 25, restores the dependency cache and runs every test.'),
}

DG = {
    'resolve': {'t': 'Where a dependency comes from', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['pom', 30, 120, 190, 60, 'pom.xml', {'c': 5, 'sub': 'commons-lang3 3.20.0'}],
              ['local', 300, 30, 250, 60, 'Local repository', {'c': 1, 'sub': '~/.m2/repository'}],
              ['central', 300, 210, 250, 60, 'Maven Central', {'c': 2, 'sub': 'repo.maven.apache.org'}],
              ['cp', 640, 120, 230, 60, 'Classpath', {'c': 4, 'sub': 'javac and java use it'}]],
        'e': [['pom', 'local', {'t': '1. look here first', 'id': 'a'}], ['local', 'central', {'t': '2. not found', 'id': 'b'}],
              ['central', 'local', {'t': '3. download and keep', 'id': 'c', 'd': 1}], ['local', 'cp', {'t': '4. use', 'id': 'd'}]],
        'st': [[['pom'], 'The build file names each library by its coordinates: groupId, artifactId and version.'],
               [['local', 'a'], 'Maven first looks in the local repository on your disk. Gradle has its own cache in ~/.gradle/caches.'],
               [['central', 'b'], 'If the file is not there, it is fetched from a remote repository, Maven Central by default, or a company mirror such as Nexus or Artifactory.'],
               [['local', 'c'], 'The jar and its pom are saved locally, so the next build works offline and fast.'],
               [['cp', 'd'], 'The jar is put on the classpath for compiling and running. Its own dependencies are found the same way, again and again.']]},
}

PARTS = [
    part('why', '🧰', 'Why build tools exist', '''
<p>Think of a big cooking order for a wedding. Someone must buy the right ingredients in the right amounts, cook in the right order, taste every dish, and pack it all for delivery. A build tool does that job for code. It downloads the libraries your project needs, compiles in the right order, runs every test, and packs the result into a jar, every time the same way, on every laptop and on the CI server.</p>
<p>Without one, teams copied jar files by hand into a <code>lib</code> folder and wrote long <code>javac</code> commands. Versions drifted, builds worked on one machine and failed on another. Apache <b>Maven</b> (2004) fixed this with a standard layout and a central repository of libraries. <b>Gradle</b> (2008) kept the same repository and layout and added a programmable build script. Android projects use Gradle, and most enterprise Java projects use one of the two. In Java job descriptions both appear far more often than any other build tool.</p>
<p>Both tools agree on where things live, so any Java developer can open any project:</p>
[[layout]]
''', kw=['build tool', 'Maven', 'Gradle', 'Ant', 'why build tools', 'standard directory layout', 'src/main/java', 'src/test/java', 'reproducible builds']),
    part('pom', '📄', 'Maven: the pom.xml and coordinates', '''
<p>A Maven project is described by one file, <b>pom.xml</b> (Project Object Model). Every library in the world is named by three <b>coordinates</b>: <code>groupId</code> (usually a reversed domain, such as org.apache.commons), <code>artifactId</code> (the name) and <code>version</code>. Together they work like a full postal address.</p>
[[pom]]
<p>The <code>scope</code> says when a library is needed. <code>compile</code> (the default) is needed always. <code>test</code> only for tests, so JUnit never ships to customers. <code>provided</code> is supplied by the server at run time, such as the servlet API. <code>runtime</code> is needed to run but not to compile, such as a JDBC driver.</p>
<div class="viz" data-viz="flow" data-k="resolve"></div>
''', kw=['pom.xml', 'Project Object Model', 'groupId', 'artifactId', 'version', 'coordinates', 'dependency scope', 'compile scope', 'test scope', 'provided scope', 'runtime scope', 'Maven Central', 'local repository', '~/.m2']),
    part('lifecycle', '🔁', 'The Maven lifecycle and plugins', '''
<p>Maven builds in fixed <b>phases</b>: validate, compile, test, package, verify, install and deploy. Asking for one phase runs every phase before it. Each phase does its work through <b>plugin goals</b>, for example <code>compiler:compile</code> and <code>surefire:test</code>.</p>
<div class="viz" data-viz="jmvn"></div>
[[mvnpkg]]
<p>Tests are a gate. If one test fails, the build stops and no jar is produced, so broken code never reaches the next step.</p>
[[mvnfail]]
<div class="tw"><table class="jt"><tr><th>Command</th><th>What it does</th></tr>
<tr><td><code>mvn clean</code></td><td>deletes the target folder</td></tr>
<tr><td><code>mvn test</code></td><td>compiles and runs the unit tests</td></tr>
<tr><td><code>mvn package</code></td><td>makes the jar in target</td></tr>
<tr><td><code>mvn verify</code></td><td>also runs integration tests and checks, what CI usually runs</td></tr>
<tr><td><code>mvn install</code></td><td>copies the jar into your local repository for other projects</td></tr>
<tr><td><code>mvn -DskipTests package</code></td><td>skips tests, fine for a quick try, never for a release</td></tr></table></div>
''', kw=['Maven lifecycle', 'phases', 'mvn compile', 'mvn test', 'mvn package', 'mvn verify', 'mvn install', 'mvn clean', 'plugins', 'goals', 'surefire', 'maven-compiler-plugin', 'skipTests']),
    part('deps', '🌳', 'Transitive dependencies and version conflicts', '''
<p>Libraries use other libraries. JUnit needs opentest4j and apiguardian, and those may need more. These are <b>transitive dependencies</b>, and the build tool fetches them for you. <code>dependency:tree</code> shows the whole family tree:</p>
[[tree]]
<p>Trouble starts when two libraries want different versions of the same third library. Only one can be on the classpath. <b>Maven</b> picks the version <b>nearest</b> to your project in the tree, and the first one declared if two are equally near. <b>Gradle</b> picks the <b>highest</b> version requested. The wrong choice shows up later as <code>NoSuchMethodError</code> or <code>ClassNotFoundException</code> at run time.</p>
<div class="viz" data-viz="jresolve"></div>
<p>The fix is to decide the version yourself: declare it directly, put it in <code>dependencyManagement</code>, or import a <b>BOM</b> (bill of materials) that lists matching versions for a whole family of libraries. Security matters here too. In December 2021 the Log4Shell flaw in Log4j 2 reached thousands of applications as a transitive dependency, and teams used <code>dependency:tree</code> to find where it hid.</p>
''', kw=['transitive dependencies', 'dependency tree', 'mvn dependency:tree', 'version conflict', 'nearest wins', 'dependency mediation', 'Gradle highest version', 'NoSuchMethodError', 'dependencyManagement', 'BOM', 'exclusions', 'Log4Shell']),
    part('gradle', '🐘', 'Gradle: tasks, configurations and the Kotlin DSL', '''
<p>Gradle describes the same project with a script, <code>build.gradle.kts</code>, written in Kotlin (older projects use Groovy in <code>build.gradle</code>). Instead of phases, Gradle has <b>tasks</b> that depend on each other, and it skips any task whose inputs did not change, so repeat builds are fast.</p>
[[gradle]]
<p>Where Maven has scopes, Gradle has <b>configurations</b>. <code>implementation</code> is needed to compile and run, <code>testImplementation</code> only for tests, <code>runtimeOnly</code> only at run time, and <code>api</code> (from the java-library plugin) also exposes the library to projects that use yours.</p>
[[gradledeps]]
<p>Gradle draws the tree with a few marks. <code>(*)</code> means this part was already shown above. <code>(c)</code> is a constraint, a version rule that comes from a BOM, here the JUnit BOM. <code>-&gt; 6.1.3</code> on the last line means no version was written for the launcher, so Gradle took 6.1.3 from that BOM.</p>
<div class="tw"><table class="jt"><tr><th></th><th>Maven</th><th>Gradle</th></tr>
<tr><td>Build file</td><td>pom.xml, declarative XML</td><td>build.gradle.kts, a Kotlin script</td></tr>
<tr><td>Unit of work</td><td>phases and plugin goals</td><td>tasks in a graph</td></tr>
<tr><td>Speed tricks</td><td>simple and predictable</td><td>up to date checks, build cache, daemon</td></tr>
<tr><td>Conflicts</td><td>nearest version wins</td><td>highest version wins</td></tr>
<tr><td>Common in</td><td>enterprise and Spring projects</td><td>Android, Kotlin and large builds</td></tr></table></div>
''', kw=['Gradle', 'build.gradle.kts', 'Kotlin DSL', 'Groovy DSL', 'tasks', 'task graph', 'implementation', 'api', 'testImplementation', 'runtimeOnly', 'configurations', 'incremental build', 'build cache', 'Gradle daemon', 'toolchains']),
    part('wrapper', '📦', 'Wrappers, multi module builds and BOMs', '''
<p>A project should not depend on which Maven or Gradle version happens to be installed. The <b>wrapper</b> is a tiny script plus a properties file kept in the project. Running <code>./gradlew build</code> or <code>./mvnw verify</code> downloads exactly the pinned version the first time, so every laptop and CI server builds the same way.</p>
[[wrapper]]
<p>Large applications are split into <b>modules</b>, for example core logic, a REST API and a batch job. A parent build lists the modules and decides library versions once for all of them.</p>
[[multi]]
[[gradlemulti]]
''', kw=['Maven wrapper', 'mvnw', 'Gradle wrapper', 'gradlew', 'gradle-wrapper.properties', 'multi module', 'parent POM', 'modules', 'version catalog', 'libs.versions.toml', 'platform', 'BOM import']),
    part('scenario', '🎬', 'Real world scenario: a new developer and a CI pipeline', '''
<div class="scenario"><b>The situation</b>A new developer joins a team on Monday. By lunch they must clone the project, build it, run every test and see their first change checked by CI.</div>
<p>With a wrapper and a standard layout, day one is three commands: <code>git clone</code>, <code>./mvnw verify</code>, and opening the project in the IDE, which reads pom.xml or build.gradle.kts and sets everything up. The same command runs on every push:</p>
[[ci]]
<div class="tw"><table class="jt"><tr><th>Good habit</th><th>Why</th></tr>
<tr><td>Commit the wrapper files</td><td>everyone uses the same tool version</td></tr>
<tr><td>Pin every version, avoid ranges such as [1.0,)</td><td>builds stay repeatable</td></tr>
<tr><td>Run <code>verify</code> or <code>build</code> in CI on every pull request</td><td>broken code is caught before merge</td></tr>
<tr><td>Scan dependencies (OWASP Dependency-Check, Dependabot)</td><td>known security holes are flagged early</td></tr>
<tr><td>Use a company mirror (Nexus, Artifactory)</td><td>faster builds and control over what is downloaded</td></tr></table></div>
''', kw=['onboarding', 'CI pipeline', 'GitHub Actions', 'setup-java', 'dependency cache', 'mvnw verify', 'Dependabot', 'OWASP Dependency-Check', 'Nexus', 'Artifactory']),
]

INFO = {'title': 'Builds without surprises', 'panels': [
    panel([['e', '📄'], ['t', 'groupId : artifactId : version', {'b': 1, 'size': 10}]], 'Coordinates', 'Every library has an address.', 'Maven Central serves them.'),
    panel([['e', '🔁'], ['t', 'compile → test → package', {'b': 1, 'size': 10}]], 'Lifecycle', 'One phase runs all before it.', 'A failing test stops the jar.'),
    panel([['e', '🌳'], ['t', 'dependency:tree', {'b': 1}]], 'Transitive', 'Libraries bring libraries.', 'Decide conflicting versions yourself.'),
    panel([['e', '📦'], ['t', './gradlew build', {'b': 1}]], 'Wrapper', 'Same tool version everywhere.', 'Commit it with the code.')],
    'remember': 'A build tool downloads libraries by their coordinates, compiles, tests and packages in a fixed order. Maven uses pom.xml and phases, Gradle uses a Kotlin script and tasks. Check the dependency tree, pin versions with a BOM, and always build with the wrapper.'}

REAL = [
    ['🛡️', 'A bank in December 2021', 'Searched every service with dependency:tree to find Log4j 2 hidden as a transitive dependency during the Log4Shell alert, then forced a safe version through dependencyManagement.'],
    ['📱', 'Android apps', 'Every Android project is built by Gradle with the Android plugin, so app developers meet build.gradle.kts on their first day.'],
    ['🏢', 'A company with 200 services', 'Publishes one parent POM and BOM, so every team gets the same tested versions of Spring, Jackson and JUnit.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to building Java projects with Maven and Gradle. Every build on this page really ran.',
        'Maven और Gradle से Java projects build करने में स्वागत है। इस page का हर build सच में चला है।',
        'Maven ಮತ್ತು Gradle ಮೂಲಕ Java project build ಮಾಡಲು ಸ್ವಾಗತ.',
        'Maven ଏବଂ Gradle ସହିତ Java project build କରିବାକୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في بناء مشاريع Java باستخدام Maven وGradle، وكل عملية بناء في هذه الصفحة شُغّلت فعلًا.',
        'Willkommen zum Bauen von Java-Projekten mit Maven und Gradle. Jeder Build auf dieser Seite lief wirklich.'),
    say('why', 'Why', 'A build tool downloads libraries, compiles, tests and packages your code the same way on every machine.',
        'Build tool libraries download करता है, code compile, test और package करता है, हर machine पर एक जैसा।',
        'Build tool library ತರುತ್ತದೆ, compile, test, package ಮಾಡುತ್ತದೆ.',
        'Build tool library ଆଣେ, compile, test, package କରେ।',
        'تنزّل أداة البناء المكتبات وتترجم الشيفرة وتختبرها وتحزمها بالطريقة نفسها على كل جهاز.',
        'Ein Build-Tool lädt Bibliotheken, kompiliert, testet und verpackt deinen Code auf jedem Rechner gleich.'),
    say('pom', 'pom.xml', 'The pom file names every library by group id, artifact id and version. The scope says when it is needed.',
        'Pom file हर library को group id, artifact id और version से बताती है। Scope बताता है कि वह कब चाहिए।',
        'Pom file group id, artifact id, version ಮೂಲಕ library ಹೆಸರಿಸುತ್ತದೆ.',
        'Pom file group id, artifact id, version ଦ୍ୱାରା library ନାମ ଦିଏ।',
        'يسمّي ملف pom كل مكتبة بمعرّف المجموعة ومعرّف القطعة والإصدار، ويحدد النطاق متى تكون مطلوبة.',
        'Die pom-Datei nennt jede Bibliothek mit Group-ID, Artifact-ID und Version. Der Scope sagt, wann sie gebraucht wird.'),
    say('lifecycle', 'Lifecycle', 'Maven runs phases in order: compile, test, package, verify, install, deploy. If a test fails, no jar is made.',
        'Maven phases क्रम से चलाता है: compile, test, package, verify, install, deploy। अगर test fail हो तो jar नहीं बनता।',
        'Maven phase ಕ್ರಮವಾಗಿ ಓಡಿಸುತ್ತದೆ. Test ವಿಫಲವಾದರೆ jar ಇಲ್ಲ.',
        'Maven phase କ୍ରମରେ ଚଲାଏ। Test ବିଫଳ ହେଲେ jar ନାହିଁ।',
        'يشغّل Maven المراحل بالترتيب: الترجمة ثم الاختبار ثم التحزيم ثم التحقق ثم التثبيت ثم النشر، وإذا فشل اختبار لا يُصنع ملف jar.',
        'Maven führt Phasen der Reihe nach aus: compile, test, package, verify, install, deploy. Schlägt ein Test fehl, entsteht kein JAR.'),
    say('deps', 'Dependencies', 'Libraries bring their own libraries. When versions conflict, Maven picks the nearest and Gradle picks the highest. Decide important versions yourself.',
        'Libraries अपनी libraries साथ लाती हैं। Versions टकराने पर Maven सबसे पास वाला और Gradle सबसे ऊँचा चुनता है। ज़रूरी versions खुद तय करें।',
        'Maven ಹತ್ತಿರದದ್ದು, Gradle ದೊಡ್ಡದು ಆರಿಸುತ್ತದೆ.',
        'Maven ପାଖ, Gradle ବଡ଼ version ବାଛେ।',
        'تجلب المكتبات مكتباتها الخاصة، وعند تعارض الإصدارات يختار Maven الأقرب ويختار Gradle الأعلى، فحدد الإصدارات المهمة بنفسك.',
        'Bibliotheken bringen eigene Bibliotheken mit. Bei Konflikten nimmt Maven die nächste, Gradle die höchste Version. Lege wichtige Versionen selbst fest.'),
    say('gradle', 'Gradle', 'Gradle uses a Kotlin script with tasks. It skips tasks whose inputs did not change, so repeat builds are fast.',
        'Gradle tasks वाली Kotlin script इस्तेमाल करता है। जिन tasks के inputs नहीं बदले उन्हें छोड़ देता है, इसलिए दोबारा build तेज़ होते हैं।',
        'Gradle Kotlin script ಮತ್ತು task ಬಳಸುತ್ತದೆ.',
        'Gradle Kotlin script ଏବଂ task ବ୍ୟବହାର କରେ।',
        'يستخدم Gradle نصًا برمجيًا بلغة Kotlin مكوّنًا من مهام، ويتخطى المهام التي لم تتغير مدخلاتها فتصبح عمليات البناء المتكررة سريعة.',
        'Gradle nutzt ein Kotlin-Skript mit Tasks und überspringt Tasks ohne geänderte Eingaben, deshalb sind wiederholte Builds schnell.'),
    say('wrapper', 'Wrapper', 'The wrapper pins the build tool version inside the project. Big projects split into modules that share versions through a BOM.',
        'Wrapper build tool का version project में तय करता है। बड़े projects modules में बँटते हैं जो BOM से versions साझा करते हैं।',
        'Wrapper version ಸ್ಥಿರಗೊಳಿಸುತ್ತದೆ.',
        'Wrapper version ସ୍ଥିର କରେ।',
        'يثبّت الغلاف إصدار أداة البناء داخل المشروع، وتنقسم المشاريع الكبيرة إلى وحدات تتشارك الإصدارات عبر BOM.',
        'Der Wrapper legt die Version des Build-Tools im Projekt fest. Große Projekte teilen sich in Module, die Versionen über eine BOM teilen.'),
    say('scenario', 'Scenario', 'A new developer clones the project, runs the wrapper and the IDE sets everything up. CI runs the same command on every push.',
        'नया developer project clone करता है, wrapper चलाता है और IDE सब set कर देता है। CI हर push पर वही command चलाता है।',
        'ಹೊಸ developer clone ಮಾಡಿ wrapper ಓಡಿಸುತ್ತಾರೆ.',
        'ନୂଆ developer clone କରି wrapper ଚଲାନ୍ତି।',
        'ينسخ المطوّر الجديد المشروع ويشغّل الغلاف فتجهّز بيئة التطوير كل شيء، ويشغّل نظام CI الأمر نفسه مع كل دفع.',
        'Eine neue Entwicklerin klont das Projekt, startet den Wrapper, und die IDE richtet alles ein. CI führt bei jedem Push denselben Befehl aus.'),
]

QUIZ = [
    quiz('e', 'Which three values name a library in Maven?', ['groupId, artifactId and version', 'name, size and date', 'package, class and method', 'url, port and path'], 0, 'Coordinates.', 'For example org.apache.commons : commons-lang3 : 3.20.0.'),
    quiz('e', 'Where does Maven expect the main Java source files?', ['src/main/java', 'src/java', 'java/src/main', 'source'], 0, 'Standard layout.', 'Tests go in src/test/java.'),
    quiz('e', 'Which scope keeps JUnit out of the shipped application?', ['test', 'compile', 'provided', 'system'], 0, 'Only for tests.', 'Test scope libraries are on the classpath only when compiling and running tests.'),
    quiz('m', 'What does <code>mvn package</code> run?', ['Every phase from validate up to package', 'Only the package phase', 'Only the tests', 'install and deploy'], 0, 'Lifecycle order.', 'Asking for a phase runs all the phases before it.'),
    quiz('m', 'Two paths bring different versions of the same library. Which one does Maven pick?', ['The one nearest to your project in the tree', 'Always the highest', 'Always the lowest', 'Both, side by side'], 0, 'Dependency mediation.', 'Gradle picks the highest by default.'),
    quiz('m', 'Why commit <code>gradlew</code> and the wrapper properties file?', ['So everyone builds with the same Gradle version', 'To make the jar smaller', 'To skip tests', 'Because Gradle cannot run otherwise'], 0, 'Pinned versions.', 'The wrapper downloads the pinned version on first use.'),
    quiz('m', 'Which Gradle configuration matches Maven\'s compile scope for an application?', ['implementation', 'testImplementation', 'compileOnly', 'runtimeOnly'], 0, 'Needed to compile and run.', 'compileOnly is closer to Maven\'s provided scope.'),
    quiz('h', 'An app fails at run time with <code>NoSuchMethodError</code> after adding a library. What is the most likely cause?', ['A version conflict put an older copy of a library on the classpath', 'A syntax error', 'The JDK is too new', 'A missing semicolon'], 0, 'It compiled against one version and runs with another.', 'Run dependency:tree to see which version won.'),
    quiz('h', 'What does a BOM import in <code>dependencyManagement</code> do?', ['Sets matching versions for a family of libraries without adding them', 'Adds every library in the family to the classpath', 'Builds the project faster', 'Publishes the project'], 0, 'Bill of materials.', 'You still declare each library you use, but without a version.'),
    quiz('h', 'Why are repeat Gradle builds often much faster than the first?', ['Tasks whose inputs and outputs did not change are skipped', 'Gradle skips tests the second time', 'It uses a smaller JDK', 'It deletes the cache'], 0, 'UP-TO-DATE.', 'The build cache can even reuse outputs from other machines.'),
]

CALC = [
    calc('e', 'A Maven lifecycle has these phases in order: validate, compile, test, package, verify, install, deploy. How many phases does <code>mvn package</code> run?', '4', 'Count up to package.', ['<span class="eq">validate, compile, test, package = 4</span>']),
    calc('e', 'A project declares 2 libraries. Each one brings 3 others, and those bring none. How many libraries end up on the classpath?', '8', 'Direct plus transitive.', ['<span class="eq">2 + 2 × 3 = 8</span>']),
    calc('m', 'A clean build takes 90 seconds. With up to date checks, a change to one of 9 equal modules rebuilds only that module and the 2 that depend on it. About how many seconds does it take?', '30', 'Three of nine modules.', ['<span class="eq">90 × 3 ÷ 9 = 30 seconds</span>']),
    calc('m', 'Library A needs json 2.1 and library B needs json 2.4. Which json version does Gradle pick by default? Answer as a number.', '2.4', 'Highest wins.', ['Gradle upgrades to the highest version that was requested.']),
    calc('h', 'In the tree, your project uses A, which uses json 2.1. It also uses B, which uses C, which uses json 2.4. Which version does Maven pick?', '2.1', 'Nearest wins.', ['json 2.1 is at depth 2, json 2.4 is at depth 3.', 'Maven picks the nearer one, 2.1.']),
    calc('h', 'A CI build downloads 120 MB of dependencies at 20 MB per second. With the cache restored it downloads nothing. How many seconds does the cache save per run?', '6', 'Divide.', ['<span class="eq">120 ÷ 20 = 6 seconds</span>']),
    calc('x', 'A team runs 40 CI builds a day and the dependency cache saves 45 seconds per build. How many minutes are saved per day?', '30', 'Multiply, then convert.', ['<span class="eq">40 × 45 = 1800 seconds</span>', '<span class="eq">1800 ÷ 60 = 30 minutes</span>']),
]

T = {
    'slug': 'java-build-tools', 'title': 'Maven and Gradle: building real Java projects', 'short': 'Maven and Gradle', 'emoji': '🏗️', 'module': MODULE, 'minutes': 25, 'added': '2026-12-15',
    'lead': 'Real Java projects are not compiled by hand. A build tool downloads libraries, compiles, runs every test and packages the result the same way on every machine. This chapter builds one small project with Maven and with Gradle, for real, and explains the pom.xml, the lifecycle, dependency trees and conflicts, Gradle tasks, wrappers, multi module builds and CI.',
    'desc': 'Maven and Gradle explained with real builds: the standard layout, pom.xml and coordinates, scopes, the Maven lifecycle and plugins, transitive dependencies, the dependency tree and version conflicts, BOMs, Gradle with the Kotlin DSL, tasks and configurations, wrappers, multi module builds, version catalogs and a GitHub Actions pipeline.',
    'summary': 'Why build tools exist, the standard folder layout, pom.xml coordinates and scopes, the Maven lifecycle with a real package run and a failing test, the dependency tree, nearest wins against highest wins, Gradle tasks and configurations, wrappers, multi module builds and BOMs, and a CI pipeline.',
    'keywords': ['Maven', 'Gradle', 'pom.xml', 'build.gradle.kts', 'dependency', 'lifecycle', 'mvn package', 'dependency tree', 'version conflict', 'BOM', 'wrapper', 'mvnw', 'gradlew', 'multi module', 'CI'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
