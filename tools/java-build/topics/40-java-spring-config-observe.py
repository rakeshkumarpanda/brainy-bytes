# Chapter 40: settings in typed classes, profiles, secrets from files, Actuator health and probes, Micrometer metrics,
# structured logs and tracing with the OpenTelemetry starter. Checked in December 2026 against the Boot 4.2.1 reference and
# the configuration metadata in its jars (defaults of exposure, show-values, sampling 0.1, heapdump access none), the
# Prometheus naming guide, SEC press release 2013-222. Every program on the page runs while the page is built.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

S = 'src/main/java/com/example/desk/'
Y = 'src/main/resources/application.yaml'
WEB = ['spring-boot-starter-webmvc']
MAIN = app_main('com.example.desk', 'DeskApplication')
MAINP = app_main('com.example.desk', 'DeskApplication', '\nimport org.springframework.boot.context.properties.ConfigurationPropertiesScan;', '\n@ConfigurationPropertiesScan')
PROPS = '''package com.example.desk;

import jakarta.validation.constraints.*;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;
import org.springframework.util.unit.DataSize;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties("desk")
public record DeskProperties(
        @NotBlank String name,
        @Min(1) @Max(200) @DefaultValue("10") int tables,
        @NotNull @DefaultValue("90m") Duration stay,
        @DefaultValue("2MB") DataSize photoLimit,
        @DefaultValue List<String> closedOn,
        @DefaultValue Map<String, Integer> prices,
        @DefaultValue Mail mail) {

    public record Mail(@DefaultValue("false") boolean enabled, String from) {}
}
'''

DESK = '''package com.example.desk;

import java.util.Map;
import org.springframework.web.bind.annotation.*;

@RestController
public class DeskController {

    private final DeskProperties desk;

    public DeskController(DeskProperties desk) {
        this.desk = desk;
    }

    @GetMapping("/desk")
    public Map<String, Object> desk() {
        return Map.of("text", desk.toString(), "stayInMinutes", desk.stay().toMinutes(), "photoLimitInBytes", desk.photoLimit().toBytes());
    }
}
'''

DESK_YAML = '''desk:
  name: Asha's kitchen
  tables: 24
  stay: 2h
  photo-limit: 500KB
  closed-on: [monday, tuesday]
  prices:
    idli: 60
    masala-dosa: 120
  mail:
    enabled: true
    from: desk@example.com
'''

PROF_YAML = '''spring:
  application:
    name: desk
desk:
  name: Asha's kitchen
  tables: 24
---
spring:
  config:
    activate:
      on-profile: dev
desk:
  name: Test kitchen
  tables: 2
---
spring:
  config:
    activate:
      on-profile: prod
desk:
  tables: 40
'''

PRINTER = '''package com.example.desk;

import java.nio.file.*;
import org.springframework.boot.health.contributor.Health;
import org.springframework.boot.health.contributor.HealthIndicator;
import org.springframework.stereotype.Component;

@Component
public class PrinterHealth implements HealthIndicator {

    @Override
    public Health health() {
        return Files.exists(Path.of("paper-is-out"))
                ? Health.down().withDetail("reason", "no paper").build()
                : Health.up().build();
    }
}
'''

ORDERS = '''package com.example.desk;

import io.micrometer.core.instrument.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

@RestController
public class OrderController {

    private final MeterRegistry meters;
    private final Timer cooking;
    private final AtomicInteger open = new AtomicInteger();

    public OrderController(MeterRegistry meters) {
        this.meters = meters;
        this.cooking = Timer.builder("desk.cooking").description("time in the kitchen").publishPercentiles(0.5, 0.99).register(meters);
        Gauge.builder("desk.orders.open", open, AtomicInteger::get).register(meters);
    }

    @PostMapping("/orders/{dish}")
    @ResponseStatus(HttpStatus.CREATED)
    public void order(@PathVariable String dish, @RequestParam(defaultValue = "5") long ms) {
        open.incrementAndGet();
        cooking.record(() -> sleep(ms));
        meters.counter("desk.orders", "dish", dish).increment();
    }

    @PostMapping("/orders/{id}/pickup")
    public void pickup(@PathVariable String id) {
        open.decrementAndGet();
    }

    static void sleep(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }
}
'''

METRIC_YAML = '''spring:
  application:
    name: desk
management:
  endpoints:
    web:
      exposure:
        include: health, prometheus, metrics
'''

LOGGING = '''package com.example.desk;

import org.slf4j.*;
import org.springframework.web.bind.annotation.*;

@RestController
public class OrderController {

    private static final Logger log = LoggerFactory.getLogger(OrderController.class);

    @PostMapping("/orders/{id}")
    public String order(@PathVariable int id, @RequestParam String guest) {
        log.debug("looking for table of {}", guest);
        log.atInfo().addKeyValue("orderId", id).addKeyValue("guest", guest).log("order taken");
        if (id == 13) throw new IllegalStateException("table 13 does not exist");
        return "ok";
    }
}
'''

CHAIN = '''package com.example.desk;

import org.slf4j.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

@RestController
public class OrderController {

    private static final Logger log = LoggerFactory.getLogger(OrderController.class);
    private final RestClient kitchen;

    public OrderController(RestClient.Builder builder, @Value("${desk.kitchen-url}") String url) {
        this.kitchen = builder.baseUrl(url).build();
    }

    @GetMapping("/orders/{id}")
    public String order(@PathVariable int id) {
        log.info("order {} arrives at the desk", id);
        String dish = kitchen.get().uri("/kitchen/{id}", id).retrieve().body(String.class);
        return "order " + id + ": " + dish;
    }

    @GetMapping("/kitchen/{id}")
    public String cook(@PathVariable int id) throws InterruptedException {
        log.info("the kitchen cooks order {}", id);
        Thread.sleep(120);
        return "Masala dosa";
    }
}
'''

PRINT = '''package com.example.desk;

import io.opentelemetry.sdk.common.CompletableResultCode;
import io.opentelemetry.sdk.trace.data.SpanData;
import io.opentelemetry.sdk.trace.export.SpanExporter;
import java.util.Collection;
import org.springframework.stereotype.Component;

@Component
public class PrintSpans implements SpanExporter {

    @Override
    public CompletableResultCode export(Collection<SpanData> spans) {
        for (var s : spans) {
            System.out.printf("SPAN %-28s %4d ms  trace %s  span %s  parent %s  %s%n", s.getName(), (s.getEndEpochNanos() - s.getStartEpochNanos()) / 1_000_000,
                    s.getTraceId(), s.getSpanId(), s.getParentSpanId(), s.getKind());
        }
        return CompletableResultCode.ofSuccess();
    }

    @Override public CompletableResultCode flush() { return CompletableResultCode.ofSuccess(); }
    @Override public CompletableResultCode shutdown() { return CompletableResultCode.ofSuccess(); }
}
'''

TRACE_YAML = '''spring:
  application:
    name: desk
desk:
  kitchen-url: http://localhost:${server.port}
management:
  tracing:
    sampling:
      probability: 1.0
  otlp:
    metrics:
      export:
        enabled: false
'''

CFG = {'pom.xml': pom('desk', WEB + ['spring-boot-starter-validation']), S + 'DeskApplication.java': MAINP, S + 'DeskProperties.java': PROPS, S + 'DeskController.java': DESK, Y: DESK_YAML}
NIGHT = 'desk:\n  stay: 45m\n  tables: 5\n'
PROF = {**CFG, Y: PROF_YAML, 'src/main/resources/application-night.yaml': NIGHT}
HEALTH = {'pom.xml': pom('desk', WEB + ['spring-boot-starter-actuator']), S + 'DeskApplication.java': MAIN, S + 'PrinterHealth.java': PRINTER,
          Y: '''spring:
  application:
    name: desk
management:
  endpoint:
    health:
      show-components: always
      show-details: always
'''}
METRIC = {'pom.xml': pom('desk', WEB + ['spring-boot-starter-actuator', 'io.micrometer:micrometer-registry-prometheus']), S + 'DeskApplication.java': MAIN, S + 'OrderController.java': ORDERS, Y: METRIC_YAML}
LOGS = {'pom.xml': pom('desk', WEB + ['spring-boot-starter-actuator']), S + 'DeskApplication.java': MAIN, S + 'OrderController.java': LOGGING, Y: 'spring:\n  application:\n    name: desk\nmanagement:\n  endpoints:\n    web:\n      exposure:\n        include: health, loggers\n'}
TRACE = {'pom.xml': pom('desk', WEB + ['spring-boot-starter-actuator', 'spring-boot-starter-restclient', 'spring-boot-starter-opentelemetry']), S + 'DeskApplication.java': MAIN, S + 'OrderController.java': CHAIN, S + 'PrintSpans.java': PRINT, Y: TRACE_YAML}

MAILRULE = PROPS.replace('''    public record Mail(@DefaultValue("false") boolean enabled, String from) {}
''', '''    public record Mail(@DefaultValue("false") boolean enabled, String from) {

        @AssertTrue(message = "from is needed when mail is enabled")
        boolean isComplete() {
            return !enabled || from != null && !from.isBlank();
        }
    }
''').replace('@DefaultValue Mail mail', '@Valid @DefaultValue Mail mail').replace('import jakarta.validation.constraints.*;', 'import jakarta.validation.Valid;\nimport jakarta.validation.constraints.*;')
SHOWID = '''package com.example.desk;

import io.micrometer.tracing.Tracer;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.IOException;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

@Component
public class TraceIdFilter extends OncePerRequestFilter {

    private final Tracer tracer;

    public TraceIdFilter(Tracer tracer) {
        this.tracer = tracer;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain) throws ServletException, IOException {
        var span = tracer.currentSpan();
        if (span != null) {
            res.setHeader("X-Trace-Id", span.context().traceId());
        }
        chain.doFilter(req, res);
    }
}
'''
OFF = r'^(Description|Action|Failed to bind|Binding to| +(Property|Value|Origin|Reason):|Config data|Check that)'
UP = 'Started|profile'
T_ = r'OrderController|^SPAN'
CODES = {
    'typed': boot(CFG, [mvn(), start(keep='Started'), curl('-s localhost:8080/desk', json=True), stop(keep='^$')], 'All settings of the desk in one record',
        keep=[S + 'DeskProperties.java', Y, S + 'DeskController.java'],
        notes={S + 'DeskProperties.java': [('@Validated', 'Check the rules when the application starts.'), ('@ConfigurationProperties("desk")', 'Everything below desk in the settings belongs to this record.'),
                                          ('@NotBlank String name', 'No default. Whoever forgets the name cannot start.'), ('@DefaultValue("10")', 'Used when nobody sets desk.tables.'),
                                          ('Duration stay', 'A length of time with its unit, for example 90m or 2h.'), ('DataSize photoLimit', 'A size with its unit. The key is photo-limit.'),
                                          ('Mail mail', 'A group inside the group, desk.mail.'), ('record Mail', 'The inner group has a record of its own.')],
               Y: [('photo-limit: 500KB', 'Dashes in the file, capital letters in Java. Boot matches the two.'), ('[monday, tuesday]', 'A list.'), ('masala-dosa: 120', 'In a map the keys are free.')]}),
    'broken': boot(CFG, [mvn(), start('--desk.tables=many', wait_exit=True, fail=True, keep=OFF), start('--desk.tables=0 --desk.name=', wait_exit=True, fail=True, keep=OFF)], 'Two ways to be stopped at the door', keep=[]),
    'silent': boot(CFG, [mvn(), start('--desk.tabels=50 --desk.stay=90', keep='Started'), curl('-s localhost:8080/desk', keep='.', shown='curl -s localhost:8080/desk'), stop(keep='^$')], 'Two mistakes that nobody reports', keep=[]),
    'prof': boot(PROF, [mvn(), start(keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$'), start('--spring.profiles.active=dev', keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$'),
        start('--spring.profiles.active=prod', keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$')], 'One jar for the laptop and for the restaurant', keep=[Y],
        notes={Y: [('tables: 24', 'The part without a condition is always read.'), ('---', 'Three dashes begin a new document in the same file.'), ('on-profile: dev', 'This document counts only when the profile dev is active.'),
                   ('on-profile: prod', 'And this one only for prod. It changes one value and says nothing about the name.')]}),
    'order': boot(PROF, [mvn(), start('--spring.profiles.active=prod,night', keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$'), start('--spring.profiles.active=night,prod', keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$'),
        start('--spring.profiles.active=prodd', keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$')], 'Two profiles at once, and one that does not exist', keep=['src/main/resources/application-night.yaml']),
    'secret': boot(PROF, [mvn(), shell('mkdir -p secrets/desk/mail && printf "chef@example.com" > secrets/desk/mail/from && find secrets -type f'),
        start('--spring.config.import=configtree:./secrets/', keep=UP), curl('-s localhost:8080/desk'), stop(keep='^$'),
        start('--spring.config.import=configtree:./nowhere/', wait_exit=True, fail=True, keep=OFF)], 'A folder in which each file is one setting', keep=[]),
    'health': boot(HEALTH, [mvn(), start(keep='Started|xpos'), curl('-i localhost:8080/actuator/health'), shell('touch paper-is-out'), curl('-i localhost:8080/actuator/health', keep=r'^HTTP|^\{'),
        curl('-s localhost:8080/actuator/health/liveness'), curl('-s localhost:8080/actuator/health/readiness'), stop(keep='^$')], 'The printer reports on itself', keep=[S + 'PrinterHealth.java', Y],
        notes={S + 'PrinterHealth.java': [('implements HealthIndicator', 'Boot collects every bean of this type. The name of the bean, printerHealth, becomes the name in the report.'),
                                         ('Files.exists', 'Our pretended printer has no paper when this file is there.'), ('withDetail', 'Details help the person who reads this at night.')]}),
    'closed': boot({**HEALTH, Y: DESK_YAML}, [mvn(), start(keep='Started|xpos'), curl('-s localhost:8080/actuator/env'), curl('-s localhost:8080/actuator/health'), stop(keep='^$'),
        start('--management.endpoints.web.exposure.include=health,env --management.server.port=8081', keep='Started|xpos|Tomcat started', env={}), stop(keep='^$')], 'What is open, and on which door', keep=[]),
    'metric': boot(METRIC, [mvn(), start(keep='Started|xpos'), shell('for i in 1 2 3 4 5 6 7 8 9; do curl -s -X POST localhost:8080/orders/idli; done; curl -s -X POST "localhost:8080/orders/dosa?ms=400"'),
        curl('-s -X POST localhost:8080/orders/1/pickup'), curl('-s localhost:8080/actuator/prometheus', keep=r'^desk_|^http_server_requests_seconds_(count|sum).*orders/\{dish')], 'Ten orders, counted and timed', keep=[S + 'OrderController.java', Y],
        notes={S + 'OrderController.java': [('MeterRegistry meters', 'The notebook into which all measurements go. Boot provides it.'), ('Timer.builder', 'A timer counts, adds up the time and remembers the longest. The two percentiles at the end of the line are explained below.'),
                                           ('Gauge.builder', 'A gauge is read at the moment when somebody asks.'), ('cooking.record', 'Runs the work and measures how long it took.'), ('"dish", dish', 'A tag. It divides one counter into one for each dish.')]}),
    'series': boot(METRIC, [mvn(), start(keep='Started'), shell('for i in $(seq 1 200); do curl -s -o /dev/null -X POST "localhost:8080/orders/guest-$i?ms=0"; done'),
        shell('curl -s localhost:8080/actuator/prometheus | grep -c "^desk_orders_total"'), shell('curl -s localhost:8080/actuator/prometheus | grep "^http_server_requests_seconds_count.*orders"'), stop(keep='^$')], 'A tag with two hundred values', keep=[]),
    'logs': boot(LOGS, [mvn(), start(keep='Started'), curl('-s -X POST "localhost:8080/orders/12?guest=Asha"'), log(keep='OrderController'), stop(keep='^$'),
        start('--logging.structured.format.console=ecs', keep='Started Desk'), curl('-s -X POST "localhost:8080/orders/12?guest=Asha"'), log(keep='OrderController'), stop(keep='^$')], 'The same event for a person and for a machine', keep=[S + 'OrderController.java'],
        notes={S + 'OrderController.java': [('log.debug', 'For the search for mistakes. Not written normally. The placeholder {} is filled in only if the line is written.'), ('addKeyValue("orderId", id)', 'A value with a name, beside the text and not inside it.')]}),
    'level': boot(LOGS, [mvn(), start(keep='Started'), curl('-s localhost:8080/actuator/loggers/com.example.desk'), curl('-s -X POST "localhost:8080/orders/12?guest=Asha"'), log(keep='OrderController'),
        curl('-i -X POST localhost:8080/actuator/loggers/com.example.desk -H "Content-Type: application/json" -d \'{"configuredLevel":"DEBUG"}\'', keep='HTTP'), curl('-s -X POST "localhost:8080/orders/12?guest=Asha"'), log(keep='OrderController'), stop(keep='^$')],
        'More detail without a restart', keep=[]),
    'trace': boot(TRACE, [mvn(), start(keep='Started'), curl('-s localhost:8080/orders/7'), shell('sleep 6', shown='sleep 6     # spans are sent in packets, every five seconds'), log(keep=T_), stop(keep='^$')], 'One order, two services, one number',
        keep=[S + 'OrderController.java', S + 'PrintSpans.java', Y],
        notes={S + 'OrderController.java': [('RestClient.Builder builder', 'The builder from Boot. Only clients made with it pass the number on.'), ('kitchen.get()', 'A real HTTP request. In this example the kitchen is the same program.'), ('Thread.sleep(120)', 'The cooking takes 120 ms.')],
               S + 'PrintSpans.java': [('implements SpanExporter', 'Normally the spans go to a tracing server. This one prints them, so that we can see them.')],
               Y: [('probability: 1.0', 'Keep each trace. The default is 0.1, one of ten.'), ('enabled: false', 'We have no server for metrics here, so do not try to send any.')]}),
    'join': boot(TRACE, [mvn(), start(keep='Started'), curl('-s localhost:8080/orders/8 -H "traceparent: 00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"'), shell('sleep 6'), log(keep=T_), stop(keep='^$')], 'A caller who brings his own number', keep=[]),
    'sol-ready': boot({**HEALTH, Y: HEALTH[Y] + '''      group:
        readiness:
          include: readinessState, printerHealth
'''}, [mvn(), start(keep='Started'), curl('-s -o /dev/null -w "%{http_code}\\n" localhost:8080/actuator/health/readiness'), shell('touch paper-is-out'), curl('-i localhost:8080/actuator/health/readiness', keep=r'^HTTP|^\{'), curl('-s localhost:8080/actuator/health/liveness'), stop(keep='^$')],
        'Ready only with paper', keep=[Y]),
    'sol-mail': boot({**CFG, S + 'DeskProperties.java': MAILRULE}, [mvn(), start(keep='Started'), stop(keep='^$'), start('--desk.mail.from=', wait_exit=True, fail=True, keep=OFF)], 'A rule about two settings', keep=[S + 'DeskProperties.java']),
    'sol-max': boot(METRIC, [mvn(), start('--management.metrics.enable.desk.orders=false --management.metrics.distribution.slo.desk.cooking=10ms,100ms,500ms', keep='Started'),
        shell('for i in 1 2 3 4 5 6 7 8 9; do curl -s -X POST localhost:8080/orders/idli; done; curl -s -X POST "localhost:8080/orders/dosa?ms=400"'), curl('-s localhost:8080/actuator/prometheus', keep='^desk_'), stop(keep='^$')], 'Buckets that can be added up', keep=[]),
    'sol-id': boot({**TRACE, S + 'TraceIdFilter.java': SHOWID}, [mvn(), start(keep='Started'), curl('-i localhost:8080/orders/9', keep='^(HTTP|X-Trace|order)'), log(keep='OrderController'), stop(keep='^$')], 'A number for the guest who complains', keep=[S + 'TraceIdFilter.java']),
}

DG = {
    'hunt': {'t': 'From the alarm to the line of code', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['alarm', 20, 30, 190, 60, 'alarm', {'c': 1, 'sub': 'p99 over 2 s for 5 minutes'}],
              ['metric', 260, 30, 190, 60, 'metrics', {'c': 2, 'sub': 'which address, since when'}],
              ['ex', 500, 30, 180, 60, 'one slow trace', {'c': 3, 'sub': 'its number'}],
              ['span', 730, 30, 150, 60, 'longest span', {'c': 3, 'sub': 'payment, 1.9 s'}],
              ['log', 730, 190, 150, 60, 'log', {'c': 4, 'sub': 'filter by the number'}],
              ['why', 500, 190, 180, 60, 'the reason', {'c': 4, 'sub': 'third attempt, timeout'}],
              ['level', 260, 190, 190, 60, 'more detail', {'c': 2, 'sub': 'DEBUG for one package'}],
              ['fix', 20, 190, 190, 60, 'repair', {'c': 1, 'sub': 'and watch the number fall'}]],
        'e': [['alarm', 'metric', {'id': 'a'}], ['metric', 'ex', {'id': 'b'}], ['ex', 'span', {'id': 'c'}], ['span', 'log', {'id': 'd'}], ['log', 'why', {'id': 'e'}], ['why', 'level', {'id': 'f'}], ['level', 'fix', {'id': 'g'}]],
        'st': [[['alarm'], 'An alarm is a rule over a metric. It rings because guests notice something, and not because a processor is busy.'],
               [['metric', 'a'], 'The metrics show which address is slow and since when. They cannot show a single guest.'],
               [['ex', 'b'], 'You open one slow trace from that time. Its number is your key for the rest of the way.'],
               [['span', 'c'], 'The bars show it at a glance. The payment took nearly all of the time.'],
               [['log', 'd'], 'Now search the logs of all services for this number. Of a million lines eleven remain.'],
               [['why', 'e'], 'The text says what happened: two attempts ran into a timeout, and the third one worked.'],
               [['level', 'f'], 'If a detail is missing, set one package to DEBUG for a few minutes, without a restart.'],
               [['fix', 'g'], 'After the repair the same metric tells you whether it helped.']]},
}

PARTS = [
    part('typed', '📇', 'A form with fields: settings in a record', '''
<p>A restaurant opens a second house. The owner writes a letter to the new manager: we have about 24 tables, people may stay two hours, on Mondays we are closed. The manager reads it, forgets half and writes for the waiter: tables 24, stay 2. The waiter thinks of two days. A form would have been better. It has a field <i>tables, a whole number from 1 to 200</i> and a field <i>length of stay, with unit</i>. Whoever leaves something out or writes nonsense gets the form back before the house opens.</p>
<p>In chapter 1 you met settings with <code>@Value</code>. That is the letter. Each class picks out the lines it needs, by a name in quotation marks. With three settings this is fine. With forty nobody knows any more which ones exist, two classes use different defaults for the same name, and a typing mistake in one of them shows up when a guest needs it. The form is a record with <code>@ConfigurationProperties</code>. The fields of the record are the fields of the form. The picture has one limit, and we will see it soon: a clerk would also notice a line that belongs to no field. Boot does not.</p>
<h3>One record for everything below desk</h3>
<p>The annotation names a <b>prefix</b>, here <code>desk</code>. Every setting that begins with it is offered to the record. Boot then goes through the parameters of the constructor, looks for the setting with the same name, turns the text into the type of the parameter and creates the record. This is called <b>binding</b>. The record becomes a bean, because <code>@ConfigurationPropertiesScan</code> on the main class looks for such types. From then on any class can ask for it in its constructor.</p>
[[typed]]
<p>Read the answer against the file. <code>stay: 2h</code> became <code>PT2H</code>, the way in which Java writes a duration of two hours, and the controller calculated 120 minutes from it. <code>500KB</code> became 512,000 bytes, since a kilobyte has 1,024 bytes here. The list and the map were filled as well. The key <code>photo-limit</code> found the parameter <code>photoLimit</code>. In files one writes small letters with dashes, in Java capital letters in the middle, and in environment variables <code>DESK_PHOTOLIMIT</code>. Boot removes dashes and ignores the difference between small and capital letters before it compares.</p>
<p>The gain is in the types. A class that gets a <code>Duration</code> cannot confuse seconds with minutes. And it cannot be changed by accident, because a record has no setters. All settings of the desk are in one place, with their limits and their defaults, and a new colleague reads them in a minute.</p>
<h3>Refused at the door</h3>
<p><code>@Validated</code> switches on the rules that you know from chapter 4. They are checked when the record is made, which is before the first request. Two starts with wrong values show what you get.</p>
[[broken]]
<p>The first report says that the text <i>many</i> cannot become an <code>int</code>. The second lists two broken rules at once. Each entry gives the name, the value and the <b>origin</b>, the place where the value came from. With settings from five sources the origin is the most useful line of all. In both cases the program ended with exit code 1. If this happens while a new version is rolled out, the old copies keep running, and no guest notices. A wrong setting that is found only at the first order would have been found by the guest.</p>
<p>Follow the way of the text yourself. In the animation the second value has no unit. Predict what the record will hold.</p>
<div class="viz" data-viz="jobind"></div>
<h3>The mistakes that nobody reports</h3>
<p>The animation showed that a number without a unit is read as milliseconds. Here is the real application with two such slips, a wrong name and a missing unit.</p>
[[silent]]
<p>It started without a word. <code>tabels</code> belongs to no field, so it was ignored, and the number of tables is still 24. The stay of 90 became <code>PT0.09S</code>, which is 90 milliseconds. Rounded down to minutes this is 0. Guests would have to leave before they sit. A rule can catch the second mistake. <code>@DurationMin(minutes = 15)</code> from Hibernate Validator would have stopped this start. For the first one there is a strict mode, <code>ignoreUnknownFields = false</code>, but then the record objects to every foreign key below its prefix, also in environment variables that somebody else has set.</p>
<p>A better habit is to print the settings once at the start or to look at them through the endpoint <code>configprops</code>, which comes up later. And let your editor help. If you add <code>spring-boot-configuration-processor</code> as an optional dependency, the build writes a small file with all names, types and descriptions, and IntelliJ or VS Code complete the names and underline unknown ones.</p>
<h3>When @Value is enough</h3>
<p>For one single value in one class a record would be more paper than content, and <code>@Value</code> is fine. As soon as two settings belong together or one is used in two places, write the record. What does not belong into settings at all are things that change while the program runs. The record is filled once. If the owner changes the number of tables in the middle of the day, this is data and belongs into a table.</p>
<p>In August 2012 the trading firm Knight Capital lost more than 460 million dollars within 45 minutes. According to the <a href="https://www.sec.gov/newsroom/press-releases/2013-222">US authority SEC</a>, new program code had been deployed incorrectly and woke up an old, defective function. An internal system had sent 97 mails about an error before the market opened, and nobody acted on them. Both halves of this chapter are in the story. A program should refuse to start when something about it is not right, and a warning has to reach somebody.</p>
''', kw=['@ConfigurationProperties', '@ConfigurationPropertiesScan', '@DefaultValue', 'Duration', 'DataSize', 'relaxed binding', '@Validated', 'binding', 'configuration processor', 'ignoreUnknownFields', 'origin', 'Failed to bind properties', 'typed settings', 'Knight Capital', '@Value vs @ConfigurationProperties']),

    part('profiles', '🗂️', 'Profiles and secrets: one jar for every place', '''
<p>A band has one list of songs. In the small bar they leave out the two songs with the wind section, and at the summer festival they add an encore. Nobody writes three complete lists. They write one, and beside it a note for the bar and a note for the festival. The notes contain only what is different.</p>
<p>A service runs in several places as well: on your laptop, on a machine for testing, and where the guests are. These places are called <b>environments</b>. The jar must be the same everywhere, since otherwise you test one program and ship another. Only the settings differ. A <b>profile</b> is the note for one place. It has a name that you choose, such as <code>dev</code> or <code>prod</code>, and you say at the start which ones are active.</p>
<h3>Two ways to write the note</h3>
<p>You can put everything into one file. Three dashes begin a new document, and <code>spring.config.activate.on-profile</code> says when this document counts. Or you write a second file named <code>application-prod.yaml</code>. We begin with a single file and start the same jar three times.</p>
[[prof]]
<p>Without a profile the desk has 24 tables. The log says that no profile is active. With <code>dev</code> name and number come from the second document. With <code>prod</code> there are 40 tables, and the name is still Asha's kitchen, because the note for prod says nothing about the name. This is the same principle as in chapter 1. Boot does not choose a file. It asks for each setting which is the highest layer that names it.</p>
<h3>Two notes at once</h3>
<p>Several profiles may be active at the same time. For the night we add a file of its own, <code>application-night.yaml</code>, and give both names, once in each order. The rule that you find in most texts is that the last one wins.</p>
[[order]]
<p>In both orders the desk has 5 tables. The rule of the last one did not help. It holds among notes of the same kind. But a separate file for a profile always lies above everything inside <code>application.yaml</code>, whatever the order. The document for prod is in the main file, so it loses against the file for the night each time. If you mix both ways of writing, you will stumble over this one day. Decide on one of them for a project. With separate files for both, the last name wins indeed.</p>
<p>The third start is even more important. The profile is called <code>prodd</code>, a slip of the finger. Boot reports that it is active, and that is all. There is no list of allowed names. The desk runs with 24 tables, and if the address of the database had been in the note, it would now talk to the wrong one. Therefore leave out of the common part what must never be guessed. If <code>desk.database-url</code> stands only in the profiles and the record demands it, the start with <code>prodd</code> fails, and that is what you want.</p>
<p>Put your own numbers into the layers. Try the setting that is there, then write 30 into the file for prod and change the order of the names.</p>
<div class="viz" data-viz="joprof"></div>
<h3>Beans for one profile only</h3>
<p><code>@Profile("dev")</code> on a class or a bean method makes the bean only if the profile is active. A pretended payment company for the laptop is a good use. Be careful with it. Each such bean makes the program in production a little different from the one that you tested. Settings that differ are normal. Code that differs should be rare. And never write <code>if (profile is prod)</code> in the middle of a service. Give the difference a name, such as <code>desk.mail.enabled</code>, and ask for this name.</p>
<h3>Secrets are settings that nobody may see</h3>
<p>Passwords and keys do not belong in any of these files, because the files are in the jar and in version control. Chapter 1 used environment variables. They are common, but every program that you start from yours inherits them, and they turn up in error reports. A second way is a folder in which each secret is a small file. Docker and Kubernetes can place such files into a container without writing them to its image. Boot reads the folder as a tree, where each path becomes a name.</p>
[[secret]]
<p>The file <code>desk/mail/from</code> became <code>desk.mail.from</code>, and its content the value. The application needs no code for this. The second start names a folder that does not exist. It fails, and that is right for a secret. With <code>optional:</code> in front, a missing folder would be accepted, which is good for a laptop and dangerous for production. In a larger company the secrets are in a store such as HashiCorp Vault, which hands them out for a short time. There are integrations for Spring, and the idea stays the same. The jar knows the name of the secret and never its value.</p>
<h3>Trace a value by hand</h3>
<p>The base says 24, the document for prod says 40, the file for the night says 5, and somebody starts with <code>--desk.tables=12</code> and both profiles.</p>
<ol>
<li>Lowest layer: 24.</li>
<li>The document for prod counts, so 40 covers 24.</li>
<li>The file for the night lies above the whole main file, so 5 covers 40.</li>
<li>The command line lies on top, so 12 covers 5. The desk has 12 tables.</li>
</ol>
<p>When you do this for a real case and get a different result from the running program, one of the layers is not what you think. The endpoint in the next part shows them to you, with file and line. A common belief is that a profile is a configuration. It is only a condition that switches notes on. You could do without any profile and give each place a folder with its own file, and many teams do exactly this.</p>
''', kw=['Spring profiles', 'spring.profiles.active', 'on-profile', 'application-prod.yaml', 'multi-document yaml', '@Profile', 'profile order', 'last wins', 'configtree', 'spring.config.import', 'secrets', 'Kubernetes secrets', 'Vault', 'environments', 'optional:']),

    part('health', '🩺', 'How are you: health and the two probes', '''
<p>A night nurse walks through the ward every hour. At each bed she looks at two things. Is the person breathing. If not, an alarm goes off at once. And is he awake and able to have visitors. If not, the visitors wait outside. Nobody would start a resuscitation because somebody is asleep. The two questions lead to two very different actions, and it would be terrible to mix them up.</p>
<p>A service has a night nurse too. It is the platform on which it runs, for example Kubernetes, or a load balancer that spreads the requests over several copies. It cannot look into your program. It can only ask over HTTP and look at the status. So the program needs addresses that give an answer about itself. This is the work of <b>Actuator</b>, a part of Boot that you switch on with <code>spring-boot-starter-actuator</code>. It adds a set of addresses below <code>/actuator</code>, which are called <b>endpoints</b>.</p>
<h3>Many small answers make one</h3>
<p>The endpoint <code>health</code> collects the reports of all beans of the type <code>HealthIndicator</code>. Boot brings one for each technology it finds: for the database, for Redis, for the space on the disk. You can add your own. Ours looks after the printer in the kitchen. A file named <code>paper-is-out</code> plays the empty printer. The two settings show the details, which are hidden by default.</p>
[[health]]
<p>The first answer has status 200 and an overall status <code>UP</code>. Below <code>components</code> is one entry for each report, and ours is there. Then the paper runs out. The status changes to 503, which means that the service is not available, and the overall status is <code>DOWN</code>. One bad report is enough, since the worst one decides. The last two requests ask the two special questions, and both still say <code>UP</code>.</p>
<h3>Liveness and readiness</h3>
<p>These are the two looks of the nurse. <b>Liveness</b> asks whether the process is still able to work or should be restarted. <b>Readiness</b> asks whether it should get requests right now. Since Boot 4 both are on by default. They do not include the printer or the database. Boot sets liveness to down only if the application says that it is broken, and readiness is up from the moment when the start is complete until the shutdown begins.</p>
<p>It is tempting to add the database to liveness. Without a database nothing works, so the program must be sick, people think. Try it in the animation. The database is part of liveness there, and it goes away for two minutes.</p>
<div class="viz" data-viz="johealth"></div>
<p>All three copies were restarted, although nothing was wrong with them. The restart did not bring the database back. When it returned, it met three cold copies and all the waiting guests at once. The <a href="https://docs.spring.io/spring-boot/reference/actuator/endpoints.html">reference documentation</a> warns of exactly this chain and says that liveness should not depend on external systems. Now take the database out of liveness, and then try it in readiness. There the decision is harder. If all copies share one database, all of them leave the service together. If you leave it out, the copies stay and can still show the menu from memory. The hanging copy in the list is the case for which liveness was made.</p>
<h3>Who may look</h3>
<p>An endpoint is helpful for you and for a burglar as well. So Boot is careful at three points. By default only <code>health</code> is reachable over HTTP, and without details. Values in <code>env</code> and <code>configprops</code> are shown as stars. And <code>heapdump</code>, which sends the complete memory of the program, is not accessible at all until you allow it.</p>
[[closed]]
<p>In the first start <code>env</code> gives a 404, as if it did not exist, and <code>health</code> says only <code>UP</code>. Where it is open, <code>env</code> still names the file and the line of each setting, which is often all you need. With <code>show-values: when-authorized</code> logged in people see the values too. In the second start two endpoints were opened, and they were moved to a port of their own, 8081. The log shows Tomcat twice. The guests use 8080, and 8081 stays inside your network. One more setting belongs to this. When the probes run on another port, they could be green while the main port is stuck. With <code>management.endpoint.health.probes.add-additional-paths=true</code> they are available as <code>/livez</code> and <code>/readyz</code> on the main port as well.</p>
<p>What happens without this care was shown in December 2024. Researchers had found a Java application of the Volkswagen group whose heap dump was open to the internet. In the memory lay valid keys for the cloud storage, in plain text, as the <a href="https://threats.wiz.io/all-incidents/volkswagen-massive-data-leak-through-spring-boot-actuator-misconfiguration">security company Wiz summarises</a>. Memory contains every secret that the program uses. If you use <code>include: "*"</code> to try something, take it out again on the same day. With Spring Security on board, add a rule for <code>/actuator/**</code> as in chapter 7.</p>
<h3>What a good report looks like</h3>
<p>A health check runs every few seconds on each copy. It must be quick and must not cost anything. Ask the database for <code>select 1</code> and not for a report. Give each check a short timeout, because a check that waits for 30 seconds is worse than none. And ask what somebody should do when it is red. If the answer is nothing, it is a metric and not a health check. A frequent misunderstanding is that <code>UP</code> means that everything is well. It means that the process answers. Whether guests are happy is told by the numbers in the next part.</p>
''', kw=['Actuator', 'health endpoint', 'HealthIndicator', 'liveness probe', 'readiness probe', 'Kubernetes probes', 'exposure.include', 'management.server.port', 'heapdump', 'show-details', 'show-values', '/livez', '/readyz', 'cascading failure', 'Volkswagen heapdump', '503']),

    part('metrics', '📊', 'Counting and timing: metrics with Micrometer', '''
<p>A baker wants to know how his morning went. He could film the shop and watch the film in the evening, four hours of it. Instead he makes tally marks: one for each customer, one for each loaf, and with a stopwatch he notes how long each one waited. In the evening he has a small sheet of paper. It does not say who Mrs Rao was. It says that at eight o'clock nine people were waiting and that rolls ran out before bread. For most decisions this is enough, and it cost him nothing.</p>
<p><b>Metrics</b> are these tally marks. A metric is a number with a name that changes over time. It costs a few bytes, however many requests come. That makes it the first thing to look at and the thing that alarms are built on. The library for this is <b>Micrometer</b>. Your code talks to its <code>MeterRegistry</code>, and Micrometer passes the numbers on to whatever system you use, as SLF4J does for logs. Boot measures a lot without your help: every HTTP request, the memory, the threads, the connection pool.</p>
<h3>Three kinds of numbers</h3>
<p>A <b>counter</b> only goes up, like the tally marks. A <b>gauge</b> is a level that goes up and down, like the number of people in the queue. It is read when somebody asks. A <b>timer</b> counts and measures at the same time: how many, how long in total, and the longest. Our controller uses one of each. Then we send nine quick orders and one slow one.</p>
[[metric]]
<p>The output has the format of <b>Prometheus</b>, a widespread system that stores such numbers. It comes by every few seconds, fetches this page and writes down each line with the time. Go through the lines. The counter has two rows, dosa with 1 and idli with 9, because we gave it the tag <code>dish</code>. The gauge is at 9, ten orders minus one that was picked up. The timer was used 10 times and adds up to about 0.447 seconds. The last two lines come from Boot itself. The address in them is <code>/orders/{dish}</code>, the pattern and not the real address. This will matter in a moment.</p>
<h3>The average describes nobody</h3>
<p>Divide the sum by the number: 0.447 seconds / 10 = 44.7 milliseconds. Not one of the ten orders took 45 ms. Nine took about 5 and one took 400. If you only watch the average, the guest with the 400 disappears. That is why we asked for two <b>percentiles</b>. p50, also called the median, is the value that half of all requests stay below. Here it is about 5 ms. p99 is the value that 99 of 100 stay below, and it is about 402 ms. Micrometer estimates percentiles with little memory, so 402 is not exactly the 400 of the longest one.</p>
<div class="viz" data-viz="jolat"></div>
<p>Now write twenty times into the field that are all near 50, and then change one of them to 5000. The median does not move. The average jumps to about 300, a time that no guest had. Only p99 shows the 5000. In a day with thousands of quick requests the average would hardly move at all, and the slow ones would stay hidden in it. With 1,000 requests a minute p99 stands for ten people each minute.</p>
<p>Percentiles from several copies cannot be added up or averaged. The median of two medians is not the median of all. If you run several copies, let each one count into <b>buckets</b> instead, how many took less than 10 ms, less than 100 ms and so on. Counts can be added, and Prometheus calculates the percentile from the sum. An assignment does this with one setting.</p>
<h3>Tags multiply</h3>
<p>A <b>tag</b> divides a metric. With the tag dish you can ask for idli alone. It is tempting to add more, for example the name of the guest. Each combination of values that occurs becomes a row of its own, a <b>time series</b>. It stays in the memory of your service until the next start. Here 200 different guests order one thing each. To keep it short their names stand in the place of the dish.</p>
[[series]]
<p>200 guests made 200 rows for one single counter. The metric of Boot has still one row for all of them, because it uses the pattern of the address. The number of different values of a tag is called its <b>cardinality</b>. Prometheus advises in its <a href="https://prometheus.io/docs/practices/naming/">guide</a> against tags such as user ids and mail addresses for this reason. Count for yourself.</p>
<div class="viz" data-viz="jocard"></div>
<p>Three small tags gave at most 450 rows. Now switch on the guest. The number passes 20 million, and it grows with each new customer. Services have died of their own metrics in this way, out of memory in the week of their greatest success. As a protection Boot stops after 100 different addresses for its own web metrics. For your own tags you have to think yourself. Write down all possible values of a tag. If you cannot finish the list, it is not a tag.</p>
<h3>What is worth an alarm</h3>
<p>Begin with four numbers for each service: how many requests, how many of them fail, how long they take, and how full the scarcest thing is, usually the connection pool. The book on site reliability engineering from Google calls them the four golden signals. An alarm should ring only when guests suffer and somebody can do something. A processor at 90 percent with quick answers is a machine that earns its money. Name your metrics after the work and not after classes, and give the unit to Micrometer and not to the name. Metrics tell you that something is wrong and where to look. They never say why. For that you need the next two parts.</p>
''', kw=['Micrometer', 'MeterRegistry', 'counter', 'gauge', 'timer', 'percentile', 'p99', 'median', 'Prometheus', 'cardinality', 'tags', 'time series', 'max-uri-tags', 'golden signals', 'histogram buckets', 'http.server.requests', 'average latency']),

    part('logs', '📓', 'A diary that a machine can read: structured logs', '''
<p>A ship has a logbook. Every hour the officer writes a line: position, wind, what happened. After an accident people read it from the first page to the last. That works for one ship. Now imagine a harbour office that receives the books of 300 ships, each written in the captain's own style. <i>Wind strong again.</i> <i>Storm since four.</i> <i>Blowing at 9.</i> The question which ships had a storm at five o'clock cannot be answered in a day. If all ships fill in the same columns, it takes a second.</p>
<p>A log is this diary of a program. In chapter 1 you saw its lines in the terminal. For a person at one machine they are perfect. In production ten copies write a million lines an hour, and nobody reads them. They are sent to a store, such as Elasticsearch, Loki or a cloud service, and somebody searches there. For the search the columns decide.</p>
<h3>Text for people, JSON for machines</h3>
<p>Look at the controller first. The line at the level INFO has a fixed text, <i>order taken</i>, and two values with names beside it. The level DEBUG is for details that are not written normally. The program runs twice, once as usual and once with a single setting.</p>
[[logs]]
<p>In the first run the line says only <i>order taken</i>. The number of the order and the guest are missing. The normal format for the terminal does not print such named values, and nobody tells you. In the second run each line is a JSON object, and there they are, <code>"orderId":12</code> and <code>"guest":"Asha"</code>, as keys of their own. This is called <b>structured logging</b>. The word <code>ecs</code> names a set of agreed key names from the company behind Elasticsearch. <code>logstash</code> and <code>gelf</code> are two others that Boot knows. Choose the one that your store expects.</p>
<p>Compare the two ways to write such a line. <code>log.info("order " + id + " from " + guest)</code> makes a new text for each order, and to count all orders you need a pattern. With a fixed text and values beside it you search for <code>message = "order taken"</code> and group by guest. An exception becomes a key as well, with the complete stack trace in one line. In plain text a stack trace has 40 lines, and a store that treats each line as an event scatters them over the results.</p>
<p>In practice one switches this on for production only, with <code>logging.structured.format.console: ecs</code> in the file for that profile. On the laptop the readable form stays. If you want the values there too, write them into the text with placeholders as well.</p>
<h3>Levels, and how to change them at night</h3>
<p>Each line has a level, and each logger has a threshold. ERROR means that something failed and a person should look. WARN means that something is odd but was handled. INFO marks the events that you want to see in a normal week, such as a start or an order. DEBUG and TRACE are for the search. Boot begins at INFO.</p>
<p>At three in the morning you want DEBUG for one package. A restart with another setting would take a while, and with bad luck the trouble would be gone. The endpoint <code>loggers</code> changes the level while the program runs. We have opened it here.</p>
[[level]]
<p>Before, there was one line for an order. After the request with <code>DEBUG</code> there are two, and the new one shows which guest was looked up. The answer of the endpoint was 204, done and nothing to say. The change applies to this one copy and is gone after the next start. Set it back with <code>{"configuredLevel": null}</code>. Because anyone who reaches this address can fill your disk with DEBUG lines, it must be protected in the same way as the others.</p>
<h3>What a line costs</h3>
<p>Calculate with modest numbers. A service handles 200 requests a second and writes 5 lines for each, 500 bytes as JSON. That is 200 × 5 × 500 = 500,000 bytes each second, and with 86,400 seconds in a day about 43 GB. With DEBUG it may be ten times as much. Most log stores charge by volume, and many teams pay more for their logs than for the machines. Two lines at the end of a request that say everything are better than twenty on the way.</p>
<p>The write itself takes time too. The request waits until the line is out. If the disk is slow, every guest is slow. Therefore do not log inside a loop over thousands of things. Write one line with the count.</p>
<h3>What must never be in it</h3>
<p>Logs are copied to many places, read by many people and kept for months. Passwords, tokens, card numbers and complete request bodies do not belong there. Our example writes the name of the guest, and for a course that is fine. In a real service write his number, so that the person can be found by those who may look him up. Also remember that the text may come from outside. If somebody types a line break into his name, a plain text log shows a second, invented line. In JSON the break is written as <code>\\n</code> and stays inside its value, which is one more reason for the structured form.</p>
<p>A widespread habit is to write a line at the beginning and at the end of each method, to be on the safe side. Such logs are long and say nothing. Before you write a line, imagine the person who will search for it and ask which question it answers. For the question <i>how many</i> there are metrics, and for <i>where did the time go</i> there are traces.</p>
''', kw=['structured logging', 'logging.structured.format.console', 'ECS', 'logstash', 'GELF', 'SLF4J', 'addKeyValue', 'log levels', 'loggers endpoint', 'DEBUG in production', 'log volume', 'log injection', 'sensitive data in logs', 'JSON logs', 'MDC']),

    part('trace', '🧵', 'The thread through all services: tracing', '''
<p>A parcel from Chennai to Hamburg passes eleven stations. When it is late, the sender could call each station and ask whether they had seen it around Tuesday. He does not have to. When he handed it in, it got a number. Each station scans the number and notes when the parcel came and when it left. Type the number into a web page and you see the whole journey. You also see that it lay in one place for four days.</p>
<p>A request in a modern system makes such a journey. The desk asks the kitchen, the kitchen asks the store, the store asks a database. If a guest waits for three seconds, each service has its own log and its own metrics, and each one says that it was somebody else. What is missing is the number of the parcel. <b>Tracing</b> gives one to each request and passes it on. The whole journey is called a <b>trace</b>. The stay at one station is a <b>span</b>, with a name, a beginning, an end, a number of its own and the number of the span that caused it, its <b>parent</b>.</p>
<h3>How the number travels</h3>
<p>Within one program it is kept with the current thread. Between two programs it goes along as an HTTP header, <code>traceparent</code>. This header is a standard of the W3C, so that a Java service and a Python service understand each other. It holds the number of the trace, the number of the calling span and a mark whether this trace is recorded.</p>
<p>In Boot you add <code>spring-boot-starter-opentelemetry</code>. <b>OpenTelemetry</b> is a common standard for telemetry, with libraries for many languages, and most tracing systems understand it. The spans themselves are measured by Micrometer, which already watches each request for the metrics. So one observation gives you a metric and a span. You write no code for it. Our example has a class that prints the spans, because on this page no tracing server is running.</p>
[[trace]]
<p>Begin with the two log lines. They come from two different requests in two threads, and both carry the same first number in square brackets. It is the trace. The second number, after the dash, is the span, and it differs. Boot adds them to each line of the log by itself. This is what makes the log searchable: with the first number you find every line that this order caused, in every service.</p>
<p>Now the spans, printed from the inside to the outside, since a span is reported when it ends. The kitchen needed 142 ms. The call to the kitchen took 215 ms as seen from the desk. The whole order took 259 ms. The parent of the kitchen is the call, and the parent of the call is the order. The order has only zeros there, it is the first. Do the subtraction. 215 − 142 = 73 ms passed between the two, for building the connection and for the first use of many classes. 259 − 215 = 44 ms were the desk's own work. The kitchen itself slept 120 of its 142 ms. You have just found out where the time went without looking into any code.</p>
<h3>Joining a journey</h3>
<p>If the caller already has a number, the service takes part in his trace and does not begin a new one. We play the caller and send the header by hand.</p>
[[join]]
<p>The log lines and all spans carry the trace <code>0af7651916cd43dd8448eb211c80319c</code> from our header. The parent of the outermost span is the span of the caller, <code>b7ad6b7169203331</code>. So the chain does not break at the border between two teams or two languages.</p>
<p>It breaks somewhere else, and this is the most common mistake. The number is passed on only by clients that were made with the builder from Boot, <code>RestClient.Builder</code>. If you write <code>RestClient.create()</code>, everything works, and the trace ends there. The same happens when you start a thread by hand, because the number is tied to the thread. Chapter 12 returns to this for background work.</p>
<h3>Read the bars</h3>
<p>A tracing system draws each span as a bar on a time line. In the animation an order asks three services. Look at the shape first. Stairs mean one after the other, bars above each other mean at the same time.</p>
<div class="viz" data-viz="jotrace"></div>
<p>With the numbers at the start the order takes 520 ms, and the payment is the longest part. Switch to asking all three at the same time, and it takes 320. Making the guest card faster would save 80 ms in the first case and nothing in the second. Before you make something faster, look whether anybody is waiting for it.</p>
<h3>Not every journey is recorded</h3>
<p>A trace with ten spans is a few kilobytes. With 1,000 requests a second that would be terabytes in a month. So only a part is kept. This is called <b>sampling</b>, and in Boot the default is 0.1, one of ten. The decision is made at the first station and travels with the number, so that a trace is either complete or absent. For the search for one certain complaint this is a pity, and you can raise the share. In our example it is 1.0. The numbers in the log are there in any case, also for traces that are not kept. The spans go out in packets every five seconds, in the background. If the tracing server is away, they are dropped, and the guest notices nothing.</p>
<p>To send them to a real system, set <code>management.opentelemetry.tracing.export.otlp.endpoint</code> to the address of a collector, for example <code>http://localhost:4318/v1/traces</code>. Jaeger and Grafana Tempo accept this directly. Boot can also use the names of OpenTelemetry for its metrics and spans, with <code>management.observations.conventions: opentelemetry</code>. In our trial <code>http_server_requests_seconds</code> then became <code>http_server_request_duration_seconds</code>. Existing dashboards and alarms look for the old names, so decide this at the beginning of a project.</p>
<h3>The three together</h3>
<p>Metrics, logs and traces are often sold as three products. They are three views of one event, and the number connects them. This is how a night with an alarm goes when all three are in place.</p>
<div class="viz" data-viz="flow" data-k="hunt"></div>
<p>Notice the order. The metric is cheap and covers everybody, so the alarm sits there. The trace shows one request and names the station. The log explains. Whoever begins with the log searches in a haystack. A small service with one database can live without tracing for a long time, because there is only one station. The number in the log is worth having from the first day. System Design treats the ideas behind all this in its chapter on observability, if you want to read more.</p>
''', kw=['tracing', 'OpenTelemetry', 'spring-boot-starter-opentelemetry', 'span', 'trace id', 'traceparent', 'W3C trace context', 'Micrometer Tracing', 'sampling probability', 'SpanExporter', 'OTLP', 'Jaeger', 'Tempo', 'correlation id', 'RestClient.Builder', 'observability', 'semantic conventions']),

    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab your own service gets a form for its settings and three windows to look through. Plan about an hour. You need nothing new, only the JDK, curl and your project. The last step is optional and uses Docker, whose setup was in chapter 8.</p>
<div class="lab"><p><b>Lab: make a service that can speak about itself.</b></p>
<ol>
<li>Collect all <code>@Value</code> fields of your project and move them into one record with <code>@ConfigurationProperties</code>. Add <code>@ConfigurationPropertiesScan</code> to the main class.</li>
<li>Give each field a rule or a default. Start with a wrong value on purpose and read the report.</li>
<li>Write <code>application-prod.yaml</code> with only what differs. Start with <code>--spring.profiles.active=prod</code> and check the line about profiles in the log.</li>
<li>Add <code>spring-boot-starter-actuator</code>. Call <code>/actuator/health</code>, <code>/actuator/health/liveness</code> and <code>/actuator/health/readiness</code>.</li>
<li>Expose <code>metrics</code> and call <code>/actuator/metrics/http.server.requests</code>. Send ten requests and call it again.</li>
<li>Add one counter for something that your business cares about, with one tag. Write down all possible values of the tag before you do.</li>
<li>Start with <code>--logging.structured.format.console=ecs</code> and pipe one line through a formatter: <code>curl</code> your service, copy the line, and paste it into <code>jq .</code> (Windows: <code>winget install jqlang.jq</code>, macOS: <code>brew install jq</code>, Debian and Ubuntu: <code>sudo apt install jq</code>).</li>
<li>Optional: run <code>docker run --rm -p 16686:16686 -p 4318:4318 jaegertracing/jaeger</code>, add <code>spring-boot-starter-opentelemetry</code>, set the endpoint from the part on tracing and the sampling to 1.0, and look at your traces on <code>localhost:16686</code>.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. All four were built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Without paper the kitchen gets no orders, so this copy should not receive guests. It must not be restarted either. Change only settings.
<details class="sol"><summary>Solution</summary>[[sol-ready]]<p>A <b>group</b> is a selection of reports with an address of its own, and readiness is such a group. We named <code>readinessState</code> as well, because the group is replaced and not extended. Without it the copy would count as ready during its shutdown. The tempting way is to put the printer into liveness. Then the copy would be restarted again and again, and a restart brings no paper. If all copies share one printer, this solution takes all of them out of service. Then it is better to accept the order and print it later.</p></details></div>
<div><b class="lv">Medium</b>If mail is switched on, the sender must be given. If it is off, the sender may be missing. Make sure that a wrong combination stops the start.
<details class="sol"><summary>Solution</summary>[[sol-mail]]<p>A rule at a single field cannot see its neighbour. A method with <code>@AssertTrue</code> in the inner record can. It has to begin with <code>is</code> or <code>get</code>, so that the validator finds it. The second half is <code>@Valid</code> at the field <code>mail</code>, the same trap as in chapter 4: without it nobody opens the inner box. A test in the constructor of the record would work as well, but it reports only the first mistake and not all of them.</p></details></div>
<div><b class="lv">Medium</b>You run eight copies and want to know which share of all orders took less than 100 ms. Percentiles from eight copies cannot be combined. Find the setting that makes the timer count into buckets, and switch off the counter <code>desk.orders</code> on the way.
<details class="sol"><summary>Solution</summary>[[sol-max]]<p>Read the buckets as <i>up to</i>. Up to 10 ms there were 9, up to 100 ms also 9, up to 500 ms all 10. For eight copies add the eight numbers of the bucket 0.1 and divide by the sum of the counts. The percentiles disappeared from the output, because a Prometheus metric is either the one or the other. Look also at what else is missing. The gauge <code>desk.orders.open</code> is gone too, since the switch works on everything that begins with the name.</p></details></div>
<div><b class="lv">Hard</b>A guest calls and says that his order failed. You want to ask him for a number and find his lines at once. Return the number of the trace in each answer.
<details class="sol"><summary>Solution</summary>[[sol-id]]<p>The header and the log carry the same number. The filter runs after the one of Boot that begins the span, because filters without an order come last. It sets the header before it passes the request on. Afterwards the answer may already be on its way, and then it is too late for a header. Many teams show this number in their error page. It gives away nothing, since it is random. It does not say whether the trace was kept, and with a share of 0.1 nine of ten will be missing in the tracing system, while the log lines exist.</p></details></div>
</div>
''', kw=['lab', 'assignments', 'solutions', 'health group', 'readinessState', '@AssertTrue', 'slo buckets', 'management.metrics.distribution.slo', 'X-Trace-Id', 'Jaeger', 'jq', 'exercise', 'OncePerRequestFilter']),
]

INFO = {'title': 'A form, a note for each place and three windows', 'panels': [
    panel([['e', '📇'], ['t', '@ConfigurationProperties("desk")', {'b': 1, 'size': 10}]], 'The form', 'Types, limits and defaults.', 'Wrong values stop the start.'),
    panel([['e', '🗂️'], ['t', 'spring.profiles.active=prod', {'b': 1, 'size': 10}]], 'The note', 'Only what differs.', 'Secrets come from outside.'),
    panel([['e', '🩺'], ['t', '/actuator/health/liveness', {'b': 1, 'size': 10}]], 'Two questions', 'Restart me, or send me guests.', 'Never ask liveness about others.'),
    panel([['e', '🧵'], ['t', 'metric, trace, log', {'b': 1, 'size': 10}]], 'Three windows', 'That, where and why.', 'One number connects them.')],
    'remember': 'Put settings that belong together into one record with types and rules, let a profile hold only what differs, keep liveness about the process itself, choose tags with few values, look at p99 and not at the average, write logs with named values, and follow the number of the trace from the alarm to the line.'}

REAL = [
    ['📈', 'Knight Capital, 1 August 2012', 'Code that was deployed incorrectly woke an old function. 97 internal mails mentioned an error before the market opened, and nobody acted. The loss was more than 460 million dollars. <a href="https://www.sec.gov/newsroom/press-releases/2013-222">SEC, press release 2013-222</a>'],
    ['🚗', 'A heap dump on the internet, December 2024', 'Researchers fetched the memory of a Java application of the Volkswagen group through an open Actuator address and found valid cloud keys in it. <a href="https://threats.wiz.io/all-incidents/volkswagen-massive-data-leak-through-spring-boot-actuator-misconfiguration">Summary by Wiz</a>'],
    ['🩺', 'Probes in the Boot documentation', 'If liveness depends on a database, the platform may restart all copies when the database fails, and one failure becomes many. <a href="https://docs.spring.io/spring-boot/reference/actuator/endpoints.html">Actuator reference, Kubernetes probes</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome. Your service gets a form for its settings and three windows through which you can look inside.',
        'स्वागत है। आपकी service को settings का form और अंदर देखने की तीन खिड़कियाँ मिलेंगी।', 'ಸ್ವಾಗತ. ನಿಮ್ಮ service ಗೆ settings ಫಾರ್ಮ್ ಮತ್ತು ಒಳಗೆ ನೋಡಲು ಮೂರು ಕಿಟಕಿಗಳು ಸಿಗುತ್ತವೆ.', 'ସ୍ୱାଗତ। ଆପଣଙ୍କ service ପାଇବ settings ର form ଓ ଭିତରକୁ ଦେଖିବାର ତିନୋଟି ଝରକା।',
        'مرحبًا. ستحصل خدمتك على استمارة لإعداداتها وثلاث نوافذ تنظر منها إلى داخلها.', 'Willkommen. Dein Dienst bekommt ein Formular für seine Einstellungen und drei Fenster nach innen.'),
    say('typed', 'The form', 'A record with ConfigurationProperties gives each setting a type, a default and a rule. A wrong value stops the start.',
        'ConfigurationProperties वाला record हर setting को type, default और नियम देता है। गलत value start रोक देती है।', 'ConfigurationProperties record ಪ್ರತಿ setting ಗೆ type, default ಮತ್ತು ನಿಯಮ ಕೊಡುತ್ತದೆ.', 'ConfigurationProperties record ପ୍ରତି setting କୁ type, default ଓ ନିୟମ ଦିଏ।',
        'يعطي السجل مع ConfigurationProperties كل إعداد نوعًا وقيمة افتراضية وقاعدة، والقيمة الخاطئة توقف البدء.', 'Ein Record mit ConfigurationProperties gibt jeder Einstellung einen Typ, einen Standardwert und eine Regel.'),
    say('profiles', 'Profiles', 'A profile is a note with what is different in one place. Secrets come from outside and never sit in the jar.',
        'Profile एक पर्ची है जिसमें केवल अंतर लिखा है। Secrets बाहर से आते हैं, jar में नहीं।', 'Profile ಎಂದರೆ ವ್ಯತ್ಯಾಸ ಮಾತ್ರ ಬರೆದ ಚೀಟಿ. Secrets ಹೊರಗಿನಿಂದ ಬರುತ್ತವೆ.', 'Profile ହେଉଛି କେବଳ ଫରକ ଲେଖା ଚିଠା। Secrets ବାହାରୁ ଆସେ।',
        'الملف الشخصي ورقة تحوي ما يختلف في مكان واحد، والأسرار تأتي من الخارج.', 'Ein Profil ist ein Zettel mit dem, was an einem Ort anders ist. Geheimnisse kommen von außen.'),
    say('health', 'Health', 'Liveness asks whether to restart the process. Readiness asks whether to send it guests. Keep the database out of liveness.',
        'Liveness पूछता है कि restart करें या नहीं। Readiness पूछता है कि मेहमान भेजें या नहीं।', 'Liveness restart ಬೇಕೇ ಎಂದು ಕೇಳುತ್ತದೆ. Readiness ಅತಿಥಿಗಳನ್ನು ಕಳುಹಿಸಬೇಕೇ ಎಂದು ಕೇಳುತ್ತದೆ.', 'Liveness ପଚାରେ restart ଦରକାର କି। Readiness ପଚାରେ ଅତିଥି ପଠାଇବା କି।',
        'يسأل فحص الحياة هل نعيد التشغيل، ويسأل فحص الجاهزية هل نرسل الضيوف. لا تضع قاعدة البيانات في الأول.', 'Liveness fragt, ob der Prozess neu gestartet werden soll. Readiness fragt, ob er Gäste bekommt.'),
    say('metrics', 'Metrics', 'Counters, gauges and timers are cheap tally marks. Watch the ninety ninth percentile, and use tags with few values.',
        'Counter, gauge और timer सस्ती गिनती हैं। p99 देखिए और कम values वाले tags रखिए।', 'Counter, gauge, timer ಅಗ್ಗದ ಎಣಿಕೆ. p99 ನೋಡಿ, ಕಡಿಮೆ values ಇರುವ tags ಬಳಸಿ.', 'Counter, gauge, timer ଶସ୍ତା ଗଣନା। p99 ଦେଖନ୍ତୁ, କମ୍ values ଥିବା tags ରଖନ୍ତୁ।',
        'العدادات والمقاييس والمؤقتات علامات رخيصة. راقب المئين التاسع والتسعين واستخدم وسومًا قليلة القيم.', 'Zähler, Pegel und Stoppuhren sind billige Strichlisten. Achte auf p99 und nimm Tags mit wenigen Werten.'),
    say('logs', 'Logs', 'Structured logs give each value a name, so that a machine can search them. Levels can be changed while the program runs.',
        'Structured logs हर value को नाम देते हैं, ताकि machine खोज सके। Level चलते program में बदल सकते हैं।', 'Structured logs ಪ್ರತಿ value ಗೆ ಹೆಸರು ಕೊಡುತ್ತವೆ. Level ಅನ್ನು ಓಡುತ್ತಿರುವಾಗಲೇ ಬದಲಿಸಬಹುದು.', 'Structured logs ପ୍ରତି value କୁ ନାମ ଦିଏ। Level ଚାଲୁଥିବା ବେଳେ ବଦଳାଯାଏ।',
        'تعطي السجلات المنظمة كل قيمة اسمًا لتبحث فيها الآلة، ويمكن تغيير المستوى أثناء التشغيل.', 'Strukturierte Logs geben jedem Wert einen Namen. Die Stufe lässt sich im laufenden Betrieb ändern.'),
    say('trace', 'Tracing', 'A trace is the parcel number of a request. Each station adds a span, and the longest bar shows where the time went.',
        'Trace request का parcel नंबर है। हर station एक span जोड़ता है, सबसे लंबी पट्टी बताती है समय कहाँ गया।', 'Trace ಎಂದರೆ request ನ ಪಾರ್ಸೆಲ್ ಸಂಖ್ಯೆ. ಪ್ರತಿ ನಿಲ್ದಾಣ span ಸೇರಿಸುತ್ತದೆ.', 'Trace ହେଉଛି request ର parcel ନମ୍ବର। ପ୍ରତି station span ଯୋଡ଼େ।',
        'الأثر هو رقم طرد الطلب، وتضيف كل محطة مدى، وأطول شريط يبين أين ذهب الوقت.', 'Eine Trace ist die Paketnummer einer Anfrage. Jede Station fügt einen Span hinzu.'),
    say('lab', 'Lab', 'Give your own service a form and three windows, and then try the four assignments.',
        'अपनी service को form और तीन खिड़कियाँ दीजिए, फिर चार assignments आज़माइए।', 'ನಿಮ್ಮ service ಗೆ ಇವನ್ನು ಸೇರಿಸಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'ନିଜ service ରେ ଏହା ଯୋଡ଼ନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'أعط خدمتك استمارة وثلاث نوافذ، ثم جرّب التمارين الأربعة.', 'Gib deinem eigenen Dienst ein Formular und drei Fenster, und probiere dann die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'What does a record with @ConfigurationProperties("desk") give you over single @Value fields?', ['All settings below desk in one place, with types and rules', 'Settings that change while the program runs', 'Encrypted passwords', 'A faster start'], 0, 'A form and not a letter.', 'The record is filled once at the start, so it does not follow later changes. It encrypts nothing, and the time for the start stays the same.'),
    quiz('e', 'The file says stay: 90, and the field is a Duration. What does the record hold?', ['90 milliseconds', '90 minutes', '90 seconds', 'Nothing, the start fails'], 0, 'What does Boot take when no unit is there?', 'Without a unit milliseconds are used. Minutes is what the author meant, and that is why it goes unnoticed. The start fails only if a rule or an impossible text stops it.'),
    quiz('e', 'Which of these is a gauge?', ['The number of open orders right now', 'The number of orders since the start', 'The time that an order took', 'The text of the last error'], 0, 'Which number can go down?', 'Orders since the start only go up, so that is a counter. A time belongs into a timer. A text is no metric at all, it belongs into the log.'),
    quiz('e', 'What is a span?', ['One piece of work in a trace, with a beginning and an end', 'The complete journey of a request', 'A line of the log', 'The time between two starts'], 0, 'One station of the parcel.', 'The complete journey is the trace, and it consists of spans. A log line can carry the number of a span, but it is only a moment and has no length.'),
    quiz('m', 'You start with --spring.profiles.active=prodd by mistake. What happens?', ['The application starts with the common settings', 'It does not start, because the profile is unknown', 'It uses the settings of prod', 'It asks for the right name'], 0, 'Is there a list of profiles?', 'There is none, so any name is allowed. The note for prod is not read. Settings that must not be guessed should therefore be missing from the common part.'),
    quiz('m', 'application.yaml has a document for prod with tables 40. application-night.yaml says 5. Active: night,prod. How many tables?', ['5', '40', '24', 'An error, because two values exist'], 0, 'Which kind of layer lies on top?', 'A separate file for a profile lies above everything in application.yaml, whatever the order of the names. The last one wins only among layers of the same kind.'),
    quiz('m', 'The database is away for a minute. Which setup lets Kubernetes restart all copies at once?', ['The database is part of liveness', 'The database is part of readiness', 'The database is in no probe', 'The database has a metric'], 0, 'Which question leads to a restart?', 'Only a failed liveness leads to a restart. With readiness the copies would stop getting requests for that minute and then go on. A metric does nothing by itself.'),
    quiz('m', 'Nine requests take 10 ms and one takes 910 ms. The average is 100 ms. What does it tell you about a typical guest?', ['Nothing, nobody waited 100 ms', 'Most guests waited about 100 ms', 'Half of the guests waited 100 ms or less, half more', 'Everybody waited less than 100 ms'], 0, 'Look at the ten values.', 'The number lies in the empty space between 10 and 910. The sentence with half and half describes the median, which is 10 here. The last one forgets the guest with 910.'),
    quiz('m', 'Which tag is dangerous for a counter?', ['The mail address of the guest', 'The HTTP method', 'The status', 'The kind of dish on a menu with 40 dishes'], 0, 'Can you write down all possible values?', 'Mail addresses grow with each customer, and each one makes new rows. Methods and statuses are few, and 40 dishes are a number that you know.'),
    quiz('h', 'A trace shows the desk, but the call to the kitchen is missing in it. The kitchen has a trace of its own. What is the likely reason?', ['The client was made with RestClient.create() and not with the builder from Boot', 'The sampling is 0.1', 'The kitchen is written in another language', 'The clocks differ'], 0, 'Who puts the header on the request?', 'Only clients made with the builder send traceparent. With sampling the whole trace would be missing and not a part. The header is a standard for all languages. Clocks move the bars but do not separate them.'),
    quiz('h', 'log.atInfo().addKeyValue("orderId", 12).log("order taken") prints only "order taken" in your terminal. Why?', ['The normal text format leaves named values out, the structured formats write them', 'The level INFO hides values', 'orderId must be a String', 'The value was lost, because log() comes last'], 0, 'Which format is on?', 'With logging.structured.format.console=ecs the key orderId appears. The level decides about whole lines. The type does not matter, and the call has to end with log().'),
    quiz('h', 'p99 of copy A is 100 ms, p99 of copy B is 900 ms. What is p99 of both together?', ['It cannot be calculated from these two numbers', '500 ms', '1,000 ms', '900 ms in any case'], 0, 'How many requests did each one have?', 'If B had one request and A a million, the result is near 100. If they had the same number, it is higher. Buckets can be added, and from the sum the percentile can be estimated.'),
])

CALC = [
    calc('e', 'A timer shows count 250 and sum 7.5 seconds. What is the average in milliseconds?', '30', 'Sum divided by count, then into milliseconds.', ['<span class="eq">7.5 / 250 = 0.03 s</span>', '<span class="eq">0.03 × 1,000 = 30 ms</span>']),
    calc('e', 'A setting says photo-limit: 3KB. How many bytes are that in Boot?', '3072', 'A kilobyte has 1,024 bytes here.', ['<span class="eq">3 × 1,024 = 3,072</span>']),
    calc('m', 'A counter has the tags method with 4 values, status with 5 and shop with 60. How many rows can it make at most?', '1200', 'Tags multiply.', ['<span class="eq">4 × 5 = 20</span>', '<span class="eq">20 × 60 = 1,200</span>']),
    calc('m', 'These ten times were measured: 12, 9, 11, 10, 300, 10, 9, 13, 11, 10. What is the median, if you take place 0.5 × 10 after sorting?', '10', 'Sort first.', ['Sorted: 9, 9, 10, 10, 10, 11, 11, 12, 13, 300', 'Place 5 holds 10.', 'The average would be 39.5.']),
    calc('m', 'A service writes 4 lines of 600 bytes for each request and gets 150 requests a second. How many GB are that in a day? Take 1 GB = 1,000,000,000 bytes and round to a whole number.', '31', 'Bytes in a second, then times 86,400.', ['<span class="eq">4 × 600 × 150 = 360,000 bytes each second</span>', '<span class="eq">360,000 × 86,400 = 31,104,000,000</span>', 'About 31 GB.']),
    calc('h', 'An order needs 40 ms of its own work and then asks three services, one after the other: 90, 250 and 110 ms. How many ms are saved if all three are asked at the same time?', '200', 'Compare the sum with the longest.', ['One after the other: <span class="eq">40 + 90 + 250 + 110 = 490</span>', 'At the same time: <span class="eq">40 + 250 = 290</span>', '<span class="eq">490 − 290 = 200 ms</span>']),
    calc('h', 'Three copies counted how many requests took up to 100 ms: 900 of 1,000, 450 of 500 and 1,950 of 2,500. How many percent of all requests took up to 100 ms? Round to one decimal.', '82.5', 'Add the counts first, divide last.', ['<span class="eq">900 + 450 + 1,950 = 3,300</span>', '<span class="eq">1,000 + 500 + 2,500 = 4,000</span>', '<span class="eq">3,300 / 4,000 = 0.825</span>', 'The average of the three shares would be 86, and that is wrong, because the copies had different amounts of work.']),
]

T = {
    'slug': 'java-spring-config-observe', 'title': 'Settings, health, metrics, logs and traces', 'short': 'Config and telemetry', 'emoji': '🩺', 'module': MODULE, 'minutes': 105, 'added': '2026-12-25', 'spring': True,
    'lead': 'A service that nobody can look into is a sealed box. In this chapter it gets a proper form for its settings, a note for each place where it runs, and an honest answer to the question how it is. Then come three windows: numbers that show that something is wrong, traces that show where, and logs that say why.',
    'desc': 'Configuration and observability in Spring Boot 4.2: @ConfigurationProperties records with validation, profiles and the order of layers, secrets from files, Actuator health with liveness and readiness probes, Micrometer counters, gauges, timers and percentiles, tag cardinality, structured logging in ECS format, log levels at run time, and tracing with the OpenTelemetry starter. Every output comes from a real run.',
    'summary': 'Typed settings, profiles and secrets, health and probes, metrics with Micrometer, structured logs and tracing with OpenTelemetry, with a lab, assignments and solutions.',
    'keywords': ['@ConfigurationProperties', 'Spring profiles', 'Spring Boot Actuator', 'liveness readiness', 'Micrometer', 'Prometheus', 'OpenTelemetry', 'tracing', 'structured logging', 'p99', 'cardinality', 'observability'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
