# Chapter 45: from the jar to a service that can be replaced at noon. Layers, start time and the AOT cache, Spring AOT and a real
# native image, the graceful stop and signals, pool sizes measured, memory in a box with a real limit, and a rolling update under load.
# Checked in December 2026 with Boot 4.2.1. Every program runs while the page is built. The native example needs GRAALVM_HOME, the memory
# examples need root and a cgroup v1 memory group, see SPRING.md.
import os
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

P = 'src/main/java/com/example/shop/'
Y = 'src/main/resources/application.yaml'
MAIN = app_main('com.example.shop', 'ShopApplication')
NAME = 'spring:\n  application:\n    name: shop\n'
PGY = NAME + """  datasource:
    url: jdbc:postgresql://localhost:5432/shop
    username: app
    password: secret
"""
WEB = ['spring-boot-starter-webmvc', 'spring-boot-starter-actuator']
JPA = WEB + ['spring-boot-starter-data-jpa', 'org.postgresql:postgresql::runtime']
MENU = """package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
class Menu {

    @GetMapping("/menu")
    String menu() {
        return "Idli 40, Dosa 60, Vada 30";
    }
}
"""
SHOP = {P + 'ShopApplication.java': MAIN, P + 'Menu.java': MENU, Y: PGY}
LAYSH = """#!/bin/bash
# size and fingerprint of each layer
for layer in $1/*; do
  print=$(find $layer -type f | sort | xargs -r cat | sha256sum | cut -c1-12)
  echo "$(du -sk $layer | cut -f1) KB  $print  $(basename $layer)"
done
"""
DOCKER = """FROM eclipse-temurin:25-jdk AS builder
WORKDIR /builder
COPY target/*.jar application.jar
RUN java -Djarmode=tools -jar application.jar extract --layers --destination extracted

FROM eclipse-temurin:25-jre
WORKDIR /application
COPY --from=builder /builder/extracted/dependencies/ ./
COPY --from=builder /builder/extracted/spring-boot-loader/ ./
COPY --from=builder /builder/extracted/snapshot-dependencies/ ./
COPY --from=builder /builder/extracted/application/ ./
USER 1000
ENTRYPOINT ["java", "-jar", "application.jar"]
"""
MAINB = """package com.example.shop;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.metrics.buffering.BufferingApplicationStartup;

@SpringBootApplication
public class ShopApplication {

    public static void main(String[] args) {
        var shop = new SpringApplication(ShopApplication.class);
        shop.setApplicationStartup(new BufferingApplicationStartup(4096));
        shop.run(args);
    }
}
"""
STEPJ = """.timeline.events
| map({ms: (.duration | sub("PT"; "") | sub("S"; "") | tonumber? // 0 | . * 1000 | round),
       step: .startupStep.name,
       bean: ((.startupStep.tags[]? | select(.key == "beanName") | .value) // "")})
| sort_by(-.ms)[:10][] | "\\(.ms) ms  \\(.step)  \\(.bean)"
"""
MEAS = """#!/bin/bash
# five starts: the time until the first answer and the memory after it. Prints the middle one.
for i in 1 2 3 4 5; do
  begin=$(date +%s%N)
  "$@" --server.port=$SERVER_PORT > run.log 2>&1 & P=$!
  until curl -s -o /dev/null localhost:$SERVER_PORT/menu; do sleep 0.01; done
  end=$(date +%s%N)
  echo "$(( (end - begin) / 1000000 )) ms until the first answer, $(( $(awk '/VmRSS/ {print $2}' /proc/$P/status) / 1024 )) MB of memory"
  kill $P; wait $P 2>/dev/null
done | sort -n | sed -n 3p
"""
FIRST = """#!/bin/bash
# 500 requests, one after the other, just after the start
"$@" --server.port=$SERVER_PORT > run.log 2>&1 & P=$!
until grep -q "Started Shop" run.log; do sleep 0.05; done; sleep 1
for i in $(seq 1 500); do echo "url=localhost:$SERVER_PORT/menu"; echo 'output=/dev/null'; echo 'write-out=%{time_total}\\n'; done > urls
curl -s -K urls | awk '{t[NR] = $1 * 1000} END {printf "request 1: %.1f ms, request 2: %.1f ms, request 500: %.2f ms\\n", t[1], t[2], t[500]}'
kill $P; wait $P 2>/dev/null; true
"""
TRAIN = """#!/bin/bash
# a training run with real requests, ended with a normal stop
java -XX:AOTCacheOutput=busy.aot -jar shop-1.0.0.jar --server.port=$SERVER_PORT > train.log 2>&1 & P=$!
until curl -s -o /dev/null localhost:$SERVER_PORT/menu; do sleep 0.1; done
for i in $(seq 1 2000); do echo "url=localhost:$SERVER_PORT/menu"; echo 'output=/dev/null'; done > urls
curl -s -K urls
kill $P; wait $P 2>/dev/null; grep "is complete" train.log
"""
SALE = """package com.example.shop;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

@RestController
@ConditionalOnProperty("shop.sale")
class Sale {

    @GetMapping("/sale")
    String sale() {
        return "everything half price";
    }
}
"""
AP = """
        <executions>
          <execution>
            <id>process-aot</id>
            <goals><goal>process-aot</goal></goals>
          </execution>
        </executions>"""
NP = """
      <plugin>
        <groupId>org.graalvm.buildtools</groupId>
        <artifactId>native-maven-plugin</artifactId>
      </plugin>"""
GRAAL = os.environ.get('GRAALVM_HOME', '/tmp/java-3-graal/graalvm-community-openjdk-25.0.2+10.1')
PAY = """package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
class Till {

    @GetMapping("/menu")
    String menu() {
        return "Idli 40, Dosa 60, Vada 30";
    }

    @GetMapping("/pay")
    String pay(@RequestParam int seconds) throws InterruptedException {
        Thread.sleep(seconds * 1000L);
        return "paid";
    }
}
"""
CLOSE = """#!/bin/bash
# a guest is paying for three seconds, and after one second the shop is told to close
curl -sS -w ' (%{http_code})' "localhost:$SERVER_PORT/pay?seconds=3" > pay.txt 2>&1 & guest=$!
sleep 1
pkill -TERM -f "server.port=$SERVER_PORT"; begin=$(date +%s%N)
sleep 0.5
echo "new guest:    $(curl -sS localhost:$SERVER_PORT/menu 2>&1)"
wait $guest; echo "paying guest: $(cat pay.txt)"
while pgrep -f "server.port=$SERVER_PORT" > /dev/null; do sleep 0.05; done
echo "closed after $(( ($(date +%s%N) - begin) / 100000000 )) tenths of a second"
"""
STARTSH = """#!/bin/bash
echo "opening the shop"
java -jar "$1" --server.port=$SERVER_PORT > shop.log 2>&1
"""
STARTX = STARTSH.replace('java -jar', 'exec java -jar')
SIG = """#!/bin/bash
# start the shop with each script, then send the polite signal to the process that was started
for s in start.sh start-exec.sh; do
  bash $s $1 & P=$!
  until grep -q "Started Shop" shop.log 2>/dev/null; do sleep 0.2; done
  kill -TERM $P; sleep 2
  if pgrep -f "server.port=$SERVER_PORT" > /dev/null; then echo "$s: Java is still running and knows nothing"; pkill -KILL -f "server.port=$SERVER_PORT"
  else echo "$s: $(grep -o 'Graceful shutdown complete' shop.log), Java has stopped"; fi
  rm shop.log; sleep 0.5
done 2>/dev/null
"""
REPORT = """package com.example.shop;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.*;

@RestController
class Reports {

    private final JdbcClient db;

    Reports(JdbcClient db) {
        this.db = db;
    }

    @GetMapping("/count")
    long count() {
        return db.sql("select sum(i) from generate_series(1, 60000) i").query(Long.class).single();
    }

    @GetMapping("/wait")
    long waitForSomething() {
        return db.sql("select 1 from pg_sleep(0.02)").query(Long.class).single();
    }
}
"""
LOAD = """import java.net.*;
import java.net.http.*;
import java.util.concurrent.*;

/* Load.java address guests seconds: each guest asks again as soon as he has his answer */
void main(String[] args) throws Exception {
    var client = HttpClient.newHttpClient();
    var question = HttpRequest.newBuilder(URI.create(args[0])).build();
    int guests = Integer.parseInt(args[1]), seconds = Integer.parseInt(args[2]);
    var times = new ConcurrentLinkedQueue<Long>();
    long warm = System.nanoTime() + 3_000_000_000L, end = warm + seconds * 1_000_000_000L;
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int g = 0; g < guests; g++) pool.submit(() -> {
            while (System.nanoTime() < end) {
                long begin = System.nanoTime();
                client.send(question, HttpResponse.BodyHandlers.discarding());
                if (begin > warm) times.add(System.nanoTime() - begin);
            }
            return null;
        });
    }
    var t = times.stream().sorted().toList();
    IO.println("%4d answers a second, half of them within %4d ms".formatted(t.size() / seconds, t.get(t.size() / 2) / 1_000_000));
}
"""
POOLS = """#!/bin/bash
for n in 1 2 4 8 16 64; do
  java -jar $1 --server.port=$SERVER_PORT --spring.datasource.hikari.maximum-pool-size=$n > pool.log & P=$!
  until grep -q "Started Shop" pool.log; do sleep 0.2; done
  printf "pool %2d: " $n; java Load.java http://localhost:$SERVER_PORT/$2 64 6
  kill $P; wait $P 2>/dev/null
done; true
"""
CELLAR = """package com.example.shop;

import java.util.*;
import org.springframework.web.bind.annotation.*;

@RestController
class Cellar {

    private final List<byte[]> boxes = new ArrayList<>();

    @PostMapping("/boxes")
    String keep(@RequestParam int mb) {
        for (int i = 0; i < mb; i++) boxes.add(new byte[1024 * 1024 - 16]);
        return boxes.size() + " MB in the cellar";
    }
}
"""
BOX = """#!/bin/bash
# box.sh 512m command: run a command in a group that may use only so much memory
box=/sys/fs/cgroup/memory/shop-box
mkdir -p $box; echo $1 > $box/memory.limit_in_bytes; shift
echo $$ > $box/cgroup.procs
exec "$@"
"""
TRY = """#!/bin/bash
# try.sh percent mb mb ...: the shop in a box of 512 MB, then things for the cellar
exec 2>/dev/null
used() { echo "$(( $(awk '/VmRSS/ {print $2}' /proc/$P/status) / 1024 )) MB in use"; }
bash box.sh 512m java -XX:MaxRAMPercentage=$1 $OPTS -jar target/shop-1.0.0.jar --server.port=$SERVER_PORT > run.log 2>&1 & P=$!; shift
until curl -s -o /dev/null localhost:$SERVER_PORT/menu; do sleep 0.1; done
echo "open, $(used)"
for mb in "$@"; do
  answer=$(curl -s -X POST -w ' (%{http_code})' "localhost:$SERVER_PORT/boxes?mb=$mb"); echo "$mb MB more: $answer"
  sleep 0.5; kill -0 $P && echo "  alive, $(used)" || break
done
grep -o "OutOfMemoryError.*space" run.log | head -1
kill $P; wait $P; echo "exit code $?"
"""
MENUV = """package com.example.shop;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;

@RestController
class Menu {

    private final String version;

    Menu(@Value("${shop.version:1}") String version) {
        this.version = version;
    }

    @GetMapping("/menu")
    String menu() throws InterruptedException {
        Thread.sleep(100);
        return "version " + version;
    }
}
"""
DOOR = """import com.sun.net.httpserver.HttpServer;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.time.Duration;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

/* The front door gives each guest to the next copy on the list. It reads the list once a second. */
void main(String[] args) throws Exception {
    var list = new AtomicReference<>(Files.readAllLines(Path.of("copies.txt")));
    Executors.newSingleThreadScheduledExecutor(Thread.ofPlatform().daemon().factory()).scheduleAtFixedRate(() -> {
        try { list.set(Files.readAllLines(Path.of("copies.txt"))); } catch (Exception e) { }
    }, 1, 1, TimeUnit.SECONDS);
    var next = new AtomicInteger();
    var client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
    var door = HttpServer.create(new InetSocketAddress("127.0.0.1", Integer.parseInt(args[0])), 100);
    door.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
    door.createContext("/", guest -> {
        var copies = list.get();
        var port = copies.get(Math.floorMod(next.getAndIncrement(), copies.size()));
        int status = 502;
        byte[] body = "nobody there".getBytes();
        try {
            var question = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + guest.getRequestURI())).timeout(Duration.ofSeconds(5)).build();
            var answer = client.send(question, HttpResponse.BodyHandlers.ofByteArray());
            status = answer.statusCode();
            body = answer.body();
        } catch (Exception e) { }
        guest.sendResponseHeaders(status, body.length);
        guest.getResponseBody().write(body);
        guest.close();
    });
    door.start();
}
"""
GUESTS = """import java.net.*;
import java.net.http.*;
import java.util.concurrent.*;

/* 50 guests a second, whether or not the ones before them have been served */
void main(String[] args) throws Exception {
    var client = HttpClient.newHttpClient();
    var question = HttpRequest.newBuilder(URI.create(args[0])).build();
    var answers = new ConcurrentSkipListMap<String, Integer>();
    try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 50 * Integer.parseInt(args[1]); i++) {
            pool.submit(() -> {
                String text;
                try { var a = client.send(question, HttpResponse.BodyHandlers.ofString()); text = a.statusCode() + " " + a.body(); }
                catch (Exception e) { text = "no answer"; }
                answers.merge(text, 1, Integer::sum);
            });
            Thread.sleep(20);
        }
    }
    answers.forEach((text, n) -> IO.println(n + " times " + text));
}
"""
ROLL = """#!/bin/bash
# roll.sh signal wait: two copies of version 1 are replaced by two of version 2, while guests keep coming
exec 2>/dev/null
front=8645; declare -A pid
up() { java -jar target/shop-1.0.0.jar --server.port=$1 --shop.version=$2 $3 > $1.log & pid[$1]=$!
  until curl -sf -o /dev/null localhost:$1/actuator/health/readiness; do sleep 0.2; kill -0 ${pid[$1]} || return 1; done; }
list() { printf '%s\\n' "$@" > copies.new; mv copies.new copies.txt; }
swap() { # new port, old port, the port that stays
  up $1 2 $BAD || { echo "copy $1 did not get ready, nothing was replaced"; return 1; }
  list $1 $3; sleep $wait; kill -$signal ${pid[$2]}; sleep 1; }
signal=$1; wait=$2
up 8646 1; up 8647 1; list 8646 8647
java Door.java $front & door=$!; until curl -s -o /dev/null localhost:$front/menu; do sleep 0.2; done
java Guests.java http://localhost:$front/menu 20 & guests=$!; sleep 2
swap 8648 8646 8647 && swap 8649 8647 8648
wait $guests; kill $door ${pid[@]}; wait; true
"""
K8S = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 3
  strategy:
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
  selector:
    matchLabels: { app: shop }
  template:
    metadata:
      labels: { app: shop }
    spec:
      terminationGracePeriodSeconds: 45
      containers:
        - name: shop
          image: registry.example.com/shop:2.4.1
          env:
            - { name: JAVA_TOOL_OPTIONS, value: "-XX:MaxRAMPercentage=60 -XX:+ExitOnOutOfMemoryError" }
          resources:
            requests: { cpu: "1", memory: 768Mi }
            limits: { memory: 768Mi }
          startupProbe:
            httpGet: { path: /actuator/health/liveness, port: 8080 }
            periodSeconds: 2
            failureThreshold: 30
          readinessProbe:
            httpGet: { path: /actuator/health/readiness, port: 8080 }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /actuator/health/liveness, port: 8080 }
            periodSeconds: 10
          lifecycle:
            preStop:
              sleep: { seconds: 10 }
"""
EXT = shell('java -Djarmode=tools -jar $JAR extract --destination app && cp *.sh app/')
JP = {'pom.xml': pom('shop', JPA), **SHOP}
ROLLF = {'pom.xml': pom('shop', WEB), P + 'ShopApplication.java': MAIN, P + 'Menu.java': MENUV, Y: NAME, 'Door.java': DOOR, 'Guests.java': GUESTS, 'roll.sh': ROLL}
MEMF = {**JP, P + 'Cellar.java': CELLAR, 'box.sh': BOX, 'try.sh': TRY}
FLAGS = 'java -XX:+PrintFlagsFinal -version 2>/dev/null | grep -E " (MaxHeapSize|UseSerialGC|UseG1GC) "'
APID = 'cd app && '
CODES = {
    'layers': boot({**JP, 'layers.sh': LAYSH}, [mvn(), shell('ls -lh $JAR | cut -d" " -f5-'), shell('java -Djarmode=tools -jar $JAR list-layers'), shell('java -Djarmode=tools -jar $JAR extract --layers --destination monday && bash layers.sh monday'),
        shell('sed -i "s/Vada 30/Vada 35/" src/main/java/com/example/shop/Menu.java'), mvn(), shell('java -Djarmode=tools -jar $JAR extract --layers --destination tuesday && bash layers.sh tuesday')], 'The same shop on Monday and on Tuesday', pg='shop', keep=['layers.sh'],
        notes={'layers.sh': [('sha256sum', 'A fingerprint of the content. The same fingerprint means that nothing has changed.')]}),
    'docker': show(DOCKER, 'Dockerfile', 'text', 'Not run here, because the machine that builds this page has no Docker', 'Each COPY line makes one layer. The order goes from what changes rarely to what changes with each release.'),
    'where': boot({**JP, P + 'ShopApplication.java': MAINB, Y: PGY + 'management.endpoints.web.exposure.include: startup\n', 'steps.jq': STEPJ}, [mvn(), start(keep='Started'), shell('curl -s localhost:8080/actuator/startup | jq -r -f steps.jq'), stop(keep='^$')], 'Where the time goes', pg='shop', keep=[P + 'ShopApplication.java', 'steps.jq'],
        notes={P + 'ShopApplication.java': [('BufferingApplicationStartup', 'Keeps up to 4,096 steps in memory, each with its duration.')]}),
    'fast': boot({**JP, 'measure.sh': MEAS}, [mvn(), shell('bash measure.sh java -jar $JAR'), EXT, shell(APID + 'bash measure.sh java -jar shop-1.0.0.jar'),
        shell(APID + 'java -XX:AOTCacheOutput=shop.aot -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar 2>&1 | grep "is complete"; ls -lh shop.aot | cut -d" " -f5-'),
        shell(APID + 'bash measure.sh java -XX:AOTCache=shop.aot -jar shop-1.0.0.jar'), shell('bash measure.sh java -XX:AOTCache=app/shop.aot -jar app/shop-1.0.0.jar')], 'Four ways to start the same shop', pg='shop', keep=['measure.sh'],
        notes={'measure.sh': [('until curl', 'The clock stops when the first guest gets an answer.'), ('VmRSS', 'The memory that the process really occupies.'), ('sed -n 3p', 'The middle of five, so that one unlucky start does not count.')]}),
    'aot': boot({**JP, 'pom.xml': pom('shop', JPA).replace('spring-boot-maven-plugin</artifactId>', 'spring-boot-maven-plugin</artifactId>' + AP), P + 'Sale.java': SALE, 'measure.sh': MEAS}, [mvn(keep='^$'),
        shell('find target/spring-aot/main/sources -name "*.java" | wc -l'), shell('tail -10 target/spring-aot/main/sources/com/example/shop/Menu__BeanDefinitions.java'),
        start('--shop.sale=true', keep='Started'), curl('-s -w " (%{http_code})" localhost:8080/sale'), stop(keep='^$'),
        start('--shop.sale=true', jvm=['-Dspring.aot.enabled=true'], keep='AOT', shown='java -Dspring.aot.enabled=true -jar target/shop-1.0.0.jar --shop.sale=true'), curl('-s -o /dev/null -w "%{http_code}" localhost:8080/sale'), stop(keep='^$'), EXT,
        shell(APID + 'java -Dspring.aot.enabled=true -XX:AOTCacheOutput=shop.aot -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar 2>&1 | grep "is complete"'),
        shell(APID + 'bash measure.sh java -jar shop-1.0.0.jar'), shell(APID + 'bash measure.sh java -Dspring.aot.enabled=true -jar shop-1.0.0.jar'), shell(APID + 'bash measure.sh java -Dspring.aot.enabled=true -XX:AOTCache=shop.aot -jar shop-1.0.0.jar')], 'Decided at build time', pg='shop', keep=['pom.xml', P + 'Sale.java'],
        notes={'pom.xml': [('process-aot', 'Let Spring decide about the beans while the project is built.')], P + 'Sale.java': [('ConditionalOnProperty', 'This bean exists only with the setting shop.sale.')]}),
    'native': boot({**JP, 'pom.xml': pom('shop', JPA, build_extra=NP), 'measure.sh': MEAS}, [
        shell(f'JAVA_HOME={GRAAL} GRAALVM_HOME={GRAAL} /opt/maven/bin/mvn -B -ntp -Pnative -DskipTests native:compile 2>&1', keep='Finished gen|Peak RSS|methods found|BUILD', shown='JAVA_HOME=/path/to/graalvm mvn -Pnative -DskipTests native:compile'),
        shell('ls -lh target/shop | cut -d" " -f5-'), shell('bash measure.sh target/shop'), shell('java -Djarmode=tools -jar $JAR extract --destination app; bash measure.sh java -jar app/shop-1.0.0.jar')], 'The shop without a JVM', pg='shop', keep=['pom.xml'],
        notes={'pom.xml': [('native-maven-plugin', 'The parent of Boot brings a profile named native that uses this plugin.')]}),
    'close': boot({'pom.xml': pom('shop', WEB), P + 'ShopApplication.java': MAIN, P + 'Till.java': PAY, Y: NAME, 'close.sh': CLOSE}, [mvn(), start(keep='Started'), shell('bash close.sh'), log(keep='raceful'), 
        stop(keep='^$'), start('--server.shutdown=immediate', keep='Started'), shell('bash close.sh'), stop(keep='^$'),
        start('--spring.lifecycle.timeout-per-shutdown-phase=1s', keep='Started'), shell('bash close.sh'), log(keep='raceful|phase'), stop(keep='^$')], 'Three ways to close a shop', keep=[P + 'Till.java', 'close.sh'],
        notes={'close.sh': [('curl -sS', 'The guest at the till, in the background.'), ('pkill -TERM', 'The polite signal, the same that Ctrl+C, docker stop and Kubernetes send.'), ('new guest', 'Half a second later somebody else wants to come in.')]}),
    'pid1': boot({'pom.xml': pom('shop', WEB), P + 'ShopApplication.java': MAIN, P + 'Till.java': PAY, Y: NAME, 'start.sh': STARTSH, 'start-exec.sh': STARTX, 'signal.sh': SIG}, [mvn(), shell('bash signal.sh $JAR')], 'The signal that nobody passed on', keep=['start.sh', 'start-exec.sh', 'signal.sh']),
    'pool': boot({**JP, P + 'Reports.java': REPORT, 'Load.java': LOAD, 'pools.sh': POOLS}, [mvn(), shell('bash pools.sh $JAR count'), shell('bash pools.sh $JAR wait')], 'Six pools and two kinds of work', pg='shop', keep=[P + 'Reports.java', 'Load.java', 'pools.sh'],
        notes={P + 'Reports.java': [('generate_series', 'Adds up 60,000 numbers. The database calculates the whole time.'), ('pg_sleep', 'Waits for 20 ms and calculates nothing.')], 'Load.java': [('guests', 'The third number is the seconds that are measured.'), ('warm', 'The first three seconds do not count.')]}),
    'box': boot(MEMF, [mvn(), shell('bash box.sh 512m ' + FLAGS), shell('bash box.sh 2g ' + FLAGS), shell('bash try.sh 25 60 60'), shell('bash try.sh 60 100 100'), shell('bash try.sh 90 100 100 100 100')], 'The shop in a box of 512 MB', pg='shop', keep=[P + 'Cellar.java', 'box.sh', 'try.sh'],
        notes={'box.sh': [('memory.limit_in_bytes', 'The limit. docker run --memory writes this number too.'), ('cgroup.procs', 'From now on this process and its children belong to the group.')], 'try.sh': [('MaxRAMPercentage', 'How much of the box the heap may take.'), ('exit code', '137 is 128 + 9, killed by the system.')]}),
    'nmt': boot(JP, [mvn(), start(jvm=['-Xmx256m', '-XX:+UseSerialGC', '-XX:NativeMemoryTracking=summary'], keep='Started', shown='java -Xmx256m -XX:+UseSerialGC -XX:NativeMemoryTracking=summary -jar target/shop-1.0.0.jar'),
        shell('jcmd $(pgrep -f "server.port=$SERVER_PORT") VM.native_memory summary scale=MB', keep=r'^Total|^- .*committed=[1-9]\d'), stop(keep='^$')], 'What lies in the box beside the heap', pg='shop', keep=[]),
    'roll': boot(ROLLF, [mvn(), shell('bash roll.sh KILL 0'), shell('bash roll.sh TERM 0'), shell('bash roll.sh TERM 2')], 'Changing the cooks while guests keep coming', keep=[P + 'Menu.java', 'Door.java', 'roll.sh'],
        notes={'Door.java': [('It reads the list once a second', 'So it learns of a change up to a second late. Every real load balancer has such a delay.'), ('502', 'The copy did not answer, so the guest gets an error.')], 'roll.sh': [('up()', 'Start a copy and wait until readiness says yes.'), ('list $1 $3', 'Take the old copy off the list, give the door time to read the new one, and only then send the signal.')]}),
    'k8s': show(K8S, 'deployment.yaml', 'text', 'Not run here, because this machine has no Kubernetes', 'The numbers are explained in the text above.'),
    'sol-cache': boot({**JP, 'measure.sh': MEAS}, [mvn(), EXT, shell(APID + 'java -XX:AOTCacheOutput=shop.aot -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar 2>&1 | grep "is complete"'),
        shell(APID + 'java -XX:AOTMode=on -XX:AOTCache=shop.aot -XX:+UseCompactObjectHeaders -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar', head=3),
        shell(APID + 'java -XX:AOTCacheOutput=shop.aot -XX:+UseCompactObjectHeaders -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar 2>&1 | grep "is complete"'),
        shell(APID + 'java -XX:AOTMode=on -XX:AOTCache=shop.aot -XX:+UseCompactObjectHeaders -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar > /dev/null; echo "exit code $?"'), shell(APID + 'bash measure.sh java -XX:AOTCache=shop.aot -XX:+UseCompactObjectHeaders -jar shop-1.0.0.jar')], 'A cache that must fit', pg='shop', keep=[]),
    'sol-train': boot({**JP, 'train.sh': TRAIN, 'first.sh': FIRST}, [mvn(), EXT, shell(APID + 'java -XX:AOTCacheOutput=shop.aot -Dspring.context.exit=onRefresh -jar shop-1.0.0.jar 2>&1 | grep "is complete"'), shell(APID + 'bash train.sh'),
        shell(APID + 'bash first.sh java -jar shop-1.0.0.jar'), shell(APID + 'bash first.sh java -XX:AOTCache=shop.aot -jar shop-1.0.0.jar'), shell(APID + 'bash first.sh java -XX:AOTCache=busy.aot -jar shop-1.0.0.jar')], 'Training with guests', pg='shop', keep=['train.sh', 'first.sh']),
    'sol-oom': boot(MEMF, [mvn(), shell('OPTS="-XX:+ExitOnOutOfMemoryError -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=last.hprof" bash try.sh 25 60 60'), shell('ls -lh last.hprof | cut -d" " -f5-')], 'Leave a note and go', pg='shop', keep=[]),
    'sol-stop': boot(ROLLF, [mvn(), shell('BAD=--server.tomcat.threads.max=many bash roll.sh TERM 2'), shell('grep -A4 "^Description" 8648.log')], 'A version that cannot start', keep=[]),
}

DG = {
    'road': {'t': 'From a change to a copy that serves guests', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['a', 20, 30, 190, 70, 'build once', {'c': 1, 'sub': 'tests, one jar'}],
              ['b', 250, 30, 190, 70, 'pack in layers', {'c': 1, 'sub': 'libraries apart'}],
              ['c', 480, 30, 190, 70, 'train', {'c': 2, 'sub': 'AOT cache, if you want'}],
              ['d', 690, 30, 190, 70, 'start a new copy', {'c': 2, 'sub': 'one more than needed'}],
              ['e', 690, 210, 190, 70, 'ready?', {'c': 4, 'sub': 'readiness says yes'}],
              ['f', 440, 210, 200, 70, 'old one off the list', {'c': 3, 'sub': 'wait, SIGTERM, finish'}],
              ['g', 150, 210, 230, 70, 'stop the release', {'c': 4, 'sub': 'the old ones go on'}]],
        'e': [['a', 'b', {'id': 'x1'}], ['b', 'c', {'id': 'x2'}], ['c', 'd', {'id': 'x3'}], ['d', 'e', {'id': 'x4'}], ['e', 'f', {'id': 'x5', 'l': 'yes'}], ['f', 'g', {'id': 'x6', 'l': 'if the next one fails'}]],
        'st': [[['a'], 'Build and test once. The same jar goes through all stages.'],
               [['b', 'x1'], 'Pack it so that only what has changed must travel.'],
               [['c', 'x2'], 'Let it start once in the build and keep the loaded classes.'],
               [['d', 'x3'], 'Start one new copy beside the old ones.'],
               [['e', 'x4'], 'Wait until it says that it can take guests.'],
               [['f', 'x5'], 'Take one old copy off the list, wait a moment, and send it the polite signal.'],
               [['g', 'x6'], 'If a new copy never gets ready, stop here. The old ones have not gone away.']]},
}

PARTS = [
    part('box', '📦', 'Packing for the move: a jar in layers', '''
<p>A baker sends a van to thirty shops each morning. In the van are the shelves, the ovens, the tills and one tray of fresh rolls. In the evening everything is thrown away, and on the next morning new shelves, new ovens, new tills and new rolls are on their way. Nobody would run a bakery like this. The shelves stay where they are, and only the rolls travel.</p>
<p>With programs many teams do exactly what this baker does. In chapter 1 you saw what lies in an executable jar: your own classes and a copy of each library. The shop of this chapter talks to PostgreSQL through JPA, and its jar has 52 MB. If you change one price, a new file of 52 MB is made, and it goes to every server. The rolls in it weigh 12 KB.</p>
<h3>What an image is, in five sentences</h3>
<p>Today most services travel as an <b>image</b>. An image is a packed folder tree with everything that a program needs, here a small Linux, Java and the shop. A program that is started from it runs in a <b>container</b>, which is an ordinary process that sees only its own files and may use only a limited amount of memory. An image is not one block. It is a pile of <b>layers</b>, and each layer holds the files that one line of its recipe has added. Each layer has a fingerprint, a number calculated from its content, and a server that already has a layer with this fingerprint does not fetch it again. The System Design course explains containers from the ground up, if you want to read more.</p>
<p>So the question is which files share a layer. If the whole jar is one file, it is one layer, and it is new each time. Boot can take the jar apart, sorted by how often things change.</p>
<h3>The shop on Monday and on Tuesday</h3>
<p>The jar has a second way to be started. With <code>-Djarmode=tools</code> it does not open the shop. It works on itself. We take it apart with <code>extract --layers</code>, then change the price of one dish, build again and take the new one apart too. The small script prints the size and the fingerprint of each layer.</p>
[[layers]]
<p>Compare the two lists. The layer <code>application</code> has 12 KB and another fingerprint on Tuesday. The layer <code>dependencies</code> has 52,700 KB and the same fingerprint on both days. The other two are empty here. <code>snapshot-dependencies</code> is for libraries that are still being worked on and change often, and <code>spring-boot-loader</code> is filled only if you unpack in a form that still uses the launcher of Boot.</p>
<p>Now the bill for thirty servers. With one jar it is 30 × 52 MB, about 1,560 MB for one changed price. With layers it is 30 × 12 KB, which is 360 KB. On a line with 100 megabits a second a server waits about four seconds for the first and nothing you could notice for the second. You release ten times a day, and thirty people wait for the pipeline. That is where it counts.</p>
<div class="viz" data-viz="jhlayer"></div>
<p>Change a library in the animation, and the gain is gone for this one release. That is all right, because it happens once a week and not ten times a day. The choice with the AOT cache belongs to the next part. Come back to it then.</p>
<h3>The recipe</h3>
<p>This is a <b>Dockerfile</b>, the recipe for the image. It follows the one in the <a href="https://github.com/spring-projects/spring-boot/blob/v4.2.1/documentation/spring-boot-docs/src/docs/antora/modules/reference/pages/packaging/container-images/dockerfiles.adoc">documentation of Boot</a>.</p>
[[docker]]
<p>It has two halves. The first one, called <code>builder</code>, holds a full JDK and takes the jar apart. The second half begins with a smaller image that has only what is needed to run Java, and copies the parts out of the first. What was only a tool stays behind. Then there are four <code>COPY</code> lines, and each one makes a layer.</p>
<p>The line <code>USER 1000</code> says that the shop does not run as the administrator of the container. If somebody ever gets into it through a hole in a library, he is a guest with few rights and not the owner. And the last line starts Java directly, written as a list in square brackets. Why this matters you will see when we close the shop.</p>
<h3>Without a recipe</h3>
<p>Boot can also build the image without a Dockerfile, with <code>mvn spring-boot:build-image</code>. It uses <b>buildpacks</b>, ready made rules that choose the Java version, the layers and the memory settings for you. You write no recipe, and security updates of the base come with a new build. The price is that you see less of what happens, and that the first build fetches a lot. A team with one or two services is often happier with buildpacks. A team that has to explain each file in the image to an auditor writes the recipe itself. Both need Docker or something like it on the machine that builds, and the machine of this page has none. That is why you see the recipe and not a run.</p>
<h3>One jar for all stages</h3>
<p>Build the image once and send the same one to test, to the trial shop and to production. What differs are settings from outside, as in chapter 9. If you build again for each stage, a library may have changed in between, and then you have tested one program and released another. Give the image a name that never moves, for example the number of the commit. The name <code>latest</code> points to something else tomorrow, and on a bad day nobody can say what is running.</p>
<p>Keep the last few images too. The quickest repair for a bad release is the one from yesterday, and it must still exist.</p>
<h3>What layers do not do</h3>
<p>A common belief is that layers make the image smaller. They do not. It is as large as before, and the first server that sees it fetches all of it. Layers make the <i>difference</i> between two releases small. If the size itself bothers you, look into the list of libraries. A starter that somebody added two years ago for an experiment costs more than any packing can save. And if your service is released once in three months to two servers, one jar and <code>scp</code> are perfectly good. The baker with one shop may carry the oven as well.</p>
''', kw=['layered jar', 'jarmode tools', 'extract --layers', 'layers.idx', 'Docker image', 'Dockerfile', 'multi stage build', 'container', 'buildpacks', 'spring-boot:build-image', 'image size', 'USER 1000', 'snapshot-dependencies', 'image tag latest', 'rollback image']),

    part('start', '⏱️', 'Three seconds before the first guest: startup and the AOT cache', '''
<p>Each morning a new cook comes into the kitchen. He opens every drawer, reads every label, tries where the pans are, and writes himself a plan. After half an hour he can begin. The next morning another new cook comes and does all of it again, in the same kitchen, with the same drawers. One day the owner has an idea. After the first cook has found everything, she takes a photograph of the kitchen and of his plan. The next cook gets the photograph.</p>
<p>A Java program is such a cook. With each start it opens the jars, reads thousands of class files, checks them, links them to each other, and then Spring looks around and makes its plan. On the next start all this knowledge is gone.</p>
<h3>Who waits for a start</h3>
<p>If a service is started twice a week, three seconds are nothing. They count in three cases. The number of copies follows the number of guests, and a new copy is needed <i>now</i>. Or a copy has died, and until the new one stands, the others carry its guests. Or you release often, and each release replaces twenty copies one after the other, so that 20 × 3 seconds are a minute of waiting. Add to this that a container often gets one core or less, while our test machine has four. There the same start may take ten seconds or more.</p>
<h3>Where the time goes</h3>
<p>Before you make something faster, look at where it is slow. Boot can write down each step of the start. For this it gets a <code>BufferingApplicationStartup</code>, and the address <code>/actuator/startup</code> shows the list. A line of <code>jq</code> sorts it.</p>
[[where]]
<p>The steps lie inside each other, so do not add them up. <code>spring.context.refresh</code> with 2,494 ms is nearly everything and contains the rest. Of this the <code>entityManagerFactory</code>, which is Hibernate, took 905 ms. Reading the configuration classes took 649 ms, and starting Tomcat 303 ms. Our own class <code>Menu</code> does not appear, since it needed less than 58 ms. In your program there may be a surprise in this list, for example a bean that asks another service in its constructor. This is the first thing to look for, because no trick below helps against it.</p>
<h3>The photograph</h3>
<p>Java 25 can take the photograph. It is called the <b>AOT cache</b>. AOT stands for ahead of time, which means <i>before it is needed</i>. You start the program once for practice, in the <b>training run</b>. When it ends, the JVM writes all loaded and linked classes into a file, together with notes about which methods were used much. At the next start it maps this file into memory, and most of the reading and checking is skipped.</p>
<p>It needs the unpacked form of the jar, with the libraries as ordinary files in <code>lib</code>. The option <code>-Dspring.context.exit=onRefresh</code> ends the training as soon as all beans are there, before the first guest. Our script measures what a guest would feel, the time from the command to the first answer.</p>
[[fast]]
<p>Go through the four results.</p>
<ol>
<li>The jar as it was built: 2,872 ms.</li>
<li>Unpacked: 2,789 ms. This is hardly a difference. In older versions of Boot it was larger, and 4.2 has become quicker at reading the packed jar.</li>
<li>Unpacked and with the cache: 1,319 ms. Less than half.</li>
<li>With the cache, but started from the folder above: 3,026 ms. The cache was there and did nothing.</li>
</ol>
<p>The file has 92 MB, more than the jar itself. That is the price. The memory in use was 305 MB with the cache and 284 MB without it, so do not expect a saving there. The JEP that brought the cache, <a href="https://openjdk.org/jeps/483">JEP 483</a>, measured Spring PetClinic and got from 4.5 to 2.6 seconds, a gain of 42 percent. Our 53 percent are in the same region, with a newer Java.</p>
<h3>The photograph of another kitchen</h3>
<p>Look once more at the fourth line. Nothing was wrong with the command. The shop opened, all answers were right, and there was no warning on the screen. The JVM had compared the path of the jar with the one from the training, <code>shop-1.0.0.jar</code> with <code>app/shop-1.0.0.jar</code>, and put the photograph aside. It has to be strict. If a class has changed and it used the old one, the program would do something that stands in no source file.</p>
<div class="viz" data-viz="jhcache"></div>
<p>It compares more than the path. The jar must have the same size and the same date. We ran <code>touch</code> on the jar, which changes nothing but the date, and the cache was refused. The Java version must be the same, and options that change how objects lie in memory must be the same. For production the default is right. A slow start is better than none. But in the build you should add <code>-XX:AOTMode=on</code>. Then a cache that does not fit ends the program with an error, and you find it out before your guests do.</p>
<p>In an image the safest way is to make the cache as the last step of the recipe, in the same folder and with the same Java that will use it later: <code>RUN java -XX:AOTCacheOutput=app.aot -Dspring.context.exit=onRefresh -jar application.jar</code>. This makes a layer of about 90 MB which is new at each release, whatever has changed. So you pay with the small releases of the last part. Look at it in the animation there. For one that starts often and is released rarely this is a good trade, for the opposite it is not.</p>
<p>One more thing about the training. At the build there is no database. Our shop connects to PostgreSQL at the start, so the training needs one, or settings that do without it. The <a href="https://github.com/spring-projects/spring-lifecycle-smoke-tests/blob/main/README.adoc#training-run-configuration">Spring team lists such settings</a>.</p>
<h3>The other trick: do not open the drawers</h3>
<p>There is a setting <code>spring.main.lazy-initialization=true</code>. Beans are then made only when somebody needs them. It looks good in a test of the start, and it only moves the work. The first guest waits instead. Worse, a wrong setting is found when the first guest comes and not at the start, when the old copies are still there. For development it can be pleasant. In production you want to know at the start whether everything fits.</p>
<h3>When three seconds are fine</h3>
<p>Many people believe that a slow start means a slow program. The two have little to do with each other. After the start the cook with the photograph works as fast as the one without. If your service runs with a fixed number of copies and is released twice a week in the quiet hours, leave all this out. A cache is one more thing that can be stale, and somebody has to know about it. Begin when you have measured that somebody waits.</p>
''', kw=['startup time', 'AOT cache', '-XX:AOTCacheOutput', '-XX:AOTCache', 'AOTMode', 'spring.context.exit', 'training run', 'CDS', 'class data sharing', 'JEP 483', 'JEP 514', 'JEP 515', 'BufferingApplicationStartup', '/actuator/startup', 'lazy-initialization', 'cold start', 'extracted jar']),

    part('early', '🏗️', 'Decided in the workshop: Spring AOT and native images', '''
<p>Two families want a wooden house. For the first one the carpenters come with a lorry full of beams. They measure the ground, ask what the family wants, saw and drill, and after some weeks the house stands. If the family changes its mind on the third day, that is no problem. For the second family all questions are answered in the workshop. The walls are cut there, with holes for each cable. On the site the house stands in one day. If somebody now wants a window in another place, he hears that this is no longer possible.</p>
<p>So far Spring was the first carpenter. At each start it looks around, reads settings and conditions, and decides which beans there should be. You know this from the conditions report in chapter 1. The question of this part is what happens if it decides in the workshop, while the project is being built.</p>
<h3>The plan becomes Java code</h3>
<p>The Maven plugin of Boot has a goal named <code>process-aot</code>. It runs through the first half of a start, up to the point where all beans are known but none exists yet. Then it writes the result down as Java source code. The project below has two controllers. <code>Sale</code> exists only if the setting <code>shop.sale</code> is there.</p>
[[aot]]
<p>For our small shop 139 source files were made. The one for <code>Menu</code> is easy to read. There is a class with the name of the bean, and <code>Menu::new</code> says how it is made. At the start nobody has to search packages, read annotations or guess constructors. The code just runs.</p>
<p>Now the sale. Started in the normal way with <code>--shop.sale=true</code>, the address answers. Started with <code>-Dspring.aot.enabled=true</code> and the same setting, it answers 404. The question whether there is a sale was asked in the workshop. At that time the setting was not there, so the plan has no such bean, and no setting of today brings it back. The program did not complain. This is the hole for the cable that nobody drilled.</p>
<p>Last the times. 2,771 ms in the normal way, 2,405 ms with the plan, 1,023 ms with plan and AOT cache together. The plan alone saves about an eighth. Together with the cache it is the quickest that we reached with a JVM.</p>
<h3>Leaving the JVM at home</h3>
<p>If all beans are known, one can go one step further. A <b>native image</b> is a program without a JVM. The tool <code>native-image</code> of <b>GraalVM</b> begins at the main method and follows each call to find out what could ever be reached. This is compiled to machine code, as with Go or Rust. All the rest is thrown away. The parent of Boot has a profile named <code>native</code>, which runs <code>process-aot</code> first. We built the shop with it, on the four cores of this machine.</p>
[[native]]
<p>The result starts and gives its first answer after 188 ms. The JVM version in the same run needed 2,914 ms. That is fifteen times as fast. The process uses 175 MB instead of 265. It is one file of 168 MB, and the machine that runs it needs no Java.</p>
<p>The other side is in the first lines. The build took more than three minutes and 7.7 GB of memory, on four busy cores. The normal build of this shop takes a few seconds. If you have 30 changes a day, this is an hour and a half of computing, and a small build machine with 4 GB will not even finish.</p>
<h3>A closed world</h3>
<p>The tool must know everything when it builds. This is called the <b>closed world</b>. Java programs like to do things that one cannot see in the code. They look for a class by its name, make a proxy at run time, load a file from the jar. Each of these must be announced in lists. Spring writes the lists for its own part and for your controllers and entities. For well known libraries there is a <a href="https://github.com/oracle/graalvm-reachability-metadata">common collection</a>. For the small library that somebody in your company wrote ten years ago there is nothing. It compiles, it starts, and at the first use a class is not found.</p>
<p>So the tests must run against the native program too, and there is a goal for it, <code>mvn -PnativeTest test</code>. This takes minutes again. And everything that you saw with the sale applies here without a way back, since the plan is part of the machine code. Profiles and conditions are fixed at build time. Values such as the address of the database can still be set at the start.</p>
<h3>After the start</h3>
<p>The JVM watches your program while it works. It sees which methods are called a million times and translates exactly these with much effort. A native image was translated once, before anybody saw a guest. For a service that runs for weeks under load the JVM is often the faster one in the end. We have not measured it for this shop, and you should not believe a general number. Measure your own service with your own guests, for ten minutes and not for ten seconds.</p>
<p>Something else is missing: a part of the tools you know from the JVM chapter. Heap dumps and flight recordings exist only in a reduced form and must be switched on when building.</p>
<h3>How to choose</h3>
<p>Begin with the ordinary jar. If the start hurts, take the AOT cache. It costs one command and changes nothing in how your program works. If a second is still too long, think about native. The good cases are programs that live only for a moment: a function that is started for each request, a command line tool, a service that is switched off when nobody comes. The bad cases are large old applications with many libraries.</p>
<p>The belief to correct is that native is the modern form of Java and the JVM the old one. They are two different deals. One pays at each start, the other pays at each build and gives up some freedom. A service that starts once a week has no use for a start in a fifth of a second.</p>
''', kw=['Spring AOT', 'process-aot', 'spring.aot.enabled', 'GraalVM', 'native image', 'native-maven-plugin', 'closed world', 'reachability metadata', 'RuntimeHints', 'BeanDefinitions', '@ConditionalOnProperty at build time', 'build time', 'serverless Java', 'PreComputeFieldFeature', 'nativeTest', 'JIT vs AOT']),

    part('close', '🚪', 'Closing time: the signal and the last guests', '''
<p>A good shop closes in this order. The sign on the door is turned round. Nobody new comes in. Those who stand at the till may pay and pack their bags. Then the money is counted, the light goes out, and the door is locked. A bad shop switches off the light at six sharp, while three people have their wallets in their hands.</p>
<p>A service is closed much more often than you might think. At each release, when a machine is replaced, when the number of copies is reduced at night. If each closing cuts off two payments and you close forty copies a day, these are 80 angry guests a day, on days when according to all dashboards nothing happened.</p>
<h3>Two ways to say stop</h3>
<p>The operating system talks to a process through <b>signals</b>. A signal is a short message without content, only a kind. Two of them are important here. <b>SIGTERM</b> asks a process to end. The process hears it and may do something first. <code>Ctrl+C</code> sends a close relative, and <code>docker stop</code> and Kubernetes send SIGTERM. <b>SIGKILL</b>, also known as <code>kill -9</code>, is not a question. The process never hears of it and is simply gone. So everything that a program should do at the end must happen between the first and the second.</p>
<h3>A guest at the till</h3>
<p>A payment takes three seconds. After one second the shop gets SIGTERM. Half a second later a new guest wants to come in. We do this three times with different settings.</p>
[[close]]
<p>First the default. The new guest cannot connect, since the door is closed. The paying guest gets <code>paid</code> with status 200, and the process ends after 2.1 seconds, when he is done. In the log stand two lines about it. Since version 3.4 of Boot you get this without any setting.</p>
<p>With <code>server.shutdown=immediate</code> the paying guest gets an empty reply, and all is over after half a second. Whether his money was taken, he does not know. Remember chapter 10. An answer that stays away does not say that nothing happened.</p>
<p>In the third run the shop is polite but impatient. <code>spring.lifecycle.timeout-per-shutdown-phase=1s</code> gives the guests one second. He needed two more. The log says that one bean was still running after 1,000 ms, and then he was cut off as before. The default is 30 seconds. The number must be larger than your longest honest request. If you have requests of two minutes, do not set it to two minutes. Make a job out of them, as in chapter 12.</p>
<h3>Calculate your patience</h3>
<p>Look at a shop with 40 requests a second, each of which takes 200 ms on average. At any moment 40 × 0.2 = 8 guests are inside. With an immediate stop these 8 lose their answer. With a patient one the shop waits for the slowest of them, not for the average one. Suppose that one request in a thousand takes 6 seconds. Then on most days the stop is over within a second, and on some days it takes 6. A limit of 5 seconds would look fine in every test and cut somebody off once in a while. Take the slowest request that you find in the metrics of chapter 9 and double it. A limit that is never reached costs nothing, because the process ends as soon as the last guest is done.</p>
<h3>What is closed in which order</h3>
<p>Spring stops things in <b>phases</b>. A phase is a number, and the highest one goes first. The web server has 2147482623, as you see in the log. The listeners for Kafka have a slightly higher number, so they stop taking new work even before. The pool of connections to the database has no phase. It is closed at the very end, when the beans are destroyed, because all others may still need it. Each phase has the time limit for itself. In chapter 12 you saw that tasks of <code>@Async</code> on virtual threads are not waited for unless you ask. The same is true for a thread that you started yourself with <code>new Thread</code>. Spring does not know it. If you must do something at the end, put it into a method with <code>@PreDestroy</code>, and keep it short.</p>
<h3>The signal that nobody passed on</h3>
<p>All of this needs one thing: the signal must arrive. In many images Java is not started directly but by a small script, which first prints something or sets variables. Here are two such scripts. They differ in one word.</p>
[[pid1]]
<p>With the first script the shop has not noticed anything. The signal went to the script, since that is the process that was started. Bash waits for its child to end and does not pass the signal on. In a container it is worse. There the system waits for the grace period, finds that everything still runs, and sends SIGKILL to all. Each release then cuts off guests, and it also takes the full 30 seconds. A stop that always takes exactly as long as the limit is a sure sign of this mistake.</p>
<p>The second script says <code>exec java</code>. The word <code>exec</code> means <i>become this program</i> instead of <i>start this program</i>. The script is replaced by Java, the process number stays the same, and the signal arrives. The square brackets in our Dockerfile do the same. Without them, as <code>ENTRYPOINT java -jar application.jar</code>, a shell stands in between, and whether it passes on signals depends on the shell.</p>
<h3>Try it before you need it</h3>
<p>Test it as we did, with one slow request and one SIGTERM. It takes two minutes, and it can be written as a script for the build. Look at three things: the answer of the guest, the two log lines, and the time that it took.</p>
<p>And do not forget the plug. A machine can fail without any signal. A graceful stop is politeness for the normal case. Whatever may never get lost has to be safe before that, in a transaction or in the outbox. The wrong belief here is that a polite shutdown makes careful code unnecessary. It makes a good day better. It does nothing on a bad one.</p>
''', kw=['graceful shutdown', 'SIGTERM', 'SIGKILL', 'server.shutdown', 'timeout-per-shutdown-phase', 'exec', 'PID 1', 'ENTRYPOINT exec form', 'docker stop', 'shutdown hook', '@PreDestroy', 'SmartLifecycle', 'phases', 'kill -9', 'Commencing graceful shutdown', 'entrypoint script']),
]

PARTS += [
    part('counters', '🏦', 'How many counters: the size of the pool, measured', '''
<p>In a post office eight clerks work behind eight counters. The queue is long, and the manager has an idea. He puts up fifty counters. Now fifty customers stand at a counter at the same time, and it looks as if things were moving. But there are still eight clerks. Each of them runs from counter to counter, stamps a form here, says a word there, and forgets where he was. The queue has only moved from the hall to the counters.</p>
<p>In chapter 5 you got to know the pool of connections, the box with ten umbrellas. There the question was what happens when it is empty. Now, before opening day, we ask how large it should be. The clerks are the processor cores of the database, and the counters are the connections.</p>
<h3>Two kinds of work</h3>
<p>We build two addresses. <code>/count</code> lets the database add up 60,000 numbers, so a core calculates the whole time. <code>/wait</code> lets it sleep for 20 ms. This stands for everything in which the database waits: for a disk, for a lock, or for our own program that does something else with an open transaction. Then 64 guests ask without a pause, each one again as soon as he has his answer. We start the shop with six different pools.</p>
[[pool]]
<p>Read the first table. With one connection there are 224 answers a second, with two nearly twice as many, 439. With four there are 629. From here on nothing more comes. 8, 16 and 64 connections bring 597, 630 and 619, which is the same number with a little noise. This machine has four cores, and the shop, the database and the guests share them. More connections do not make more clerks.</p>
<p>The second table is another world. Each doubling of the pool doubles the answers, from 48 with one connection to 2,884 with 64. A connection that waits does not need a core. So the clerks are free, and more counters really help.</p>
<h3>Calculate it</h3>
<p>Take the row with 4 connections in the second table. A query holds its connection for 20 ms and a little for the way, in truth about 20.6 ms. One connection manages 1,000 / 20.6 = 48.5 queries in a second. Four manage 194. That is exactly the measured number. The 64 guests wait in line for these four, so each one waits 64 / 194 = 0.33 seconds, and the table says 328 ms. This is <b>Little's law</b>, which you know from chapter 5: guests in the house = answers a second × time in the house.</p>
<p>So there are two ceilings, and the lower one counts.</p>
<ol>
<li>The pool allows <i>connections / time of a query</i>.</li>
<li>The database allows <i>cores / time of calculating in a query</i>.</li>
</ol>
<div class="viz" data-viz="jhpool"></div>
<p>With the numbers at the start of the animation, 4 copies with 10 connections each make 40 connections. The queries calculate for 5 ms and wait for 5 ms, so 40 connections allow 4,000 a second. The 8 cores allow only 1,600. About 16 connections would be enough to keep the cores busy. The other 24 do no harm on a quiet day. On a loud one they let 40 queries fight for 8 cores, and each single one takes longer.</p>
<p>The authors of HikariCP give a <a href="https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing">rule from the PostgreSQL project</a> as a first guess: twice the number of cores of the database plus the number of disks. For 8 cores with one disk that is 17. Note that this is meant for the whole database and not for one copy of your service. With four copies each gets four or five.</p>
<h3>The release that failed because of a number</h3>
<p>PostgreSQL has a limit for all connections together. The setting <code>max_connections</code> is 100 by default, and three of them are kept for the administrator. Suppose you have 9 copies with 10 connections each. That makes 90, and all is well for months. At a release a new copy starts before an old one leaves. For a minute there are 10 copies, and they want 100 connections. There are 97. The new copy cannot fill its pool, or somebody else gets an error. Everybody looks at the new version for the mistake, and there is none in it.</p>
<p>So calculate with the copies <i>during</i> a release, and add what else connects: the jobs at night, the monitoring, a colleague with a tool. If the number of copies grows by itself with the load, take the largest number. A rise of guests otherwise turns into an attack of your own copies on your own database. When the sum does not fit any more, a program named PgBouncer can stand in between, which shares few real connections among many clients. This is a new part with its own peculiarities, so first make the pools smaller.</p>
<h3>Three settings to write down</h3>
<p><code>maximum-pool-size</code> you now know. <code>connection-timeout</code> says how long a thread waits for a connection. The default of 30 seconds is much too long for guests, two or three are better. The third is new in Boot 4.1: with <code>spring.datasource.connection-fetch=lazy</code> a connection is fetched from the pool only when the first statement is sent. A method with <code>@Transactional</code> that first asks another service and then writes a row no longer holds a connection during the question. It helps, but the better repair is still to ask before the transaction begins.</p>
<h3>And the other pools</h3>
<p>Tomcat has 200 threads by default. With 200 threads and 5 connections up to 195 threads stand in front of the pool. This is not wrong. The line has to be somewhere, and in front of the database it does the least harm. With virtual threads there is no limit in front at all, as you saw in chapter 12, so the pool becomes the only door. For partners use <code>@ConcurrencyLimit</code> from chapter 10.</p>
<p>The wrong belief of this part is written in many wikis: <i>the database is slow, so we need more connections</i>. If the cores are busy, more connections make it slower for all. First look at whether the database calculates or waits. Then turn the right screw, and measure again.</p>
''', kw=['pool sizing', 'maximum-pool-size', 'HikariCP', 'throughput', "Little's law", 'max_connections', 'too many clients already', 'PgBouncer', 'connection-fetch lazy', 'connection-timeout', 'cores', 'load test', 'server.tomcat.threads.max', 'autoscaling connections', 'superuser_reserved_connections']),

    part('box2', '🧳', 'A small room: memory in a container', '''
<p>A family goes on holiday by train. Each person may bring one suitcase, and the conductor weighs it. Father packs. He weighs the clothes, 18 kilos, the limit is 20, and he is content. At the barrier the scales say 23. He had not counted the suitcase itself, the shoes in the side pocket and the bottle of water. The conductor does not discuss. The suitcase stays on the platform.</p>
<p>The suitcase is the container, and its limit is set by you. The clothes are the <b>heap</b>, the place where Java keeps your objects. The rest is everything else that a Java process needs. The conductor is the system. It weighs the whole, and it does not ask Java for its opinion.</p>
<h3>What Java makes of a limit</h3>
<p>A container is given a limit through a <b>control group</b>, a function of Linux that counts the memory of a group of processes. Docker and Kubernetes only write a number there. We do it ourselves with a script of three lines, so that you can see that there is no magic in it. Then we start the shop in a box of 512 MB, with a cellar into which one can put things that stay.</p>
[[box]]
<p>First the two questions to Java itself. In a box of 512 MB the largest heap is 134,217,728 bytes, so 128 MB. In a box of 2 GB it is 512 MB. Java sees the limit and takes <b>a quarter</b> of it. That is careful, and for a container with only one program in it mostly too little. You pay for 512 MB and use 128 for your objects.</p>
<p>The lines about the garbage collector are easily overlooked. In the small box Java chose the <code>SerialGC</code>, in the larger one <code>G1</code>. Java calls a machine small if it has fewer than two cores or less than about 1.8 GB. The SerialGC works with one thread and stops the program while it tidies up. For a small heap this is a good choice. But whoever goes from 1.5 to 2 GB also gets another collector, and wonders about other pauses.</p>
<h3>Three ways to pack</h3>
<p>With 25 percent, the default, the first 60 MB fit. The next 60 do not. Java throws an <code>OutOfMemoryError</code>, the guest gets a 500, and the process lives on with 309 MB in use. The box still had 200 MB of room, and the program could not have it.</p>
<p>With 60 percent the heap may have 307 MB. 200 MB fit into it, and the process uses 413 MB of the 512. This works.</p>
<p>With 90 percent it looks best at first. The heap may have 460 MB, and 300 MB lie in the cellar. The process is at the limit now. At the next 100 MB there is no answer, no exception and no line in the log. The exit code is 137. This number is 128 + 9, and 9 is the number of SIGKILL. The system has thrown the suitcase off the train. In Kubernetes you find the word <code>OOMKilled</code>.</p>
<p>So there are two quite different deaths with nearly the same name. An <code>OutOfMemoryError</code> comes from Java, when the heap is full. You get a message and can ask for a picture of the heap. An OOM kill comes from the system when the box is full. You get nothing, and in the log of the program the last line is about a normal guest.</p>
<h3>What lies beside the heap</h3>
<p>Java can tell you what it uses, if you switch on <b>native memory tracking</b>. Here are the larger entries for our shop with a heap of at most 256 MB, just after the start.</p>
[[nmt]]
<p>The number after <code>committed</code> counts. The whole is 359 MB, of which 214 are heap. So 145 MB lie outside. <code>Metaspace</code> with 51 MB holds the descriptions of the classes, and it grows with each library. <code>Code</code> with 18 MB is the compiled machine code, and it grows during the first hours. <code>Arena Chunk</code> with 29 MB is working space, mostly of the compiler, and <code>Symbol</code> holds names. The numbers after <code>reserved</code> are only addresses that Java has set aside. They cost nothing. Do not be frightened by the gigabyte for classes.</p>
<p>Under load more is added. Each platform thread has a stack, by default up to 1 MB, of which mostly only a part is used. Network buffers lie outside too. Take 150 to 250 MB for a normal Spring service with a database, and then measure.</p>
<div class="viz" data-viz="jhmem"></div>
<p>Play the three cases from above with the animation: 25 percent with 120 MB of things, 60 percent with 200, 90 percent with 400. Then try a box of 2,048 MB with 75 percent. The same share leaves much more room there, because the part beside the heap has hardly grown. A percentage that is right for a large box kills a small one.</p>
<h3>A rule that works</h3>
<ol>
<li>Start the service, send it real load for half an hour, and look at the memory of the process, not of the heap.</li>
<li>Subtract the heap in use. That is the part beside the heap. Say 200 MB.</li>
<li>Decide what your objects need at the busiest time, and add a third as room for the collector. Say 400 MB.</li>
<li>Limit = 400 + 200 + a tenth in reserve = 660 MB. Take 704. The share is 400 / 704 = 57 percent, so write <code>-XX:MaxRAMPercentage=57</code>.</li>
</ol>
<p>Set these in the environment variable <code>JAVA_TOOL_OPTIONS</code>, which each JVM reads. Then the image stays the same for all sizes.</p>
<h3>If it does happen</h3>
<p>After an <code>OutOfMemoryError</code> a program is not healthy any more. Any thread may have been hit, also one that was just tidying something up. It is better to end and let a new copy take over. For this there is <code>-XX:+ExitOnOutOfMemoryError</code>. An assignment shows it, together with the picture of the heap.</p>
<p>A cure that is no cure is to double the limit whenever something dies. If there is a leak, the new copy dies too, only on Thursday instead of Tuesday. Look at the curve of the heap after each collection. If its lowest points rise from day to day, something is never let go. A cache without an upper limit from chapter 11 is the usual suspect.</p>
<h3>And the processor</h3>
<p>Java sees the limit for cores as well. With a limit of one core it takes one thread for collecting and few for compiling, and the start becomes slow, as so many things want to run at the same time then. Many teams therefore set a limit for memory and only a request, but no limit, for cores. Then the shop may take more during the start if the machine has some left. This is a matter for your whole cluster, so ask the people who run it.</p>
''', kw=['MaxRAMPercentage', 'OOMKilled', 'exit code 137', 'OutOfMemoryError', 'cgroup', 'container memory limit', 'heap size', 'native memory tracking', 'metaspace', 'SerialGC', 'G1', 'JAVA_TOOL_OPTIONS', 'ExitOnOutOfMemoryError', 'memory leak', 'CPU limit', 'jcmd VM.native_memory', '-Xmx']),

    part('roll', '🔁', 'New cooks at noon: a release that nobody notices', '''
<p>In a large kitchen the shift changes at noon, and the dining room is full. If all the cooks left at once and the new ones came ten minutes later, everybody would notice. So it is done one by one. A new cook comes in, puts on his apron, finds his knives and says <i>ready</i>. Only then one of the old ones stops taking orders, finishes the pans on his stove, and goes. For a while old and new ones cook side by side.</p>
<p>This is a <b>rolling update</b>. Some copies run the old version, and one after the other is replaced. In front of them stands a <b>load balancer</b>, which gives each request to one of the copies. For this it has a list. The whole art of a release lies in the question of who is on the list at which moment.</p>
<h3>Watch it happen</h3>
<p>We built the smallest load balancer that shows the point, forty lines of Java. It reads the list of copies from a file once a second. Then 50 guests a second come for 20 seconds, 1,000 in total, and in the meantime two copies of version 1 are replaced by two of version 2. We do this three times. First each old copy is killed with SIGKILL. Then we use SIGTERM, with the graceful stop of the last part but one. At last we use SIGTERM too, but wait two seconds between taking the copy off the list and sending the signal.</p>
[[roll]]
<p>In the first run 36 guests got a 502. In the second run it was still 10, although every copy was closed politely. In the third run all 1,000 guests got a menu, 324 of version 1 and 676 of version 2. The exact numbers of the first two differ each time, because it depends on when the second of the list has just passed. The zero in the third one does not.</p>
<p>Why did politeness not help. The shop turned round its sign and served those who were inside. But the door outside still had the old list, for up to a second. It sent new guests to a shop that had just closed. Nobody made a mistake. The news needs time.</p>
<p>So the right order is: take it off the list, wait until everybody has heard it, and only then close. The copy must go on working during the wait as if nothing had happened. That is what makes the wait so cheap. It costs a few seconds of a program that is running anyway.</p>
<div class="viz" data-viz="jhstop"></div>
<p>In the animation a payment takes 8 seconds and the news 3. Without a wait the guests of these 3 seconds are lost. Enter 5 as the wait, and all is well. Then enter 10 as <code>terminationGracePeriodSeconds</code>, and the paying guest is thrown out after all.</p>
<h3>The same in Kubernetes</h3>
<p>Kubernetes does what our script did. When a copy has to go, two things begin at the same time. The address is removed from the lists on all machines, and the stop of the container begins. Neither waits for the other. The <a href="https://github.com/spring-projects/spring-boot/blob/v4.2.1/documentation/spring-boot-docs/src/docs/antora/modules/how-to/pages/deployment/cloud.adoc">documentation of Boot</a> describes this window and advises a wait in the <code>preStop</code> hook, a step that runs before SIGTERM.</p>
[[k8s]]
<p>Read it from the end. <code>preStop</code> waits for 10 seconds. Then SIGTERM is sent, and Boot gives the last guests up to 30 seconds. Together these are 40, so <code>terminationGracePeriodSeconds</code> is 45. Its default is 30, and the wait counts as part of it. If somebody adds a wait of 10 and forgets this number, he has taken ten seconds away from the last guests.</p>
<p><code>maxSurge: 1</code> and <code>maxUnavailable: 0</code> say that first a new copy comes and then an old one goes. There are never fewer than three. The probes are the ones from chapter 9. The <code>startupProbe</code> gives the start up to 2 × 30 = 60 seconds, during which nobody asks whether it is alive. Without it a slow start could be taken for a dead program, and it would be restarted for ever.</p>
<h3>Two versions side by side</h3>
<p>During the release a guest may see version 1, then version 2, then version 1 again. Everything that the two share has to suit both: the tables, the messages, the entries in the cache, the login tokens. In chapter 6 you learned to change a table in three steps for this reason. The same is true for a record in Redis or an event in Kafka. The question to ask before each release is <i>what happens when the old version reads what the new one has written</i>.</p>
<p>What can happen if one copy is forgotten is shown by the trading firm Knight Capital, which you know from chapter 9. On 1 August 2012 the new program was on seven of eight servers. The eighth still had the old one, and it understood the same message in another way. According to the <a href="https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf">order of the SEC</a> it caused 4 million trades in 45 minutes and a loss of 460 million dollars. So after a release ask each copy for its version. An address with the number of the commit, for example through <code>/actuator/info</code>, makes this a matter of one line.</p>
<h3>The brake</h3>
<p>What if version 2 is bad? If it does not even start, the readiness never says yes, and with the settings above no old copy goes. One of the assignments shows this. If it starts and gives wrong answers, no probe will tell you. For this one gives it only a few guests at first, one in a hundred, and compares its errors and times with the old one. This is a <b>canary release</b>, named after the birds that miners took with them.</p>
<p>On 2 July 2019 Cloudflare sent out a new rule for its firewall. For such rules it was allowed to do it everywhere in the world at once. The rule kept all processors busy, and 80 percent of the traffic was lost. After 27 minutes it was over. The company writes in its <a href="https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/">report</a> that such rules now go out in stages too, and that the way back had taken too long. Note that it was no new program, only a rule. Settings and data need the same care as code.</p>
<h3>The first guest of a new copy</h3>
<p>A new copy is ready and still slow. The first request to our shop took 98 ms, the second one 4 ms, and number 500 half a millisecond. You find these numbers in the second assignment. The JVM first has to find out what is worth compiling. If you give a new copy its full share of a heavy load at once, its line grows long. So replace the copies one at a time, or let it send a few requests to itself before it says ready.</p>
<div class="viz" data-viz="flow" data-k="road"></div>
<h3>When you may close the shop</h3>
<p>All this is for a service whose guests come at any time. An internal tool for ten people in one office can be replaced at seven in the morning with a stop and a start, and the three minutes of care go into a mail that says so. The belief to correct is that zero downtime is a function that one buys with Kubernetes. It is a property of your program and its order of closing. We got it here with a text file and a script, and one can lose it with the most expensive cluster.</p>
''', kw=['rolling update', 'zero downtime deployment', 'load balancer', 'preStop', 'terminationGracePeriodSeconds', '502 during deploy', 'maxSurge', 'maxUnavailable', 'startupProbe', 'readiness', 'canary release', 'blue green', 'Kubernetes deployment', 'Knight Capital', 'Cloudflare 2019', 'warm up', 'version skew']),

    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>In this lab you prepare a program of your own for its first real release. Plan two to three hours. Take the shop from the earlier chapters. You need Java 25, Maven, curl and jq, as before. Docker is good to have, and the lab works without it.</p>
<h3>Install Docker, if you want it</h3>
<table class="t"><tr><th>System</th><th>How</th></tr>
<tr><td>Windows</td><td>Install Docker Desktop with <code>winget install Docker.DockerDesktop</code>. It uses WSL, the Linux inside of Windows. Restart afterwards.</td></tr>
<tr><td>macOS</td><td><code>brew install --cask docker</code>, then start the app Docker once.</td></tr>
<tr><td>Linux (Ubuntu, Debian)</td><td><code>sudo apt install docker.io</code>, then <code>sudo usermod -aG docker $USER</code> and log in again.</td></tr></table>
<p>Check it with <code>docker run --rm hello-world</code>. For larger companies Docker Desktop costs money. Podman is a free program with the same commands.</p>
<div class="lab"><p><b>Lab: from the jar to a quiet release.</b></p>
<ol>
<li>Build your jar and take it apart with <code>-Djarmode=tools</code>. Note the size of each layer. Change one line, build again and compare.</li>
<li>Measure the start with <code>measure.sh</code>. Then look at <code>/actuator/startup</code> and write down the three slowest steps.</li>
<li>Make an AOT cache and measure again. Start it once from another folder and see whether you notice anything.</li>
<li>Add an address that needs five seconds. Send a request, then SIGTERM, and look at the answer. Do the same with <code>kill -9</code>.</li>
<li>Start your program through a small script. Send the signal to the script. Add <code>exec</code> and try again.</li>
<li>With Docker, write the Dockerfile from the first part, build it with <code>docker build -t shop .</code> and start it with <code>docker run --memory=512m -p 8080:8080 shop</code>. Ask it for its largest heap with <code>docker exec</code> and <code>jcmd 1 VM.flags</code> if your image has a JDK.</li>
<li>Take <code>Load.java</code> and try three sizes of the pool with your slowest address.</li>
<li>Take <code>Door.java</code> and <code>roll.sh</code>, and replace two copies while guests are coming. Do not stop before you have seen a zero.</li>
<li>Write one page for the colleague on duty: how to release, how to go back, what exit code 137 means.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. All four were built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>A colleague has added <code>-XX:+UseCompactObjectHeaders</code> to the start command, because it saves memory. Since then the start is slow again, although the cache is there. Find the reason, repair it, and make sure that the build notices it next time.
<details class="sol"><summary>Solution</summary>[[sol-cache]]<p>With <code>-XX:AOTMode=on</code> the JVM says what it had kept quiet about before. The setting of the cache does not equal the current one. The repair is to train with the same option. The second check ends with exit code 0, and the start is quick again with 1,303 ms. Put this check into the build, right after the training. The tempting way is to take the option out again. That works too, but the next option will come, and then somebody will search for the same thing once more.</p></details></div>
<div><b class="lv">Medium</b>The first guest of a new copy waits for about a tenth of a second. Improve this without changing the program.
<details class="sol"><summary>Solution</summary>[[sol-train]]<p>The usual training ends before the first guest, so everything that is needed only for a request is missing in it. Here the training run stays open, gets 2,000 requests and is then stopped politely. The JVM stores the classes that were loaded on the way, and also its notes about which methods were busy, which is <a href="https://openjdk.org/jeps/515">new in Java 25</a>. The first request then takes 14.3 ms instead of 98.3, and with the simple cache it was 72.8. Request 500 is quicker as well. The price is a training with a database and with requests that must do no harm. Never train against the production database.</p></details></div>
<div><b class="lv">Medium</b>In a box of 512 MB the shop should not live on half broken after an <code>OutOfMemoryError</code>. It should end and leave something behind from which one can see what filled the heap.
<details class="sol"><summary>Solution</summary>[[sol-oom]]<p>The process ended with exit code 3, and the file <code>last.hprof</code> holds the whole heap. Open it with VisualVM or Eclipse MAT, and you find the list with the boxes in a minute. In a container the file must lie on a volume that outlives the container, otherwise it is gone together with it. It also contains everything that was in memory, names and tokens too. Treat it like a copy of the database. The tempting way is to catch the error in the code. A thread that has caught it can do little, as the next object needs memory again.</p></details></div>
<div><b class="lv">Hard</b>Version 2 has a mistake in its settings and cannot start. What do the guests notice, if the release is done with our script?
<details class="sol"><summary>Solution</summary>[[sol-stop]]<p>All 1,000 guests got version 1, and nobody noticed. The new copy did not get ready, so <code>swap</code> ended before it touched the list or an old copy. The log of the new copy names the setting. This works only because the order is <i>first the new one, then the old one</i>. A script that first stops and then starts would have lost a copy here, and with two copies half of the strength. Note also what it does not catch: a version that starts well and calculates wrong prices.</p></details></div>
</div>
''', kw=['lab', 'assignments', 'solutions', 'Docker install', 'Podman', 'UseCompactObjectHeaders', 'heap dump', 'last.hprof', 'Eclipse MAT', 'VisualVM', 'training with requests', 'method profiles', 'failed deployment', 'exit code 3', 'docker run --memory']),
]

INFO = {'title': 'A shop that changes its cooks at noon', 'panels': [
    panel([['e', '📦'], ['t', '12 KB', {'b': 1, 'size': 14}]], 'The van', 'Only the rolls travel.', 'The shelves stay in the shop.'),
    panel([['e', '📷'], ['t', 'shop.aot', {'b': 1, 'size': 12}]], 'The photograph', 'The next cook knows the kitchen.', 'Only if it is the same kitchen.'),
    panel([['e', '🧳'], ['t', 'exit 137', {'b': 1, 'size': 12}]], 'The suitcase', 'The scales weigh everything.', 'Leave room beside the heap.'),
    panel([['e', '🔁'], ['t', '1000 of 1000', {'b': 1, 'size': 11}]], 'The change', 'Off the list, wait, then close.', 'Nobody noticed.')],
    'remember': 'Build once and send only what has changed, measure the start before you make it faster, let the build check that the AOT cache fits, start Java so that it hears the signal, size the pool by the cores of the database and count the copies during a release, leave room beside the heap, and close a copy only after everybody has heard that it goes.'}

REAL = [
    ['🌍', 'Cloudflare, 2 July 2019', 'A new firewall rule went to all machines at once and kept their processors busy. 80 percent of the traffic was lost, and it took 27 minutes. Such rules now go out in stages. <a href="https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/">The report of the company</a>'],
    ['📉', 'Knight Capital, 1 August 2012', 'Seven of eight servers had the new program. The eighth caused 4 million trades in 45 minutes and a loss of 460 million dollars. No second person had checked the release. <a href="https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf">The order of the SEC</a>'],
    ['🏊', 'A smaller pool that was faster', 'In a test by the Oracle performance group the response time fell from about 100 to about 2 ms, only because the pool was made smaller. <a href="https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing">HikariCP, About Pool Sizing</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome. This chapter takes the shop from the jar to a release that no guest notices.',
        'स्वागत है। यह chapter दुकान को jar से ऐसी release तक ले जाता है जिसे कोई मेहमान महसूस न करे।', 'ಸ್ವಾಗತ. Jar ಇಂದ ಯಾರಿಗೂ ಗೊತ್ತಾಗದ release ತನಕ ಈ chapter ಕರೆದೊಯ್ಯುತ್ತದೆ.', 'ସ୍ୱାଗତ। ଏହି chapter jar ରୁ ଏମିତି release ଯାଏ ନିଏ ଯାହା କେହି ଅତିଥି ଜାଣିବେ ନାହିଁ।',
        'مرحبًا. يأخذك هذا الفصل من ملف jar إلى إصدار لا يلاحظه أي ضيف.', 'Willkommen. Dieses Kapitel führt vom Jar bis zu einem Release, das kein Gast bemerkt.'),
    say('box', 'Layers', 'Take the jar apart, so that at a release only your own twelve kilobytes travel and the libraries stay where they are.',
        'Jar को layers में बाँटिए, ताकि release पर सिर्फ़ आपका code जाए और libraries वहीं रहें।', 'Jar ಅನ್ನು layers ಆಗಿ ಬಿಡಿಸಿ. ಆಗ ನಿಮ್ಮ code ಮಾತ್ರ ಪ್ರಯಾಣಿಸುತ್ತದೆ.', 'Jar କୁ layers ରେ ଭାଗ କରନ୍ତୁ, ତା ହେଲେ କେବଳ ଆପଣଙ୍କ code ଯିବ।',
        'قسّم ملف jar إلى طبقات، فينتقل كودك وحده وتبقى المكتبات في مكانها.', 'Zerlege das Jar in Schichten. Dann reist beim Release nur dein eigener Code.'),
    say('start', 'Startup', 'The AOT cache is a photograph of a finished start. It halves the time, but only with the same jar, the same path and the same options.',
        'AOT cache पूरी हुई शुरुआत की तस्वीर है। समय आधा होता है, पर jar, path और options वही होने चाहिए।', 'AOT cache ಮುಗಿದ start ನ ಚಿತ್ರ. ಅದೇ jar, path ಮತ್ತು options ಇದ್ದರೆ ಸಮಯ ಅರ್ಧ.', 'AOT cache ଆରମ୍ଭର ଏକ ଫଟୋ। ସମାନ jar, path ଓ options ଥିଲେ ସମୟ ଅଧା ହୁଏ।',
        'ذاكرة AOT صورة لبداية مكتملة. تقلص الوقت إلى النصف إذا بقي الملف والمسار والخيارات كما هي.', 'Der AOT Cache ist ein Foto eines fertigen Starts. Er halbiert die Zeit, aber nur bei gleichem Jar, Pfad und gleichen Optionen.'),
    say('early', 'Ahead of time', 'Spring can decide about its beans in the build, and GraalVM can make a program without a JVM. Both fix things that you could change before.',
        'Spring build में ही beans तय कर सकता है, और GraalVM बिना JVM का program बनाता है। दोनों में कुछ आज़ादी जाती है।', 'Spring build ಸಮಯದಲ್ಲೇ beans ನಿರ್ಧರಿಸಬಹುದು. GraalVM, JVM ಇಲ್ಲದ program ಮಾಡುತ್ತದೆ.', 'Spring build ସମୟରେ beans ସ୍ଥିର କରିପାରେ। GraalVM JVM ବିନା program ତିଆରି କରେ।',
        'يستطيع Spring أن يقرر الحبوب وقت البناء، ويصنع GraalVM برنامجًا بلا JVM. كلاهما يثبت ما كان قابلًا للتغيير.', 'Spring kann schon beim Bauen über die Beans entscheiden, und GraalVM baut ein Programm ohne JVM. Beides legt Dinge fest.'),
    say('close', 'Closing', 'SIGTERM asks the shop to close, and Boot lets the last guests finish. The signal must reach Java, so use exec in a script.',
        'SIGTERM दुकान बंद करने को कहता है और Boot आख़िरी मेहमानों को पूरा करने देता है। Script में exec लिखिए।', 'SIGTERM ಮುಚ್ಚಲು ಕೇಳುತ್ತದೆ, Boot ಕೊನೆಯ ಅತಿಥಿಗಳನ್ನು ಮುಗಿಸಲು ಬಿಡುತ್ತದೆ. Script ನಲ್ಲಿ exec ಬಳಸಿ.', 'SIGTERM ବନ୍ଦ କରିବାକୁ କହେ, Boot ଶେଷ ଅତିଥିଙ୍କୁ ସାରିବାକୁ ଦିଏ। Script ରେ exec ଲେଖନ୍ତୁ।',
        'تطلب إشارة SIGTERM الإغلاق ويترك Boot آخر الضيوف ينتهون. يجب أن تصل الإشارة إلى جافا، فاستخدم exec.', 'SIGTERM bittet um das Schließen, und Boot lässt die letzten Gäste fertig werden. Das Signal muss bei Java ankommen, also exec im Skript.'),
    say('counters', 'Pool size', 'More connections help only as long as the database waits. When its cores are busy, they bring nothing. Count the copies during a release.',
        'ज़्यादा connections तभी मदद करते हैं जब database इंतज़ार कर रहा हो। Cores व्यस्त हों तो कुछ नहीं मिलता।', 'Database ಕಾಯುತ್ತಿದ್ದರೆ ಮಾತ್ರ ಹೆಚ್ಚು connections ಉಪಯೋಗ. Cores ಬಿಡುವಿಲ್ಲದಿದ್ದರೆ ಪ್ರಯೋಜನವಿಲ್ಲ.', 'Database ଅପେକ୍ଷା କରୁଥିଲେ ମାତ୍ର ଅଧିକ connection ସାହାଯ୍ୟ କରେ।',
        'المزيد من الاتصالات يفيد فقط حين تنتظر قاعدة البيانات. إذا انشغلت أنويتها فلا فائدة. احسب النسخ أثناء الإصدار.', 'Mehr Verbindungen helfen nur, solange die Datenbank wartet. Sind ihre Kerne beschäftigt, bringen sie nichts.'),
    say('box2', 'Memory', 'The heap is only a part of the process. If the whole is larger than the limit, the system kills it with exit code 137 and without a word.',
        'Heap process का सिर्फ़ एक हिस्सा है। कुल limit से ज़्यादा हो तो system उसे चुपचाप मार देता है, exit code 137।', 'Heap process ನ ಒಂದು ಭಾಗ ಮಾತ್ರ. ಒಟ್ಟು limit ಮೀರಿದರೆ system ಕೊಲ್ಲುತ್ತದೆ, exit code 137.', 'Heap process ର ଗୋଟିଏ ଅଂଶ ମାତ୍ର। ମୋଟ limit ଟପିଲେ system ମାରିଦିଏ, exit code 137।',
        'الكومة جزء فقط من العملية. إذا تجاوز المجموع الحد قتلها النظام برمز 137 دون كلمة.', 'Der Heap ist nur ein Teil des Prozesses. Wird das Ganze zu groß, beendet das System ihn wortlos mit Code 137.'),
    say('roll', 'Rolling update', 'First start a new copy, then take an old one off the list, wait, and only then close it. So a thousand of a thousand guests are served.',
        'पहले नई copy शुरू कीजिए, फिर पुरानी को list से हटाइए, रुकिए, तब बंद कीजिए।', 'ಮೊದಲು ಹೊಸ copy, ನಂತರ ಹಳೆಯದನ್ನು list ನಿಂದ ತೆಗೆಯಿರಿ, ಕಾಯಿರಿ, ಆಮೇಲೆ ಮುಚ್ಚಿ.', 'ପ୍ରଥମେ ନୂଆ copy, ତା ପରେ ପୁରୁଣାକୁ list ରୁ କାଢ଼ନ୍ତୁ, ଅପେକ୍ଷା କରନ୍ତୁ, ତେବେ ବନ୍ଦ କରନ୍ତୁ।',
        'شغّل نسخة جديدة أولًا، ثم أزل القديمة من القائمة، وانتظر، وبعدها فقط أغلقها.', 'Erst eine neue Kopie starten, dann eine alte von der Liste nehmen, warten und erst danach schließen.'),
    say('lab', 'Lab', 'Take your own jar apart, measure its start, close it politely, and then try the four assignments.',
        'अपना jar खोलिए, start नापिए, शालीनता से बंद कीजिए, फिर चार assignments कीजिए।', 'ನಿಮ್ಮ jar ಬಿಡಿಸಿ, start ಅಳೆಯಿರಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'ନିଜ jar ଖୋଲନ୍ତୁ, start ମାପନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'فكك ملفك وقس زمن بدئه وأغلقه بلطف ثم جرّب التمارين الأربعة.', 'Zerlege dein eigenes Jar, miss den Start, schließe es höflich und löse die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'You change one line of your code. Which layer of the shop gets a new fingerprint?', ['application', 'dependencies', 'All four', 'spring-boot-loader'], 0, 'Compare Monday and Tuesday.', 'Only the 12 KB with your classes changed. The libraries had the same fingerprint on both days. All four would change only if the jar were one single file, but then there would be no layers.'),
    quiz('e', 'Which signal lets Spring Boot finish the running requests?', ['SIGTERM', 'SIGKILL', 'Both', 'Neither, a setting is needed first'], 0, 'One of them asks, the other does not.', 'SIGTERM is a question to the process. SIGKILL ends it without telling it. The graceful stop is the default since Boot 3.4, so no setting is needed.'),
    quiz('e', 'A container ends with exit code 137. What happened?', ['The process got SIGKILL, often because of its memory', 'Java threw an OutOfMemoryError and ended', 'The port was in use', 'The training run was finished'], 0, '137 = 128 + 9.', '9 is the number of SIGKILL. An OutOfMemoryError alone does not end the process, and with ExitOnOutOfMemoryError the code is 3.'),
    quiz('e', 'Java runs in a container with a limit of 1 GB and no other options. How large can the heap become?', ['256 MB', '1 GB', '750 MB', '512 MB'], 0, 'Which share does Java take by itself?', 'A quarter is the default. With MaxRAMPercentage you choose another share. The full gigabyte would leave nothing for classes, code and stacks.'),
    quiz('m', 'The AOT cache was trained in the folder app. In production somebody starts java -XX:AOTCache=app/shop.aot -jar app/shop.jar from the folder above. What happens?', ['The shop starts as slowly as without a cache, and says nothing', 'The shop does not start', 'The shop starts quickly', 'The shop runs with old classes'], 0, 'Remember the fourth measurement.', 'The path differs, so the cache is put aside. With AOTMode=on it would not start. It never runs with old classes, that is what the check is for.'),
    quiz('m', 'A bean has @ConditionalOnProperty("shop.sale"). The project is built with process-aot and started with spring.aot.enabled=true and --shop.sale=true. Is the bean there?', ['No, this was decided while building', 'Yes, settings are always read at the start', 'Yes, but only after a restart', 'The start fails with an error'], 0, 'Who asked the question about the sale, and when?', 'At build time the setting was not there, so the plan has no such bean. We got a 404 and no error, which makes it dangerous.'),
    quiz('m', 'A stop always takes exactly 30 seconds, although no request is running. What do you look at first?', ['Whether the signal reaches Java or ends in a script', 'The size of the pool', 'The garbage collector', 'The number of layers'], 0, 'Whose limit is 30 seconds?', 'The platform waits for its grace period and then kills. An idle shop that hears SIGTERM is gone in a moment. Write exec in front of java.'),
    quiz('m', 'The cores of the database are at 100 percent. What does a pool of twice the size bring?', ['Nothing, or a little less', 'Twice the answers', 'Half the response time', 'Fewer errors in every case'], 0, 'Look at the first table with the pools.', 'From 4 to 64 connections the number stayed at about 600. The queries only stand in line inside the database. More connections help when the queries wait.'),
    quiz('m', 'A copy is closed gracefully at a release, and still some guests get a 502. Why?', ['The load balancer sent new guests after the door was closed', 'The timeout was too long', 'Graceful means that errors are allowed', 'The new version was not compiled'], 0, 'Who had not heard the news yet?', 'The list was up to a second old. Take the copy off the list, wait, and only then send the signal.'),
    quiz('h', 'preStop waits 15 seconds, the longest request takes 20, and terminationGracePeriodSeconds is 30. What happens to a request of 20 seconds that began just before SIGTERM?', ['It is killed after 15 seconds', 'It is finished', 'It is moved to another copy', 'It gets a 503'], 0, 'The wait is part of the grace period.', '30 − 15 = 15 seconds are left after SIGTERM, and the request needs 20. The number should be at least 35, better 40.'),
    quiz('h', 'Heap at 90 percent of a 512 MB limit, 400 MB of objects. Heap is 460 MB, so there is room. Why does the process die?', ['Heap and the rest together are larger than the limit', 'The SerialGC cannot handle 400 MB', 'MaxRAMPercentage must be below 50', 'The metaspace is part of the heap'], 0, 'What does the system weigh?', 'About 150 MB lie beside the heap. 400 + 150 is more than 512. There is no fixed upper value for the share, in a large box 75 percent can be right.'),
    quiz('h', 'For which service is a native image most worth the trouble?', ['A small function that starts for each request', 'A large service that runs for weeks', 'A service with many old libraries that use reflection', 'A service that is built 50 times a day'], 0, 'Who pays at the start, who pays at the build?', 'It starts in a fifth of a second and builds for minutes. A long runner starts rarely and profits from the compiler of the JVM. Old libraries need lists by hand.'),
])

CALC = [
    calc('e', 'A layer of 15 KB goes to 200 servers. How many MB travel, with 1,000 KB for each MB?', '3', 'Multiply, then divide.', ['<span class="eq">15 × 200 = 3,000 KB</span>', '<span class="eq">3,000 / 1,000 = 3 MB</span>']),
    calc('e', 'A container has 1,024 MB, and MaxRAMPercentage is 60. How many whole MB can the heap have?', '614', '60 percent of 1,024.', ['<span class="eq">1,024 × 0.6 = 614.4</span>']),
    calc('m', 'A query holds its connection for 25 ms, half of it calculating. The database has 6 cores. How many queries a second can the cores do at most?', '480', 'A core is needed only for the calculating.', ['Calculating: 12.5 ms', '<span class="eq">6 × 1,000 / 12.5 = 480</span>'], alt=['480 a second']),
    calc('m', 'And how many connections are enough to keep these 6 cores busy?', '12', 'Each connection uses a core for half of the time.', ['<span class="eq">6 × 25 / 12.5 = 12</span>']),
    calc('m', 'max_connections is 100, with 3 kept for the administrator. A release adds one copy. You have 7 copies. What is the largest pool for each copy?', '12', 'Count with 8 copies.', ['<span class="eq">100 − 3 = 97</span>', '<span class="eq">97 / 8 = 12.1</span>', 'So 12.']),
    calc('m', 'preStop waits 8 seconds, and the timeout of Boot for the last guests is 30. What is the smallest terminationGracePeriodSeconds that does not cut anything short?', '38', 'The wait counts too.', ['<span class="eq">8 + 30 = 38</span>', 'In practice take a few seconds more.']),
    calc('h', '12 copies are replaced one after the other. Each new one needs 3.0 seconds to start, and each old one waits 10 seconds and then needs 2 to finish. How many seconds does the release take, if the next step begins only when the last one is done?', '180', 'Time for one copy × 12.', ['<span class="eq">3 + 10 + 2 = 15 s</span>', '<span class="eq">12 × 15 = 180 s</span>', 'With the AOT cache it would be 12 × 13.3 = 160. The wait is the larger part here.']),
]

T = {
    'slug': 'java-spring-ship', 'title': 'Ready for guests: ship and tune a Spring Boot service', 'short': 'Ship and tune', 'emoji': '🚢', 'module': MODULE, 'minutes': 115, 'added': '2026-12-26', 'spring': True,
    'lead': 'A program that works on your machine is not yet a service. This chapter packs the shop so that a change of one price moves 12 KB instead of 52 MB, halves its start with a cache, builds it as a native program, closes it without cutting off a payment, finds the right size for its pool and its memory, and at the end replaces two copies under load while a thousand guests notice nothing.',
    'desc': 'Shipping a Spring Boot 4.2 service: layered jars and Dockerfiles, startup measured step by step, the AOT cache of Java 25 and why it is silently ignored, Spring AOT and a real GraalVM native image, graceful shutdown, SIGTERM and exec, connection pool sizes measured, heap and container memory with a real OOM kill, and a rolling update without a failed request. Every output comes from a real run.',
    'summary': 'Layered jar, AOT cache, native image, graceful shutdown and signals, pool sizing, container memory, rolling updates, with a lab, assignments and solutions.',
    'keywords': ['Spring Boot Docker', 'layered jar', 'AOT cache', 'GraalVM native image', 'graceful shutdown', 'SIGTERM', 'HikariCP pool size', 'MaxRAMPercentage', 'OOMKilled', 'rolling update', 'preStop', 'startup time', 'zero downtime'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
