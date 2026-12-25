# Chapter 34: REST controllers in Spring Boot 4.2. The reception desk picture, the request path through Tomcat, the
# filters and the DispatcherServlet, mappings and arguments, records as request and response bodies with Jackson 3,
# status codes and ResponseEntity, the errors Spring answers before your method runs, Framework 7 API versioning,
# OpenAPI with springdoc, and virtual threads. The animations jdispatch and jversion are in assets/springviz.js,
# jvthreads in assets/javaviz.js. Every request on the page was really sent to a running app.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, SPRINGDOC, spread

P = 'src/main/java/com/example/menu/'
POM = pom('menu', ['spring-boot-starter-webmvc'])
MAIN = app_main('com.example.menu', 'MenuApplication')

DISH = '''package com.example.menu;

public record Dish(long id, String name, int price, boolean veg) {}
'''
NEWDISH = '''package com.example.menu;

public record NewDish(String name, int price, boolean veg) {}
'''
CTRL = '''package com.example.menu;

import java.net.URI;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.support.ServletUriComponentsBuilder;

@RestController
@RequestMapping("/dishes")
public class DishController {

    private final Map<Long, Dish> dishes = new ConcurrentHashMap<>();
    private final AtomicLong nextId = new AtomicLong();

    public DishController() {
        add(new NewDish("Masala dosa", 120, true));
        add(new NewDish("Idli", 60, true));
        add(new NewDish("Chicken biryani", 260, false));
    }

    @GetMapping
    public List<Dish> list(@RequestParam(required = false) Boolean veg,
                           @RequestParam(defaultValue = "100000") int maxPrice) {
        return dishes.values().stream()
                .filter(d -> veg == null || d.veg() == veg)
                .filter(d -> d.price() <= maxPrice)
                .sorted(Comparator.comparingLong(Dish::id))
                .toList();
    }

    @GetMapping("/{id}")
    public Dish byId(@PathVariable long id) {
        Dish d = dishes.get(id);
        if (d == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "no dish " + id);
        }
        return d;
    }

    @PostMapping
    public ResponseEntity<Dish> create(@RequestBody NewDish body) {
        Dish d = add(body);
        URI where = ServletUriComponentsBuilder.fromCurrentRequest().path("/{id}").buildAndExpand(d.id()).toUri();
        return ResponseEntity.created(where).body(d);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable long id) {
        return dishes.remove(id) != null ? ResponseEntity.noContent().build() : ResponseEntity.notFound().build();
    }

    private Dish add(NewDish n) {
        long id = nextId.incrementAndGet();
        Dish d = new Dish(id, n.name(), n.price(), n.veg());
        dishes.put(id, d);
        return d;
    }
}
'''
YAML = '''spring:
  application:
    name: menu
'''
FILES = {'pom.xml': POM, P + 'MenuApplication.java': MAIN, P + 'Dish.java': DISH, P + 'NewDish.java': NEWDISH, P + 'DishController.java': CTRL,
         'src/main/resources/application.yaml': YAML}
QUIET = r'^(?!.*)'   # show no log lines

ORDER = '''package com.example.menu;

import com.fasterxml.jackson.annotation.JsonIgnore;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.time.LocalDateTime;
import java.util.List;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record Order(
        String id,
        @JsonProperty("table_no") int table,
        List<String> items,
        LocalDateTime placedAt,
        String note,
        @JsonIgnore String cardNumber) {}
'''
ORDERS = '''package com.example.menu;

import java.time.LocalDateTime;
import java.util.List;
import org.springframework.web.bind.annotation.*;

@RestController
public class OrderController {

    @GetMapping("/orders/sample")
    public Order sample() {
        return new Order("A-17", 4, List.of("Idli", "Filter coffee"),
                LocalDateTime.of(2026, 12, 25, 9, 30), null, "4111-1111-1111-1111");
    }

    @PostMapping("/orders/echo")
    public String echo(@RequestBody Order order) {
        return "table " + order.table() + ", " + order.items().size() + " items, placed " + order.placedAt();
    }
}
'''

V_CTRL = '''package com.example.menu;

import java.util.List;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/specials")
public class SpecialsController {

    record SpecialV1(String name, int price) {}
    record SpecialV2(String name, int price, boolean veg, List<String> allergens) {}

    @GetMapping(version = "1.0")
    public List<SpecialV1> v1() {
        return List.of(new SpecialV1("Rava dosa", 130));
    }

    @GetMapping(version = "1.1+")
    public List<SpecialV2> v2() {
        return List.of(new SpecialV2("Rava dosa", 130, true, List.of("gluten")));
    }
}
'''
V_YAML = '''spring:
  application:
    name: menu
  mvc:
    apiversion:
      use:
        header: API-Version
      supported: 1.0, 1.1, 1.2
      default: 1.0
'''
DOC_POM = pom('menu', ['spring-boot-starter-webmvc', SPRINGDOC])


DOOR = '''package com.example.menu;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

@Component
public class DoorFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(DoorFilter.class);

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        log.info("in:  {} {}", request.getMethod(), request.getRequestURI());
        chain.doFilter(request, response);
        log.info("out: status {}", response.getStatus());
    }
}
'''

SLOW = '''package com.example.menu;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class SlowController {

    @GetMapping("/slow")
    public String slow() throws InterruptedException {
        Thread.sleep(500);                 // as if we waited for a database
        return "done";
    }

    @GetMapping("/thread")
    public String thread() {
        Thread t = Thread.currentThread();
        return "name=" + t.getName() + " virtual=" + t.isVirtual();
    }
}
'''

PATHY = '''spring:
  application:
    name: menu
  mvc:
    apiversion:
      use:
        path-segment: 0
'''

PC = '''package com.example.menu;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ByPathController {

    @GetMapping(path = "/{version}/specials", version = "1.0")
    public String v1() { return "specials, version 1"; }

    @GetMapping(path = "/{version}/specials", version = "2.0+")
    public String v2() { return "specials, version 2"; }
}
'''

PUT = CTRL.replace('''    @DeleteMapping("/{id}")''','''    @PutMapping("/{id}")
    public Dish replace(@PathVariable long id, @RequestBody NewDish body) {
        Dish d = new Dish(id, body.name(), body.price(), body.veg());
        if (dishes.replace(id, d) == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "no dish " + id);
        }
        return d;
    }

    @DeleteMapping("/{id}")''')
BURST = "s=$(date +%s%N); curl -s -Z --parallel-immediate --parallel-max 40 -o /dev/null 'localhost:8080/slow?guest=[1-40]'; e=$(date +%s%N); echo \"40 requests took $(( (e - s) / 1000000 )) ms\""
J = '-H "Content-Type: application/json"'
PONGAL = f'''-X POST localhost:8080/dishes {J} -d '{{"name":"Pongal","price":90,"veg":true}}\''''
IDLI = f'''{J} -d '{{"name":"Idli","price":70,"veg":true}}\''''

CODES = {
    'crud': boot(FILES, [
        mvn(), start(keep=r'Started'),
        curl('-s localhost:8080/dishes'),
        curl("-s 'localhost:8080/dishes?veg=true&maxPrice=100'"),
        curl('-s localhost:8080/dishes/2'),
        curl('-I localhost:8080/dishes/2'),
        stop(keep=QUIET),
    ], 'A small menu API: list, filter and read', keep=[P + 'Dish.java', P + 'NewDish.java', P + 'DishController.java'],
        notes={P + 'Dish.java': [('public record Dish', 'A record: a name, components and nothing else. Jackson writes one JSON key per component, in this order.')],
               P + 'NewDish.java': [('public record NewDish', 'What a client sends to create a dish. It has no id, because the server chooses the id.')],
               P + 'DishController.java': [
                   ('@RequestMapping("/dishes")', 'Every mapping in this class starts with /dishes.'),
                   ('ConcurrentHashMap', 'The controller is a singleton used by many request threads at once, so the map must be safe for threads. Chapter 5 replaces it with a database.'),
                   ('@GetMapping', 'GET /dishes, with no extra path.'),
                   ('@RequestParam(required = false) Boolean veg', 'A query parameter such as ?veg=true. Boolean, not boolean, so that missing means null.'),
                   ('@RequestParam(defaultValue = "100000") int maxPrice', 'A default makes the parameter optional. Spring turns the text into an int.'),
                   ('@GetMapping("/{id}")', 'GET /dishes/2. The id part of the path is a path variable.'),
                   ('throw new ResponseStatusException', 'The simple way to answer with an error status from inside a method. Chapter 4 shows a cleaner way for many errors.'),
                   ('@PostMapping', 'POST /dishes creates a new dish.'),
                   ('@RequestBody NewDish body', 'Jackson reads the JSON body into a NewDish record through its constructor.'),
                   ('ResponseEntity.created(where)', '201 Created plus a Location header that says where the new dish lives. ResponseEntity sets status, headers and body together.'),
                   ('ResponseEntity.noContent()', '204 No Content: the delete worked and there is nothing to send back.')]}),
    'errors': boot(FILES, [
        mvn(), start(keep=r'Started'),
        curl('-i localhost:8080/dishes/99'),
        curl('-s localhost:8080/dishes/abc'),
        curl('-i -X PUT localhost:8080/dishes', keep=r'^(HTTP|Allow)'),
        curl('-s -X POST localhost:8080/dishes -H "Content-Type: application/json" -d \'{"name":"Vada", "price":}\''),
        curl('-i -X POST localhost:8080/dishes -H "Content-Type: text/plain" -d hello', keep=r'^(HTTP|Accept:|\{)'),
        curl('-i localhost:8080/dishes/2 -H "Accept: application/xml"', keep=r'^(HTTP|\{)'),
        log(keep=r'WARN'),
        stop(keep=QUIET),
    ], 'The answers Spring gives before your method runs', keep=[]),
    'jackson': boot({**FILES, P + 'Order.java': ORDER, P + 'OrderController.java': ORDERS}, [
        mvn(), start(keep=r'Started'),
        curl('-s localhost:8080/orders/sample', json=True),
        curl('-s -X POST localhost:8080/orders/echo -H "Content-Type: application/json" -d \'{"id":"B-2","table_no":7,"items":["Vada"],"placedAt":"2026-12-25T13:05:00","extra":"ignored?"}\''),
        stop(keep=QUIET),
    ], 'Records and Jackson 3: names, dates, nulls and secrets', keep=[P + 'Order.java', P + 'OrderController.java'],
        notes={P + 'Order.java': [
            ('import com.fasterxml.jackson.annotation.JsonIgnore', 'Jackson 3 lives in tools.jackson, but its annotations kept the old com.fasterxml.jackson.annotation package, so most code keeps compiling.'),
            ('@JsonInclude(JsonInclude.Include.NON_NULL)', 'Leave out components that are null, here the empty note.'),
            ('@JsonProperty("table_no")', 'The JSON name differs from the Java name. Works for reading and writing.'),
            ('LocalDateTime placedAt', 'Jackson 3 handles java.time on its own and writes ISO 8601 text, not a number.'),
            ('@JsonIgnore String cardNumber', 'Never sent out. Use a separate response record for real secrets, so nothing can leak by accident.')]}),
    'version': boot({**FILES, P + 'SpecialsController.java': V_CTRL, 'src/main/resources/application.yaml': V_YAML}, [
        mvn(), start(keep=r'Started'),
        curl('-s localhost:8080/specials -H "API-Version: 1.0"'),
        curl('-s localhost:8080/specials -H "API-Version: 1.1"'),
        curl('-s localhost:8080/specials -H "API-Version: 1.2"'),
        curl('-s localhost:8080/specials'),
        curl('-s localhost:8080/specials -H "API-Version: 2.0"'),
        stop(keep=QUIET),
    ], 'API versioning, built into Spring Framework 7', keep=[P + 'SpecialsController.java', 'src/main/resources/application.yaml'],
        notes={P + 'SpecialsController.java': [
            ('@GetMapping(version = "1.0")', 'This method answers only requests for version 1.0.'),
            ('@GetMapping(version = "1.1+")', 'The plus means 1.1 and every newer supported version, until a newer method takes over. Old clients keep working while new ones get more.')],
               'src/main/resources/application.yaml': [
            ('header: API-Version', 'Read the version from the API-Version request header. Path segment, query parameter and media type parameter are the other choices.'),
            ('supported: 1.0, 1.1, 1.2', 'Versions the server accepts. Anything else is refused with 400.'),
            ('default: 1.0', 'Used when the client sends no version at all.')]}),
    'openapi': boot({**FILES, 'pom.xml': DOC_POM}, [
        mvn(), start(keep=r'Started'),
        shell("curl -s localhost:8080/v3/api-docs | jq -c '{openapi, paths: (.paths | keys), get_one: .paths[\"/dishes/{id}\"].get.parameters, dish: .components.schemas.Dish}'",
              shown="curl -s localhost:8080/v3/api-docs | jq -c '{openapi, paths: (.paths | keys), get_one: .paths[\"/dishes/{id}\"].get.parameters, dish: .components.schemas.Dish}'"),
        stop(keep=QUIET),
    ], 'OpenAPI from the code with springdoc', keep=['pom.xml'],
        notes={'pom.xml': [('springdoc-openapi-starter-webmvc-api', 'springdoc reads your controllers and records at start up and serves an OpenAPI 3.1 description at /v3/api-docs. Version 3.3.1 supports Boot 4. The -ui starter adds Swagger UI pages too.')]}),
    'trace': boot({**FILES, P + 'DoorFilter.java': DOOR}, [
        mvn(), start('--logging.level.org.springframework.web=debug', keep='Started'),
        curl('-s localhost:8080/dishes/2'), log(keep=r'^(?!.*(Initializing|Detected|enableLogging|Completed initialization))'), curl('-s localhost:8080/drinks'), log(), stop(keep=QUIET),
    ], 'Two requests, seen from inside', keep=[P + 'DoorFilter.java'], notes={P + 'DoorFilter.java': [
        ('@Component', 'Boot finds every filter that is a bean and puts it in front of the DispatcherServlet.'),
        ('OncePerRequestFilter', 'A base class from Spring that makes sure the code runs once for each request.'),
        ('chain.doFilter(request, response)', 'Let the visitor pass. Everything else, up to the finished answer, happens inside this call. Without it nobody gets in.'),
        ('log.info("out:', 'We are on the way out, and the status is known.')]}),
    'twice': boot(FILES, [
        mvn(), start(keep='Started'),
        curl('-i ' + PONGAL, keep=r'^(HTTP|Location|\{)'), curl('-i ' + PONGAL, keep=r'^(HTTP|Location|\{)'),
        curl('-i -X DELETE localhost:8080/dishes/4', keep='^HTTP'), curl('-i -X DELETE localhost:8080/dishes/4', keep='^HTTP'),
        curl('-s localhost:8080/dishes'), stop(keep=QUIET),
    ], 'The same creation twice, the same removal twice', keep=[]),
    'typo': boot(FILES, [
        mvn(), start(keep='Started'),
        curl(f'''-i -X POST localhost:8080/dishes {J} -d '{{"nmae":"Vada","price":40,"veg":true}}\'''', keep=r'^(HTTP|\{)'),
        curl(f'''-i -X POST localhost:8080/dishes {J} -d '{{"nmae":"Vada"}}\'''', keep=r'^(HTTP|\{)'),
        log(keep='WARN'), stop(keep=QUIET),
    ], 'One wrong letter in a key', keep=[]),
    'msg': boot(FILES, [
        mvn(), start('--spring.web.error.include-message=always', keep='Started'), curl('-s localhost:8080/dishes/99'), stop(keep=QUIET),
        start('--spring.mvc.problemdetails.enabled=true', keep='Started'), curl('-i localhost:8080/dishes/99', keep=r'^(HTTP|Content-Type|\{)'), stop(keep=QUIET),
    ], 'Two settings that tell the client more', keep=[]),
    'wrong': boot(FILES, [
        mvn(), start(keep='Started'),
        curl("-i 'localhost:8080/dishes?maxPrice=cheap'", keep=r'^(HTTP|\{)'), curl('-i localhost:8080/dishes/', keep=r'^(HTTP|\{)'),
        curl('-s -i -X OPTIONS localhost:8080/dishes/2', keep='HTTP|Allow'), stop(keep=QUIET),
    ], 'A word for a number, and one stroke too many', keep=[]),
    'nover': boot({**FILES, P + 'SpecialsController.java': V_CTRL, 'src/main/resources/application.yaml': V_YAML.replace('      default: 1.0\n', '')}, [
        mvn(), start(keep='Started'), curl('-i localhost:8080/specials', keep=r'^(HTTP|\{)'), curl('-i localhost:8080/dishes/2', keep=r'^(HTTP|\{)'), stop(keep=QUIET),
    ], 'The same service without a default version', keep=['src/main/resources/application.yaml']),
    'burst': boot({**FILES, P + 'SlowController.java': SLOW}, [
        mvn(), start('--server.tomcat.threads.max=10', keep='Started'), curl('-s localhost:8080/thread'), shell(BURST), stop(keep=QUIET),
        start('--server.tomcat.threads.max=10 --spring.threads.virtual.enabled=true', keep='Started'), curl('-s localhost:8080/thread'), shell(BURST), stop(keep=QUIET),
    ], '40 requests at once, with both kinds of threads', keep=[P + 'SlowController.java'], notes={P + 'SlowController.java': [
        ('Thread.sleep(500)', 'The thread waits for half a second and computes nothing, like a thread that waits for a database.'),
        ('Thread.currentThread()', 'Which thread carries this request? We print its name and its kind.')]}),
    'sol-put': boot({**FILES, P + 'DishController.java': PUT}, [
        mvn(), start(keep='Started'), curl('-s -X PUT localhost:8080/dishes/2 ' + IDLI), curl('-s -X PUT localhost:8080/dishes/2 ' + IDLI),
        curl('-i -X PUT localhost:8080/dishes/42 ' + IDLI, keep='^HTTP'), curl('-s localhost:8080/dishes'), stop(keep=QUIET),
    ], 'Replace a dish with PUT', keep=[P + 'DishController.java']),
    'sol-path': boot({'pom.xml': POM, P + 'MenuApplication.java': MAIN, P + 'ByPathController.java': PC, 'src/main/resources/application.yaml': PATHY}, [
        mvn(), start(keep='Started'), curl('-s localhost:8080/1.0/specials'), curl('-s localhost:8080/v2/specials'), curl('-s localhost:8080/3/specials'), stop(keep=QUIET),
    ], 'The version as a piece of the path', keep=[P + 'ByPathController.java', 'src/main/resources/application.yaml']),
}

DG = {
    'where': {'t': 'Where does this value belong', 'w': 900, 'h': 260, 'mw': 540,
        'n': [['v', 20, 30, 150, 60, 'a value', {'c': 1, 'sub': 'which place?'}],
              ['q1', 200, 30, 200, 60, 'names one thing?', {'c': 2, 'sub': 'an id'}],
              ['q2', 430, 30, 200, 60, 'narrows a list?', {'c': 2, 'sub': 'a wish, optional'}],
              ['q3', 660, 30, 220, 60, 'about the message?', {'c': 2, 'sub': 'language, version'}],
              ['path', 200, 170, 200, 60, '@PathVariable', {'c': 4, 'sub': '/dishes/2'}],
              ['query', 430, 170, 200, 60, '@RequestParam', {'c': 4, 'sub': '?maxPrice=100'}],
              ['head', 660, 170, 220, 60, '@RequestHeader', {'c': 4, 'sub': 'Accept-Language'}],
              ['body', 20, 170, 150, 60, '@RequestBody', {'c': 3, 'sub': 'all other data'}]],
        'e': [['v', 'q1', {'id': 'a'}], ['q1', 'q2', {'id': 'b'}], ['q2', 'q3', {'id': 'c'}], ['q1', 'path', {'id': 'p'}], ['q2', 'query', {'id': 'q'}], ['q3', 'head', {'id': 'h'}], ['v', 'body', {'id': 'z'}]],
        'st': [[['v'], 'A client wants to tell you something. We ask three questions in this order.'],
               [['q1', 'a'], 'Does the value name one single thing, as the number 2 names the idli?'],
               [['path', 'p'], 'Yes. Then it is part of the address, and @PathVariable reads it.'],
               [['q2', 'b'], 'No. Does it narrow a list, and does the request make sense without it?'],
               [['query', 'q'], 'Yes. It goes behind the question mark, and @RequestParam reads it.'],
               [['q3', 'c'], 'No. Is it about the message, for example the language or the version?'],
               [['head', 'h'], 'Yes. It is a header, and @RequestHeader reads it.'],
               [['body', 'z'], 'Three times no. Then it is the data itself, such as a new dish, and belongs in the body.']]},
    'lost': {'t': 'The answer gets lost', 'w': 900, 'h': 260, 'mw': 540,
        'n': [['c', 20, 30, 200, 60, 'client', {'c': 1, 'sub': 'wants one Pongal'}],
              ['s', 640, 30, 240, 60, 'server', {'c': 2, 'sub': 'creates dish 4'}],
              ['x', 330, 170, 220, 60, 'the line breaks', {'c': 3, 'sub': '201 never arrives'}],
              ['s2', 640, 170, 240, 60, 'server, again', {'c': 4, 'sub': 'creates dish 5'}],
              ['c2', 20, 170, 200, 60, 'client', {'c': 1, 'sub': 'tries again'}]],
        'e': [['c', 's', {'id': 'a', 'l': 'POST'}], ['s', 'x', {'id': 'b'}], ['x', 'c2', {'id': 'd'}], ['c2', 's2', {'id': 'e', 'l': 'POST', 'bend': 60}]],
        'st': [[['c'], 'The client wants to add one dish.'],
               [['s', 'a'], 'The request arrives, and dish 4 exists from now on.'],
               [['x', 'b'], 'The server answers 201, but the connection breaks and the answer never arrives.'],
               [['c2', 'd'], 'The client has waited long enough. It cannot know whether the request or the answer was lost, so it sends the same text again.'],
               [['s2', 'e'], 'For the server this is a new wish. It creates dish 5, and now there are two.']]},
    'twotypes': {'t': 'One dish, three types', 'w': 900, 'h': 260, 'mw': 540,
        'n': [['in', 20, 30, 220, 66, 'NewDish', {'c': 1, 'sub': 'name, price, veg'}],
              ['mid', 340, 30, 230, 66, 'the inner dish', {'c': 2, 'sub': '+ id, purchasePrice'}],
              ['out', 660, 30, 220, 66, 'the outer Dish', {'c': 4, 'sub': 'id, name, price, veg'}],
              ['json1', 20, 170, 220, 60, 'JSON of the client', {'c': 1, 'sub': 'may contain anything'}],
              ['json2', 660, 170, 220, 60, 'JSON of the answer', {'c': 4, 'sub': 'only what is allowed'}]],
        'e': [['json1', 'in', {'id': 'a'}], ['in', 'mid', {'id': 'b'}], ['mid', 'out', {'id': 'c'}], ['out', 'json2', {'id': 'd'}]],
        'st': [[['json1'], 'A client sends a new dish and tries to set an id as well.'],
               [['in', 'a'], 'NewDish has no component for an id. The wish is dropped here.'],
               [['mid', 'b'], 'The service adds what only it may know: the number and the purchase price.'],
               [['out', 'c'], 'For the answer it copies four fields into the outer type. The purchase price stays behind.'],
               [['json2', 'd'], 'Jackson copies all that it finds, and it finds nothing secret.']]},
    'stamps': {'t': 'Which station holds which stamp', 'w': 900, 'h': 260, 'mw': 540,
        'n': [['path', 20, 30, 150, 60, 'path', {'c': 1, 'sub': 'known?'}],
              ['method', 200, 30, 150, 60, 'method', {'c': 1, 'sub': 'allowed here?'}],
              ['type', 380, 30, 160, 60, 'Content-Type', {'c': 2, 'sub': 'readable?'}],
              ['values', 570, 30, 150, 60, 'values', {'c': 2, 'sub': 'convertible?'}],
              ['code', 750, 30, 130, 60, 'your method', {'c': 4, 'sub': 'found?'}],
              ['s404', 20, 170, 150, 50, '404', {'c': 3}], ['s405', 200, 170, 150, 50, '405', {'c': 3}],
              ['s415', 380, 170, 160, 50, '415', {'c': 3}], ['s400', 570, 170, 150, 50, '400', {'c': 3}],
              ['own', 750, 170, 130, 50, '404, yours', {'c': 3}]],
        'e': [['path', 'method', {'id': 'a'}], ['method', 'type', {'id': 'b'}], ['type', 'values', {'id': 'c'}], ['values', 'code', {'id': 'd'}],
              ['path', 's404', {'id': 'e'}], ['method', 's405', {'id': 'f'}], ['type', 's415', {'id': 'g'}], ['values', 's400', {'id': 'h'}], ['code', 'own', {'id': 'i'}]],
        'st': [[['path', 's404', 'e'], 'The path comes first. If no mapping and no file has it, the stamp is 404.'],
               [['method', 's405', 'a', 'f'], 'The path is known. If it does not go together with this method, the stamp is 405.'],
               [['type', 's415', 'b', 'g'], 'If the body is of a type that no mapping can read, the stamp is 415.'],
               [['values', 's400', 'c', 'h'], 'The text must fit the types of Java. If abc should become a number or the JSON is broken, the stamp is 400.'],
               [['code', 'own', 'd', 'i'], 'Only now does your method run. If dish 99 does not exist, it is you who says 404.']]},
}

PARTS = [
    part('desk', '🏢', 'The path of a request, from the network to your method', '''
<p>You walk into a large office building with a question for one person. At the door a guard looks at you and lets you in. You go to the reception desk, and everybody goes to the same one. The receptionist asks what you want, looks into the house directory and finds the right person. She fills in a small form with the details that this person needs, makes the call, and when the answer comes back she writes it down in a language you understand. Then you leave through the same door, past the same guard. The person who answered never saw the door, the queue or the form.</p>
<p>A web request in a Spring application takes the same walk. The door is Tomcat, which speaks to the network. The guards are <b>filters</b>, small pieces of code that see each request on the way in and on the way out. The receptionist is a single object named <b>DispatcherServlet</b>. The house directory is the <b>handler mapping</b>, a table that says which method answers which request. The person with the answer is a method of your <b>controller</b>. Writing the answer in the right language is the job of a <b>message converter</b>, which here means Jackson and JSON. The picture fails in one point. A receptionist serves one visitor at a time, but the DispatcherServlet serves many at once, because each request comes with its own thread.</p>
<h3>What a request consists of</h3>
<p>A client, for example a browser, a phone app or curl, sends a text in a fixed form called HTTP. It has four parts. The <b>method</b> says what is wanted: GET reads, POST creates, PUT replaces, DELETE removes. The <b>path</b>, such as <code>/dishes/2</code>, says which thing is meant. <b>Headers</b> are lines with extra information, for example that the client would like JSON. The <b>body</b> carries data and is often empty. The answer has a <b>status</b>, a number such as 200 or 404, and again headers and a body. The chapter <a href="../system-design/sd-what-is-a-server.html">What happens when you open a link</a> follows such a request across the network. Here we begin where it arrives.</p>
<h3>Why there is one desk for everybody</h3>
<p>Before Spring MVC, each address of an application often had its own class, called a servlet. Each of them read numbers out of text, checked the method, built the answer and handled errors, all by itself. With 30 addresses the same twenty lines existed 30 times, each with small differences. So the common work moved to one place in front. This place receives everything, does what is the same for all, and calls a short method for the rest. The idea is known as a <b>front controller</b>, and the DispatcherServlet is Spring's.</p>
<h3>Send your own request through the building</h3>
<p>The animation is a small model of the menu service in this chapter. It knows the dishes 1 to 3. First let the request for <code>/dishes/2</code> run through. Then break it: ask for <code>/dishes/abc</code>, for <code>/drinks</code>, or send PUT. Watch at which station the walk ends, and whether your controller is ever reached.</p>
<div class="viz" data-viz="jdispatch"></div>
<p>The good request visited every station. The number 2 was a piece of text in the path, and the argument resolver made a <code>long</code> of it before your method was called. The broken ones stopped earlier, each at the station that could not do its part. No entry in the directory gave 404. An entry for the path but not for the method gave 405. A text that is not a number gave 400. Your method did not run in any of these cases, and you did not write any of the checks. That is the return on having one desk. Set Accept to XML as well, and the walk ends at the very last station, after your method.</p>
<h3>See it in the log of a real application</h3>
<p>You do not have to take the animation on trust. Spring writes down each station if you ask for it with <code>--logging.level.org.springframework.web=debug</code>. We also add a guard of our own, a filter that prints one line on the way in and one on the way out.</p>
[[trace]]
<p>Read the first log line by line. The very first request also makes the DispatcherServlet set itself up, and those lines are left out here. The filter says in. The DispatcherServlet reports GET with the path. The next line comes from the mapping and names the method it found, <code>DishController#byId(long)</code>. Then the converter decides on a format. The client gave <code>*/*</code>, which means anything will do, and the application can write JSON, so JSON it is. The line that begins with Writing shows the Java record just before it becomes text. After Completed 200 OK the filter says out. Each line carries the same thread name, <code>nio-8080-exec-1</code>, so it was one thread that walked the whole way.</p>
<p>The second request asks for something that does not exist, and here the log teaches something new. No controller fits, so the last entry of the directory is tried, which serves files such as pictures from a folder named <code>static</code>. There is no such file either, and only that leads to 404. Then a second walk begins, marked as ERROR dispatch. Tomcat sends the failed request once more to the address <code>/error</code>, where a small controller from Boot writes the JSON with status and path. This is where the error bodies in this chapter come from.</p>
<h3>Where to put your own work</h3>
<p>Things that concern each request, whoever answers it, belong into a filter: measuring time, giving the request a number, checking who is asking. Spring Security, in chapter 7, is a chain of filters. Do not put rules of your business there. A filter sees raw text, not dishes and orders, and it runs for pictures and errors too.</p>
<p>The price of the long walk is small. It is a handful of ordinary method calls, and compared with a database query you will not notice it. What does cost you is not knowing the stations. When an answer is wrong, ask first how far the request came. If your method was never called, a breakpoint in it will wait for ever, and the mistake sits in the path, the method, the headers or the body.</p>
<p>That is also the answer to a common belief, that a status such as 400 or 405 must come from your code. Most of them come from the desk.</p>
''', kw=['DispatcherServlet', 'front controller', 'Spring MVC request path', 'filter', 'OncePerRequestFilter', 'handler mapping', 'HTTP message converter', 'request processing', 'debug logging', '/error', 'BasicErrorController', 'servlet']),
    part('reading', '📖', 'Reading data: paths, parameters and what comes back', '''
<p>A library has two ways to get you to a book. If you know its number, you say it, and you get that one book or the message that it does not exist. If you do not know the number, you describe what you want: novels, in English, not older than ten years. Then you get a list, and it may be empty. Nobody finds an empty list strange, while a wrong number is a mistake.</p>
<p>Good web addresses follow the same two ways. <code>/dishes/2</code> names one thing. <code>/dishes?veg=true&amp;maxPrice=100</code> describes a wish. The part before the question mark says which collection or which thing, and the part after it, the <b>query</b>, narrows the choice. Something that can be named in this way is called a <b>resource</b>, and an interface built from resources and the methods of HTTP is what people mean by a <b>REST</b> interface. The library has one habit that we will not copy: it lends the original. A web service hands out a description of the dish, a copy made for this moment. What the client does with it changes nothing in our kitchen.</p>
<h3>Why the address should not contain the verb</h3>
<p>Without this habit, addresses grow like weeds: <code>/getDish?id=2</code>, <code>/showAllDishes</code>, <code>/deleteDishNow</code>. Each new wish needs a new name, and every client has to learn them by heart. If instead the address names the thing and the method says what to do with it, two addresses and four methods cover the whole menu. A stranger can guess the next one. There is a more serious reason too. Browsers, search engines and caches take GET at its word, that it only reads. They repeat it and fetch it in advance. If a GET deletes something, sooner or later a harmless program will do it for you.</p>
<h3>The controller</h3>
<p>Here is the menu service that the rest of this chapter uses. Two records describe the data. The controller keeps the dishes in a map in memory, so they are gone when the program ends. Chapter 5 replaces the map with a database. Look first at the two methods with <code>@GetMapping</code>, and at the way each parameter says where its value comes from.</p>
[[crud]]
<p>The class is marked <code>@RestController</code>, so the scan makes it a bean and what its methods return goes into the body of the answer. <code>@RequestMapping("/dishes")</code> on the class is a prefix for all of them. The first call reached <code>list</code> without any parameter. <code>veg</code> was then <code>null</code>, which the method reads as no wish, and <code>maxPrice</code> had its default of 100000, so nothing was left out and three dishes came back.</p>
<p>Trace the second call by hand. The query is <code>veg=true&amp;maxPrice=100</code>. Spring turns the text true into a <code>Boolean</code> and the text 100 into an <code>int</code>. The dosa is vegetarian but costs 120, so the second filter drops it. The idli is vegetarian and costs 60, so it stays. The biryani is not vegetarian and goes. One dish is left, and the answer is a list with one entry. It is a list also when it holds one dish or none, and that is important. A client that always gets a list needs no special case.</p>
<p>The third call named dish 2 and got an object in curly brackets, not a list. The fourth used <code>curl -I</code>, which sends the method HEAD. It asks for the headers only, for example to see whether something exists or how long it is. We wrote nothing for it. Spring answers HEAD from the GET method and leaves the body out.</p>
<h3>Choosing where a value belongs</h3>
<p>There are four places in a request that can carry a value, and beginners mix them up. The animation asks a value three questions, one after the other. Watch where each yes leads.</p>
<div class="viz" data-viz="flow" data-k="where"></div>
<p>The order of the questions matters. An id answers the first one with yes and never reaches the others, and only what is left at the end goes into the body. Now the same choice in words. If the value says which thing is meant, it belongs in the path, and you read it with <code>@PathVariable</code>. If leaving it out still makes sense, it belongs in the query, and you read it with <code>@RequestParam</code>. If it is about the message and not about the dish, such as the language or who is asking, it belongs in a header and is read with <code>@RequestHeader</code>. A larger piece of data goes into the body, as the next part shows. Never put a password or a token into the path or the query. Addresses are written into logs along the whole way.</p>
<div class="tw"><table class="jt"><tr><th>Where</th><th>In the request</th><th>In your method</th></tr>
<tr><td>Path</td><td><code>/dishes/2</code></td><td><code>@PathVariable long id</code></td></tr>
<tr><td>Query</td><td><code>?maxPrice=100</code></td><td><code>@RequestParam(defaultValue = "100000") int maxPrice</code></td></tr>
<tr><td>Header</td><td><code>Accept-Language: hi</code></td><td><code>@RequestHeader("Accept-Language") String language</code></td></tr>
<tr><td>Body</td><td><code>{"name":"Vada", ...}</code></td><td><code>@RequestBody NewDish body</code></td></tr></table></div>
<h3>Under the surface</h3>
<p>At the start Spring reads all these annotations once and builds a table of mappings. A request does not search through your classes, it looks into the table. When two patterns fit the same path, the more precise one wins, so a mapping for <code>/dishes/today</code> beats <code>/dishes/{id}</code>. If two methods claim exactly the same requests, the program does not start, for the same reason that two gateways did not work in the last chapter. A parameter gets its name from the name of the Java variable. That works because the Boot parent tells the compiler to keep those names.</p>
<h3>Where it hurts in production</h3>
<p>The method <code>list</code> has a flaw that a small example hides. It returns everything. With three dishes that is fine. With 200,000 orders of 300 bytes each, one answer has 60 MB, and a single curious client can bring the service down. Every list that can grow needs an upper limit: a parameter for the size, a maximum that the server enforces, and a way to ask for the next page. Chapter 5 adds this together with the database.</p>
<p>The second surprise is a small stroke. <code>/dishes</code> and <code>/dishes/</code> are two different addresses. Old Spring versions treated them as the same, and many clients relied on it. Spring Framework 7 <a href="https://github.com/spring-projects/spring-framework/wiki/Spring-Framework-7.0-Release-Notes">removed the option</a>. The part on mistakes shows the result, a 404 that looks like a mystery until you notice the last character.</p>
''', kw=['REST', 'resource', '@RestController', '@RequestMapping', '@GetMapping', '@PathVariable', '@RequestParam', '@RequestHeader', 'defaultValue', 'query parameter', 'HEAD', 'filter a list', 'pagination', 'trailing slash', 'URL design']),
    part('writing', '✍️', 'Changing data: POST, PUT, DELETE and honest answers', '''
<p>You order by phone and the line breaks just after you have said two dosas. Did they hear it? If you call again and repeat the order, you may get four. Now take a different call. You ask the restaurant to cancel your table for tonight, and again the line breaks. You can repeat this one without a worry. If the table is cancelled already, a second cancellation changes nothing.</p>
<p>In a network this happens every day, only without a voice that you could ask. The client sends a request, no answer comes, and it cannot know whether the request was lost or the answer was. So the most useful question about any change is whether it may be repeated. A request that has the same effect whether it arrives once or five times is called <b>idempotent</b>. The word is ugly and the idea is simple: cancelling is idempotent, ordering is not. On the phone, though, a person might notice the double order. A server does not, unless you teach it.</p>
<p>The animation shows the worst case for a client. Watch at which moment the dish exists, and what the client knows at that moment.</p>
<div class="viz" data-viz="flow" data-k="lost"></div>
<p>The work was done and only the news of it was lost. From the side of the client this looks exactly like a request that never arrived. No program can tell the two apart from the outside, so the cure cannot be to look more carefully. It must be a request that may safely come twice.</p>
<h3>What each method promises</h3>
<p>The rules of HTTP give each method a meaning, and programs between client and server rely on it. GET reads and changes nothing. PUT says that the thing at this address should look exactly like this. Sent twice, it looks the same as after the first time. DELETE says that the thing should be gone, and gone twice is still gone. POST says here is something new, do what you do with it. It promises nothing about repetition. That is why your browser warns you before it sends a form a second time, and why a client may repeat a PUT on its own but not a POST.</p>
<h3>Create and remove a dish, each twice</h3>
<p>The controller is the one from the part before. Look again at its <code>create</code> method. The parameter is marked <code>@RequestBody</code>, so Jackson reads the JSON of the client and builds a NewDish. This type has no id, because the server chooses the number. The method returns a <b>ResponseEntity</b>, an object that holds status, headers and body together, for the cases in which a plain return value is not enough. Now we send the same creation twice, then the same removal twice. Predict the status codes and the ids.</p>
[[twice]]
<p>The first POST was answered with 201, which means created. The header <code>Location</code> tells the client where its new dish lives, so that it does not have to guess the address. The dish got the number 4. The second POST was exactly the same text, and it made a second dish with the number 5. The server did what it was told. From its point of view these are two wishes. If that had been a payment, the customer would have paid twice.</p>
<p>The first DELETE was answered with 204, which means done, and there is nothing to send back. The second got 404, since there is no dish 4 any more. People often conclude from this that DELETE is not idempotent. But the word is about the effect on the server and not about the answer. After one call dish 4 is gone, and after two it is still gone. The last line shows the final state: the three first dishes and Pongal number 5.</p>
<h3>Saying what happened with a number</h3>
<p>The status is the part of the answer that programs read first. Its first digit is a rough verdict. 2 means it worked. 4 means that the request was at fault, and repeating it unchanged will not help. 5 means that the server failed, and the same request may work later. This digit is what monitoring systems count and what clients use to decide whether to try again. An answer with status 200 and the text error in its body therefore misleads everyone except a human reader.</p>
<div class="tw"><table class="jt"><tr><th>Status</th><th>Meaning</th><th>In our service</th></tr>
<tr><td>200</td><td>it worked, the result is in the body</td><td>GET, PUT</td></tr>
<tr><td>201 with Location</td><td>something new exists at that address</td><td>POST</td></tr>
<tr><td>204</td><td>it worked, nothing to send back</td><td>DELETE</td></tr>
<tr><td>400</td><td>the request cannot be understood</td><td>broken JSON, abc in place of a number</td></tr>
<tr><td>404</td><td>there is nothing at this address</td><td>dish 99</td></tr>
<tr><td>409</td><td>it clashes with the present state</td><td>two people change the same dish</td></tr>
<tr><td>500</td><td>the server made a mistake</td><td>an exception that nobody handled</td></tr></table></div>
<p>To choose, first ask who has to change something so that the next attempt works. If it is the client, the answer begins with 4. Then take the most precise number you can defend, and do not argue about it for an hour. A wrong first digit does harm. The choice between 400 and 422 hardly ever does.</p>
<h3>PUT for a change, and its trap</h3>
<p>To change a price we would add a method with <code>@PutMapping("/{id}")</code>, and an assignment at the end asks you to write it. PUT means replace, the whole dish and not a part of it. If a client sends only the new price and forgets the name, the name is lost or the request is refused. For changing a single field there is PATCH, but then you must define what a missing field means and what null means. Many teams stay with PUT for this reason.</p>
<h3>When a repeated POST must be safe</h3>
<p>Orders and payments have to be created with POST, and lines do break. The usual cure is that the client invents a number for its attempt and sends it in a header, often called an idempotency key. The server remembers the numbers that it has seen, together with its answers. If the same number comes again, it returns the old answer and creates nothing. The memory has to live in the database and not in a field of the controller, because otherwise it is lost at a restart and is not shared by several copies of the service.</p>
<p>A word about the map in our example. The controller is a singleton, so all threads share it. That is why it uses <code>ConcurrentHashMap</code> and <code>AtomicLong</code>, classes made for sharing, and not HashMap and a plain number. With the plain versions two guests who add a dish at the same moment could get the same id.</p>
''', kw=['@PostMapping', '@PutMapping', '@DeleteMapping', '@RequestBody', 'ResponseEntity', 'HTTP status codes', '201 Created', 'Location header', '204 No Content', 'idempotent', 'idempotency key', 'PUT or PATCH', 'safe methods', 'retry']),
    part('json', '🔄', 'Records and JSON: what goes out, and what may come in', '''
<p>A hotel in a foreign country prints a registration form. Inside the hotel every department has its own notes about a guest: the kitchen writes allergies, the cashier the number of the credit card, the night porter a remark that nobody else should read. The form at the desk is something else. It shows only what the guest must fill in, in words the guest understands. When the kitchen changes its notes, the form stays the same.</p>
<p>The JSON of your service is this form, and your Java classes are the notes. Jackson is the clerk who copies between the two. When Java objects become JSON we speak of <b>serialization</b>, the way back is <b>deserialization</b>. Unlike a human clerk, Jackson copies everything it finds. It has no sense for what is private. If you hand it the full notes, the full notes go out.</p>
<h3>How a record becomes text</h3>
<p>A <b>record</b> is a short form of a Java class that only holds data. Its components are written in the first line. Jackson takes each component, uses its name as the key and its value as the value. For text it adds quotation marks and takes care of special characters. Numbers and true or false stay as they are. A list becomes square brackets, and a record inside a record becomes an object inside an object. On the way in it does the reverse: it looks for a key for each component, converts the value to the type of the component and calls the constructor.</p>
<p>That would be all, if the names and wishes of both worlds were always equal. They are not. The client may want <code>table_no</code> where Java says <code>table</code>. An empty note should not appear at all. A card number must never leave. For such cases there are annotations on the component. The next program has one of each.</p>
[[jackson]]
<p>Compare the Java call with the first answer. The id and the items are unchanged. The table appears as <code>table_no</code>. The time was a <code>LocalDateTime</code> and came out as <code>2026-12-25T09:30:00</code>, a text in the international ISO format. The note was null and is missing, because of <code>NON_NULL</code>. The card number was a real value in the object and is missing too, because of <code>@JsonIgnore</code>.</p>
<p>Then an order travelled in the other direction. <code>table_no</code> found its way into <code>table</code>, and the text with the date became a real <code>LocalDateTime</code>. The client also sent a key named <code>extra</code>, which no component matches. There was no error. It was simply ignored.</p>
<h3>When ignoring is kind, and when it is dangerous</h3>
<p>Ignoring unknown keys is a deliberate kindness. A newer client may send a field that your older service does not know yet, and the request still works. The same kindness hides typing errors. We send two bodies to our menu service. In both, somebody wrote <code>nmae</code> instead of <code>name</code>. In the second the price and veg are missing as well.</p>
[[typo]]
<p>The first request was accepted with 201, and now the menu has a dish whose name is <code>null</code>. For Jackson the body had one unknown key and one missing key, and neither is a reason to complain. The second request was refused with 400, and the log gives the reason. The price is an <code>int</code>. A plain number in Java cannot be null, and Jackson 3 refuses to invent a zero. So a missing primitive is noticed and a missing object is not. You must not rely on this accident. Chapter 4 puts explicit rules on the record, such as that the name must not be blank, and that is the real cure.</p>
<h3>Jackson 3, and what changed</h3>
<p>Boot 4 uses Jackson 3. Three differences to older tutorials matter. The packages now begin with <code>tools.jackson</code>, except for the annotations, which stayed in <code>com.fasterxml.jackson.annotation</code>. The central class is <code>JsonMapper</code>, which cannot be changed once it is built, so it can be shared between threads without fear. And two defaults moved: dates are written as ISO text and no longer as numbers, and the properties of ordinary classes are sorted by the alphabet. The <a href="https://spring.io/blog/2025/10/07/introducing-jackson-3-support-in-spring/">Spring blog</a> describes this. In our records the order of the components was kept, as you can see in the output. In any case a client must never rely on the order of keys, because JSON gives no meaning to it.</p>
<h3>Separate types for the inside and the outside</h3>
<p>Our service has <code>NewDish</code> for what comes in and <code>Dish</code> for what goes out. For a small example this looks like too much. Think of what happens with a single class for everything. A client could send an id and choose the number of its dish. Next month a colleague adds a field <code>purchasePrice</code> to Dish, for the cashier. On the same day your customers can read what you pay for a dosa, and nobody has changed the controller. A separate record for the answer turns this around. A new field stays inside until somebody adds it to the outside on purpose. Such a type is often called a <b>DTO</b>, a data transfer object.</p>
<p>Follow a dish through the service with two outside types. Watch at which step the secret field exists, and at which it is gone.</p>
<div class="viz" data-viz="flow" data-k="twotypes"></div>
<p>The purchase price was there in the middle and nowhere else. No annotation removed it at the door. The outer type simply has no place for it, so it cannot get out by accident.</p>
<p>So prefer a record for each direction, and use <code>@JsonIgnore</code> only for small matters. It protects one field in one class, and the next secret needs somebody to remember it again. The price is a few lines that copy from one type to the other. That is cheap for a border you can see.</p>
<p>One last trap concerns money and large numbers. JavaScript, which reads most JSON in the world, stores every number in a form that is exact only up to 2<sup>53</sup> − 1, which is 9,007,199,254,740,991. A Java <code>long</code> can be larger, and then the browser shows a slightly different number. Send long ids as text. And send amounts of money as whole paise or cents, or as text, never as a <code>double</code>.</p>
<p>It is a mistake to think of JSON as a picture of your classes. It is a contract with people you may never meet. Classes can change on any afternoon, the contract cannot.</p>
''', kw=['Jackson 3', 'JSON', 'records as JSON', 'serialization', 'deserialization', '@JsonProperty', '@JsonIgnore', '@JsonInclude', 'JsonMapper', 'tools.jackson', 'unknown properties', 'FAIL_ON_NULL_FOR_PRIMITIVES', 'DTO', 'LocalDateTime as JSON', 'long ids in JavaScript']),
    part('errors', '🚧', 'When the request is wrong: answers before your method runs', '''
<p>At a post office you hand over a parcel. Without an address the clerk pushes it back at once. If the address is in a script he cannot read, he pushes it back as well, for another reason. If the parcel is fine but the person does not live there, it travels to the house and returns days later. For you it is always a parcel that did not arrive. For the clerk these are three different things, and the stamp on the parcel says which.</p>
<p>The status codes from 400 to 499 are these stamps. Each belongs to one station on the path from the first part of this chapter. Whoever knows the stamps knows where the parcel turned back. In one respect the post office is better than most services. The stamp there often tells you what to do next. By default Spring only tells the client the number, for a reason we will come to.</p>
<p>Before the real run, walk past the stations once and note the stamp that each one holds.</p>
<div class="viz" data-viz="flow" data-k="stamps"></div>
<p>The numbers follow the order of the walk, and so a request gets only the first stamp that applies. A PUT with broken JSON to an unknown address is answered with 404, and nobody looks at the JSON. When you repair one mistake, another status may therefore appear. That is progress and not a new fault.</p>
<h3>Send six wrong requests</h3>
<p>The service is the same as before, and nothing in it handles errors, except for the line that answers 404 for an unknown dish. Go through the requests and name the station at which each one fails before you look at the answer.</p>
[[errors]]
<p>Take them in turn. <b>/dishes/99</b> is a correct request. It reached the method, the method found nothing and threw an exception with the status 404. This is the only one of the six where our own code decided. <b>/dishes/abc</b> found the method, but abc cannot become a <code>long</code>, so the answer is 400 and the method did not run. <b>PUT on /dishes</b> found the path, but only with other methods. 405 says so, and the header <code>Allow</code> lists what would be possible, here GET and POST.</p>
<p>The fourth body is <b>broken JSON</b>, because there is no value after price. Jackson could not read it, which gives 400. The fifth request says that its body is <b>plain text</b>. The converter for JSON does not even try to read it. 415 means unsupported media type, and the header <code>Accept</code> names what the service understands. The sixth is the mirror image. The request is fine, but the client accepts only <b>XML as an answer</b>, and we cannot write that. This is 406, not acceptable. Its body is empty, since an error text in JSON would be just as unacceptable to this client.</p>
<p>The 406 has a trap that the others do not have. The format is chosen when the answer is written, and by then your method has run. We sent a POST with <code>Accept: application/xml</code> to the same service. The client got 406, and the new dish was in the menu all the same. A client that sees an error and tries again would create a second one.</p>
<p>415 and 406 are easily confused. The header <code>Content-Type</code> speaks about the body that travels with the message. The header <code>Accept</code> speaks about the answer that is wanted. 415 complains about the first, 406 about the second. In practice 415 nearly always means that somebody forgot <code>-H "Content-Type: application/json"</code> in curl.</p>
<h3>Why the client learns so little and the log so much</h3>
<p>Compare the answers with the log lines at the end of the run. There is no line for dish 99, the one answer that our own code chose. The log says exactly what was wrong: which parameter, which text, which character. The client got a number and a title. This is intended. Error texts from the inside may contain names of classes, pieces of queries or data of other people, and an attacker who may send anything can collect them. So the safe default is to say little.</p>
<p>For a friendly client that is too little, and you can open the door a bit. The next run starts the same jar twice, each time with another setting, and asks for dish 99.</p>
[[msg]]
<p>With the first setting the body has a new field <code>message</code> with the text no dish 99, which stands in our exception. With the second the answer has a different shape and even a different content type, <code>application/problem+json</code>. This is <b>ProblemDetail</b>, a standard form for errors that was fixed in RFC 9457, so that clients do not have to learn a new shape for each service. Chapter 4 builds on it and adds the list of fields that were wrong. The first setting is a blunt tool, for it applies to every exception with a message, also to those whose text you did not write.</p>
<h3>Small causes with a large effect</h3>
<p>Two more requests that cost people time. One asks for a price that is not a number, the other has a stroke too many at the end.</p>
[[wrong]]
<p>The first is the same mistake as abc, only in the query. The second is a 404 although the address looks right, since <code>/dishes/</code> with the stroke is another path. The last request used the method OPTIONS, which asks what is possible at an address. Spring answers it from its table of mappings, and you wrote nothing for it.</p>
<p>When you search for the cause of a 4xx, go through the stations in order. For a 404, compare path and prefix letter by letter and look in the log for the line Mapped to. For a 405, look at the method. For a 400, read the line that begins with Resolved. For a 415 or 406, look at the two headers. This takes a minute and saves an hour in the debugger.</p>
<h3>How to notice it in production</h3>
<p>One 404 means nothing, robots try addresses all day long. A jump in the share of 4xx right after a release means that you broke the contract with a client, even if no server error appears. Watch both numbers, 4xx and 5xx, for each address. It is a comfortable belief that 4xx is always the fault of the others. If 30 percent of your clients suddenly get it wrong, the change was yours.</p>
''', kw=['HTTP errors', '400 Bad Request', '404 Not Found', '405 Method Not Allowed', 'Allow header', '406 Not Acceptable', '415 Unsupported Media Type', 'ResponseStatusException', 'Content-Type and Accept', 'include-message', 'ProblemDetail', 'RFC 9457', 'HttpMessageNotReadableException', 'MethodArgumentTypeMismatchException', 'OPTIONS']),
    part('versions', '🔢', 'Promises to clients: versions and a written description', '''
<p>A town changes the layout of its bus tickets. The new ones have an extra field, and one old field has moved. The machines in the buses can read them. But thousands of people still have old tickets in their pockets. The town cannot collect them overnight. So for some months the machines accept both, the ticket says which layout it has, and a notice announces when the old ones end.</p>
<p>You are in the same position from the day when somebody else uses your service. A phone app that people installed last year still sends the requests of last year. You can change the server in a minute, but not the phones. A promise about the shape of requests and answers is called a <b>contract</b>, and a change that hurts old clients is a <b>breaking change</b>. The town can print both layouts on one ticket if it must. We can do better and answer each client in the version it asks for.</p>
<h3>First, avoid needing a version</h3>
<p>Not every change breaks something. Adding a field to an answer is harmless for clients that ignore what they do not know. Adding an optional parameter is harmless too. Removing or renaming a field, changing a number into a text, or demanding something that was optional before will break clients. The cheapest version is the one that you did not need, so first look for an additive way. When there is none, or when many such additions have made the answer a mess, you need two versions side by side.</p>
<p>Before Spring Framework 7 every team built this by hand, often with a copy of the controller under <code>/v2</code>. Now a mapping can say for which version it stands. You have to answer three questions: where the version stands in the request, which versions exist, and what happens when a client says nothing. The first is answered in the settings. A header keeps the address clean, a path segment is easy to see and to type, and a query parameter or a part of the media type are possible as well.</p>
<h3>Which method answers which version</h3>
<p>The animation has the two mappings of the program that follows, and you can add a third one. Its service also supports a version 1.6. <code>1.0</code> without a sign means only this version. <code>1.1+</code> means this one and all later ones that the service supports. Ask for each version in the list, then for 1.3, and at last for nothing.</p>
<div class="viz" data-viz="jversion"></div>
<p>Two rules worked together. First the version must be one the service supports. If not, the answer is 400 before any method is considered. Then, of all methods whose version is not newer than the one asked for, the newest is taken. The plus sign is what lets version 1.2 land on the method for 1.1, because nothing changed for this address in between. Without it you would have to touch every method for each new version, even those that stay the same.</p>
<p>Now add the mapping for 1.5, which has no plus sign, and ask for 1.6. The newest candidate is 1.5, and it covers only itself, so the client gets 400. Spring does not fall back to the older method, because it cannot know whether the old shape is still right. We tried this in a real application too, with the same result. The rule for daily work is simple: the newest mapping of an address should carry the plus.</p>
<h3>The real program</h3>
<p>The first version answers with name and price. The second adds whether the dish is vegetarian and what it contains. Five requests follow: the three supported versions, one without a header and one with a version that does not exist.</p>
[[version]]
<p>Version 1.0 got the short form, and 1.1 and 1.2 got the long one. The request without a header was treated as 1.0, because of <code>default: 1.0</code> in the settings. This is right for a service that had clients before it had versions, since those do not know the header. Version 2.0 is unknown and was refused with 400. That is better than silently giving the newest one, whose shape this client may not be able to read.</p>
<p>What happens without the default is worth knowing before you switch versioning on. The next run removes that one line.</p>
[[nover]]
<p>Now a missing header is an error, and look at the second request. <code>/dishes/2</code> has no version in its mapping at all, and it fails as well. The version is checked for the whole application as soon as you switch it on. If you add this to a running service without a default, every existing client breaks in the same minute.</p>
<div class="scenario"><b>A real event</b><p>On 28 November 2022 GitHub <a href="https://github.blog/developer-skills/github/to-infinity-and-beyond-enabling-the-future-of-githubs-rest-api-with-api-versioning/">introduced versions for its REST API</a>. The version is a date, the first one is 2022-11-28, and a client names it in the header X-GitHub-Api-Version. GitHub promised to support an old version for at least 24 months after a new one appears. The date in the name tells everybody how old their version is, and the promise tells them how much time they have. The rule about time is as important as the technique.</p></div>
<p>Every version you keep has a price: code that must be tested, understood and repaired when a security hole appears. So a version needs an end. Announce it, measure who still uses it, and only then remove it. Spring can send the headers <code>Deprecation</code> and <code>Sunset</code> for this, which announce the end in a form that programs can read. A new version for every small change is the opposite mistake. Two versions are a service, seven are a museum.</p>
<h3>Write the contract down, from the code</h3>
<p>A contract that nobody can read is of little use. You could describe your addresses in a document, but such documents grow old within weeks. The code already knows it all: paths, methods, parameters and types. <b>OpenAPI</b> is a standard form for such a description, written in JSON or YAML. The library <b>springdoc</b> reads your mappings and records at run time and serves the description at <code>/v3/api-docs</code>. We add one dependency and change nothing else. The command jq picks a few parts out of the long result.</p>
[[openapi]]
<p>It found both addresses. For <code>/dishes/{id}</code> it knows that id stands in the path, is required and is an integer of 64 bits, which is what a <code>long</code> is. It also described the shape of a Dish. From such a file other tools can build client code, a page to try out requests, or a check that tells you before a release whether you have broken the contract. That last use is the most valuable one.</p>
<p>A generated description knows the shape and not the meaning. That a price is in rupees and includes tax does not stand in the type. You can add such sentences with annotations. And decide who may see the page. A description of an internal service is also a map for somebody who should not be there, so do not publish it by accident.</p>
''', kw=['API versioning', 'Spring Framework 7', 'version attribute', 'baseline version', 'API-Version header', 'spring.mvc.apiversion', 'breaking change', 'contract', 'deprecation', 'Sunset header', 'GitHub API versioning', 'OpenAPI', 'springdoc', '/v3/api-docs', 'Swagger UI']),
    part('threads', '🧵', 'Many requests at once: worker threads and virtual threads', '''
<p>A small repair shop has ten clerks. Each takes a customer, writes down the problem, calls a supplier and then holds the phone to his ear and waits. While he waits, he does nothing, but he is not free either. When the eleventh customer comes in, all ten clerks are on the phone and the customer stands at the door. The shop is full of people who are waiting for someone else.</p>
<p>Now the owner changes one rule. A clerk who waits writes his number on a slip, puts the slip on the board and serves the next customer. When the supplier calls back, any free clerk takes the slip and goes on. The number of customers in progress is now limited by the slips and not by the clerks. The call to the supplier does not become shorter, and a clerk who is really working can still serve only one person.</p>
<p>In a server the clerks are <b>platform threads</b>. That is the ordinary kind of thread. Each one is managed by the operating system and reserves memory for itself, so a program has hundreds, not hundreds of thousands. Tomcat keeps a group of them, a <b>thread pool</b>, with 200 at most unless you say otherwise. The slips are <b>virtual threads</b>, which Java has had since version 21. They are managed by Java itself and are so light that each request can have its own.</p>
<h3>Why waiting is the main thing</h3>
<p>A typical request computes for one or two milliseconds and waits for 50 or more, for a database or another service. With one platform thread per request, the thread is held for the whole time. The arithmetic is short. A thread that needs 50 ms for each request finishes 1 ÷ 0.05 = 20 per second. A pool of 200 finishes 200 × 20 = 4,000. If the database becomes slow one day and takes 2 seconds, each thread finishes half a request per second and the whole pool 100. The processor is almost idle, and still the 101st visitor of that second has to wait. This is the most common way in which a healthy service is brought down by a slow neighbour.</p>
<p>Try the numbers in the animation. Choose how many tasks arrive and how long each one waits, and compare both kinds of threads.</p>
<div class="viz" data-viz="jvthreads"></div>
<p>With platform threads the tasks went in rounds, as many at a time as there are threads. With virtual threads all began at once, and the total time was close to that of a single task. The waiting itself did not get faster. It happened at the same time instead of one after the other.</p>
<h3>Forty guests and ten threads</h3>
<p>The same effect in our menu service. The address <code>/slow</code> waits for half a second, as if it asked a database. To see the effect with few requests, we allow Tomcat only 10 threads. Then curl sends 40 requests at the same moment. We do this twice with the same jar, and the second time virtual threads are switched on. Work out the first result by hand: 40 requests, 10 at a time, 4 rounds of 500 ms each, so about 2,000 ms.</p>
[[burst]]
<p>The first measurement is close to the 2,000 ms that we calculated, plus a little for the work around it. The thread had the familiar name of a Tomcat worker. The second took little more than the 500 ms of one single request. All 40 waited together. The thread now says that it is virtual, and the limit of 10 was ignored, because it belongs to a pool that is no longer used. Not a line of code was changed. The methods still read from top to bottom and simply wait, which is easier to write and to debug than code with callbacks.</p>
<h3>Under the surface</h3>
<p>Java runs virtual threads on a small group of platform threads called carriers, about one for each processor core. When the code in a virtual thread has to wait for the network or sleeps, Java puts its state aside in memory and gives the carrier to another one. When the answer arrives, it is put back on any free carrier. In a few cases it cannot be put aside and blocks its carrier. This is called <b>pinning</b>. In Java 21 it happened in every <code>synchronized</code> block that waited. <a href="https://openjdk.org/jeps/491">JEP 491</a> removed almost all of these cases in Java 24, which is why the Boot documentation recommends Java 24 or later for virtual threads.</p>
<h3>What it does not solve</h3>
<p>Virtual threads help with waiting. They do nothing for computing. If each request resizes a picture and keeps a core busy for 50 ms, 4 cores finish 80 such requests per second with either kind of thread.</p>
<p>They also remove a limit that quietly protected you. The pool of 200 was a gate. Without it, 5,000 requests can arrive at your database at the same time, and it accepts perhaps 50 connections. The queue has only moved. So the limit must now be set where the scarce thing is: at the pool of database connections, or with <code>@ConcurrencyLimit</code> around the call to a slow partner, which chapter 10 shows. A time limit for every call to somebody else is needed in both worlds.</p>
<p>The setting is <code>spring.threads.virtual.enabled=true</code>, and it is off by default. Switch it on when your service mostly waits, runs on a recent Java and has its limits in the right places. Measure before and after with a load that looks like yours. If a request computes more than it waits, or if the service has 20 visitors a minute, leave it off, and nothing is lost.</p>
<p>Virtual threads are often called faster threads. They are not. A single request takes exactly as long as before. What grows is the number of requests that can wait at the same time.</p>
''', kw=['virtual threads', 'spring.threads.virtual.enabled', 'platform threads', 'Tomcat threads', 'server.tomcat.threads.max', 'thread pool', 'carrier thread', 'pinning', 'JEP 491', 'throughput', 'latency', 'slow database', 'concurrency limit']),
    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>In this lab you build the menu service yourself, talk to it with curl and make every mistake once on purpose. Plan about 50 minutes. Keep two terminals open, one for the server and one for curl.</p>
<div class="lab"><p><b>Lab: a menu that anyone can call.</b></p>
<ol>
<li>Generate a project at start.spring.io with Spring Web, artifact <code>menu</code>, Java 25. Copy Dish, NewDish and DishController from the part on reading data, and use <code>com.example.menu</code> as the package.</li>
<li>Build it, start it, and call <code>/dishes</code>, <code>/dishes/2</code> and <code>/dishes?veg=true&amp;maxPrice=100</code>. Put the address with the &amp; sign in quotes, because the terminal gives this sign a meaning of its own.</li>
<li>Create a dish with POST. Read its address from the <code>Location</code> header and call that address.</li>
<li>Produce each of these answers on purpose: 400, 404, 405, 406 and 415. Write next to each at which station the request turned back.</li>
<li>Restart with <code>--logging.level.org.springframework.web=debug</code> and find the line Mapped to for one good request.</li>
<li>Add the SlowController from the part on threads and repeat the measurement with 40 requests, with and without virtual threads.</li>
<li>Add springdoc as shown, open <code>/v3/api-docs</code> in the browser and look for your new address in it.</li>
</ol></div>
<p>On Windows PowerShell the quotation marks inside a JSON body are troublesome. Write the body into a file named <code>dish.json</code> and send it with <code>curl.exe -d "@dish.json"</code>. That works in every terminal.</p>
<h3>Assignments</h3>
<p>Try each one before you open its solution. The programs in the solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>For each wish, name the method, the address and the status of a good answer: show all orders of table 4, show order 17, place a new order, cancel order 17.
<details class="sol"><summary>Solution</summary><p><code>GET /orders?table=4</code> with 200. The table narrows a list, so it belongs in the query, and an empty list is a good answer. <code>GET /orders/17</code> with 200, or 404 when there is no such order. <code>POST /orders</code> with 201 and a Location header. <code>DELETE /orders/17</code> with 204. A tempting address for the last one is <code>POST /cancelOrder?id=17</code>. It works, but nobody can guess it, and no program knows that it may safely be repeated. If a cancelled order must stay visible in the books, it is not really deleted. Then a change of its state, for example <code>PUT /orders/17/status</code>, says it more honestly.</p></details></div>
<div><b class="lv">Medium</b>Add a method that replaces a dish. It must answer 404 when the dish does not exist, and two equal requests must leave the same state.
<details class="sol"><summary>Solution</summary>[[sol-put]]<p>Both equal requests gave the same answer, and the menu shows the idli once, at the new price. The id comes from the address and not from the body, so a client cannot say one number in the address and another in the body. The call <code>dishes.replace(id, d)</code> looks and writes in one step. If you first ask <code>containsKey</code> and then call <code>put</code>, another thread can delete the dish between the two steps, and your put would bring it back to life.</p></details></div>
<div><b class="lv">Medium</b>A client reports: my POST gets 415. Another reports: my POST gets 400, and a third: 405. Say for each what you ask them to check first.
<details class="sol"><summary>Solution</summary><p>415 is about the type of the body, so ask for the header <code>Content-Type</code>. It must be <code>application/json</code>, and curl sends a form type when <code>-d</code> is used without it. 400 means that the type was right and the content could not be read, so ask for the exact body and compare it with the line Resolved in your log, for example a comma at the end or a word in place of a number. 405 means that the address exists but not with POST. Probably they sent it to <code>/dishes/2</code> and not to <code>/dishes</code>, and the header <code>Allow</code> in the answer shows what is possible there. It is tempting to look for the mistake in the controller. In all three cases it did not even run.</p></details></div>
<div><b class="lv">Hard</b>Build versions with a path segment, so that <code>/1.0/specials</code> and <code>/v2/specials</code> work and <code>/3/specials</code> is refused. Then compare this with the version in a header.
<details class="sol"><summary>Solution</summary>[[sol-path]]<p>The setting <code>path-segment: 0</code> says that the first piece of the path holds the version. The mapping needs <code>{version}</code> at this place, because the segment is part of the path. The leading v in v2 was accepted, and v2 was read as 2.0, since missing parts of a version count as zero. The list of supported versions was not set here, so Spring took it from the mappings, and 3 is not among them. A version in the path can be seen, typed into a browser and stored in a cache without further care. In exchange the address of one and the same dish now differs between versions, and with this resolver every address of the application must carry a version. A header keeps the address stable but is easy to forget. Neither is wrong. Choose one and use it everywhere.</p></details></div>
<div><b class="lv">Hard</b>A service has 200 platform threads. Each request computes for 5 ms and waits 95 ms for a partner. Work out the highest number of requests per second, first for the threads and then for a machine with 4 cores. Say what virtual threads would change.
<details class="sol"><summary>Solution</summary><p>One request holds its thread for 5 + 95 = 100 ms, so one thread finishes 10 per second and 200 threads finish 2,000. The cores set another limit. Each request needs 5 ms of computing, so one core finishes 1 ÷ 0.005 = 200 per second and 4 cores finish 800. The smaller number wins, so the service ends at about 800, and the threads are not the bottleneck. Virtual threads would change nothing here. If the partner became slow and needed 1,995 ms, a request would hold its thread for 2 seconds and the pool would allow only 100 per second. Then virtual threads would lift that limit back towards the 800 of the cores, as long as the partner can bear it. The tempting mistake is to look only at the waiting time and to forget the cores.</p></details></div>
</div>
''', kw=['REST lab', 'curl', 'assignments', 'solutions', 'exercise', 'PUT method', 'path segment versioning', 'dish.json', 'PowerShell curl']),
]

INFO = {'title': 'The reception desk of your service', 'panels': [
    panel([['e', '🏢'], ['t', 'filter > desk > method > JSON', {'b': 1, 'size': 10}]], 'One desk', 'DispatcherServlet takes all.', 'Most 4xx end before you.'),
    panel([['e', '📖'], ['t', '/dishes/2   ?maxPrice=100', {'b': 1, 'size': 10}]], 'Addresses', 'The path names the thing.', 'The query narrows a list.'),
    panel([['e', '✍️'], ['t', '201 + Location,  204', {'b': 1, 'size': 10}]], 'Changes', 'PUT and DELETE may repeat.', 'POST makes a new one.'),
    panel([['e', '🧵'], ['t', '40 / 10 x 0.5 s = 2 s', {'b': 1, 'size': 10}]], 'Threads', 'Ten workers, four rounds.', 'Virtual: all wait at once.')],
    'remember': 'Every request passes the filters and one DispatcherServlet, which finds the method, converts the values and writes the JSON. The status tells programs what happened, so choose its first digit with care. Records for input and output are the contract, and a plus sign on the newest version keeps later clients working. Virtual threads help requests that wait, not those that compute.'}

REAL = [
    ['🔢', 'GitHub, 28 November 2022', 'The REST API got versions named by date, chosen with the header X-GitHub-Api-Version. An old version is supported for at least 24 months after a new one. <a href="https://github.blog/developer-skills/github/to-infinity-and-beyond-enabling-the-future-of-githubs-rest-api-with-api-versioning/">GitHub blog</a>'],
    ['🧱', 'Spring Framework 7.0, 13 November 2025', 'API versions became part of the mapping annotations, Jackson 3 became the default, and the option to ignore a stroke at the end of a path was removed. <a href="https://github.com/spring-projects/spring-framework/wiki/Spring-Framework-7.0-Release-Notes">Release notes</a>'],
    ['🧵', 'JDK 24, JEP 491', 'A virtual thread that waits inside a synchronized block no longer holds on to its carrier. This removed the most common trap of Java 21. <a href="https://openjdk.org/jeps/491">JEP 491</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to REST controllers. You will follow a request through Spring, and every answer on this page came from a running app.',
        'REST controllers में स्वागत है। हम एक request का पूरा रास्ता देखेंगे, और इस page का हर जवाब चलते हुए app से आया है।',
        'REST controllers ಗೆ ಸ್ವಾಗತ. ಒಂದು request ನ ದಾರಿಯನ್ನು ನೋಡೋಣ.',
        'REST controllers କୁ ସ୍ୱାଗତ। ଗୋଟିଏ request ର ବାଟ ଦେଖିବା।',
        'مرحبًا بك في متحكمات REST. سنتبع الطلب داخل Spring، وكل إجابة هنا جاءت من تطبيق يعمل فعلًا.',
        'Willkommen zu REST Controllern. Wir folgen einer Anfrage durch Spring, und jede Antwort hier kam aus einer laufenden App.'),
    say('desk', 'The desk', 'Every request passes the filters and comes to one reception desk, the Dispatcher Servlet. It finds your method, prepares the values and writes the answer.',
        'हर request filters से होकर एक ही reception पर आती है, यानी Dispatcher Servlet। वह सही method ढूँढता है और जवाब लिखता है।',
        'ಪ್ರತಿ request ಒಂದೇ reception ಗೆ ಬರುತ್ತದೆ, ಅದು Dispatcher Servlet.',
        'ପ୍ରତି request ଗୋଟିଏ reception କୁ ଆସେ, ତାହା Dispatcher Servlet।',
        'يمر كل طلب بالمرشحات ثم يصل إلى مكتب استقبال واحد هو Dispatcher Servlet، فيجد الدالة المناسبة ويكتب الإجابة.',
        'Jede Anfrage geht durch die Filter zu einem Empfang, dem Dispatcher Servlet. Er findet deine Methode und schreibt die Antwort.'),
    say('reading', 'Reading', 'The path names one thing, and the query narrows a list. A list stays a list, even when it is empty.',
        'Path एक चीज़ का नाम बताता है और query list को छोटा करती है। खाली list भी list ही रहती है।',
        'Path ಒಂದು ವಸ್ತುವನ್ನು ಹೆಸರಿಸುತ್ತದೆ, query ಪಟ್ಟಿಯನ್ನು ಚಿಕ್ಕದಾಗಿಸುತ್ತದೆ.',
        'Path ଗୋଟିଏ ଜିନିଷର ନାମ କହେ, query ତାଲିକାକୁ ଛୋଟ କରେ।',
        'المسار يسمي شيئًا واحدًا، والاستعلام يضيّق القائمة، والقائمة الفارغة تبقى قائمة.',
        'Der Pfad nennt ein Ding, die Query grenzt eine Liste ein. Auch eine leere Liste bleibt eine Liste.'),
    say('writing', 'Writing', 'Put and Delete may be repeated without harm. Post makes a new thing each time, so a lost answer can lead to a double order.',
        'Put और Delete दोबारा भेजने से नुकसान नहीं होता। Post हर बार नई चीज़ बनाता है, इसलिए order दो बार हो सकता है।',
        'Put ಮತ್ತು Delete ಮತ್ತೆ ಕಳುಹಿಸಬಹುದು. Post ಪ್ರತಿ ಬಾರಿ ಹೊಸದನ್ನು ಮಾಡುತ್ತದೆ.',
        'Put ଓ Delete ପୁଣି ପଠାଇ ହେବ। Post ପ୍ରତିଥର ନୂଆ କରେ।',
        'يمكن تكرار Put وDelete بلا ضرر، أما Post فينشئ شيئًا جديدًا كل مرة، وقد يتكرر الطلب.',
        'Put und Delete darf man wiederholen. Post erzeugt jedes Mal etwas Neues, so entsteht leicht eine doppelte Bestellung.'),
    say('json', 'JSON', 'Jackson copies everything it finds in your record. Use one record for what comes in and another for what goes out, so that no secret slips through.',
        'Jackson record की हर चीज़ copy करता है। अंदर आने और बाहर जाने के लिए अलग records रखिए।',
        'ಒಳಗೆ ಬರಲು ಒಂದು record, ಹೊರಗೆ ಹೋಗಲು ಇನ್ನೊಂದು ಬಳಸಿ.',
        'ଭିତରକୁ ଗୋଟିଏ record, ବାହାରକୁ ଅନ୍ୟ ଗୋଟିଏ ବ୍ୟବହାର କରନ୍ତୁ।',
        'ينسخ Jackson كل ما يجده في السجل، فاستخدم سجلًا للداخل وآخر للخارج حتى لا يتسرب سر.',
        'Jackson kopiert alles, was es findet. Nimm einen Record für hinein und einen für hinaus.'),
    say('errors', 'Wrong requests', 'Each status from 400 to 499 belongs to one station on the way. Most of them are given before your method runs.',
        '400 से 499 तक हर status रास्ते के एक station का है। ज़्यादातर आपके method से पहले ही मिल जाते हैं।',
        '400 ರಿಂದ 499 ರ ಪ್ರತಿ status ಒಂದು ನಿಲ್ದಾಣಕ್ಕೆ ಸೇರಿದೆ.',
        '400 ରୁ 499 ର ପ୍ରତି status ଗୋଟିଏ station ର।',
        'كل حالة بين 400 و499 تخص محطة واحدة في الطريق، ومعظمها يصدر قبل تشغيل دالتك.',
        'Jeder Status von 400 bis 499 gehört zu einer Station. Die meisten entstehen, bevor deine Methode läuft.'),
    say('versions', 'Versions', 'First try a change that hurts nobody. If you need a version, the plus sign lets a method answer later versions too, and a default helps old clients.',
        'पहले ऐसा बदलाव खोजिए जो किसी को न तोड़े। Version चाहिए तो plus sign आगे के versions भी सँभालता है।',
        'Plus ಚಿಹ್ನೆ ಮುಂದಿನ versions ಗೂ ಉತ್ತರಿಸುತ್ತದೆ.',
        'Plus ଚିହ୍ନ ପରବର୍ତ୍ତୀ versions କୁ ମଧ୍ୟ ଉତ୍ତର ଦିଏ।',
        'جرّب أولًا تغييرًا لا يضر أحدًا. وإن احتجت إلى إصدار، فعلامة الزائد تجعل الدالة تجيب الإصدارات اللاحقة أيضًا.',
        'Suche zuerst eine Änderung, die niemandem schadet. Das Pluszeichen lässt eine Methode auch spätere Versionen beantworten.'),
    say('threads', 'Threads', 'Ten threads served forty waiting requests in about two seconds. Virtual threads let all of them wait at once, in about half a second.',
        'दस threads ने चालीस requests लगभग दो seconds में पूरी कीं। Virtual threads में सब साथ में रुकीं और लगभग आधा second लगा।',
        'ಹತ್ತು threads ಗೆ ಸುಮಾರು ಎರಡು seconds, virtual threads ಗೆ ಅರ್ಧ second.',
        'ଦଶଟି threads କୁ ପ୍ରାୟ ଦୁଇ seconds, virtual threads କୁ ଅଧ second।',
        'خدمت عشرة خيوط أربعين طلبًا في نحو ثانيتين، ومع الخيوط الافتراضية انتظرت كلها معًا نحو نصف ثانية.',
        'Zehn Threads brauchten für vierzig Anfragen etwa zwei Sekunden, virtuelle Threads etwa eine halbe.'),
    say('lab', 'Lab', 'Build the menu service, call it with curl, and produce each error once on purpose.',
        'Menu service बनाइए, curl से बुलाइए और हर error एक बार जानबूझकर लाइए।',
        'Menu service ಮಾಡಿ, curl ಬಳಸಿ, ಪ್ರತಿ error ಅನ್ನು ಒಮ್ಮೆ ನೋಡಿ.',
        'Menu service ବନାନ୍ତୁ, curl ରେ ଡାକନ୍ତୁ, ପ୍ରତି error ଥରେ ଦେଖନ୍ତୁ।',
        'ابنِ خدمة القائمة، واستدعها بـ curl، وأحدث كل خطأ مرة عن قصد.',
        'Baue den Menü Service, rufe ihn mit curl auf und erzeuge jeden Fehler einmal mit Absicht.'),
]

QUIZ = spread([
    quiz('e', 'Which object receives every request that Spring MVC handles?', ['The DispatcherServlet', 'The controller with the right path', 'The JsonMapper', 'The main class'], 0, 'The reception.', 'There is one desk for all. The controller is called by it, and only after a mapping was found. The JsonMapper helps with the text of the body, and the main class was finished once the application had started.'),
    quiz('e', 'A client asks for all vegetarian dishes. Where does the word vegetarian belong?', ['In the query, as in /dishes?veg=true', 'In the path, as in /getVegDishes', 'In the body of a GET request', 'In a DELETE request'], 0, 'It narrows a list.', 'The wish is optional and filters a collection, so it goes behind the question mark. A path with a verb in it works too, but each new wish then needs a new address. A body has no agreed meaning in a GET, and some programs on the way drop it.'),
    quiz('e', 'What does the status 201 tell a client?', ['Something new was created, and Location says where', 'The request was read but not yet handled', 'The thing was deleted', 'The address has moved'], 0, 'Two hundred and one.', 'All codes that begin with 2 report success, and 201 is the one for a creation. Work that is only accepted for later is 202. A deletion without a body is 204, and codes that begin with 3 are about other addresses.'),
    quiz('m', 'DELETE /dishes/4 is sent twice. The first answer is 204 and the second 404. Is it idempotent?', ['Yes, because the state on the server is the same after one and after two calls', 'No, because the answers differ', 'Only if both answers were 204', 'No, only GET is idempotent'], 0, 'Effect or answer?', 'Idempotent speaks about the effect. Dish 4 is gone in both cases. Different answers are the reason why many people choose the second option, but no rule asks for equal answers. PUT is idempotent as well.'),
    quiz('m', 'A POST gets 415. What is most likely wrong?', ['The header Content-Type is missing or names another type than JSON', 'The JSON has a comma too many', 'The header Accept asks for XML', 'The address does not exist'], 0, 'Type of the body, or type of the answer?', '415 is about the type of the body that was sent. Without the header, curl -d declares a form. A comma too many gives 400, since then the type was right and the content was not. A wrong Accept gives 406, and an unknown address 404.'),
    quiz('m', 'The body is {"nmae":"Vada","price":40,"veg":true}. What does the service of this chapter answer?', ['201, and the dish has the name null', '400, because nmae is unknown', '400, because name is missing', '500, because of a NullPointerException'], 0, 'Think of what Jackson ignores.', 'Unknown keys are skipped, and a missing text becomes null. Nobody has said that a name is required. Only a missing int or boolean is refused. The rule that a name must not be blank has to be written, which is the subject of chapter 4.'),
    quiz('m', 'GET /dishes/abc gives 400. What did byId do?', ['Nothing, it was not called', 'It threw an exception', 'It returned null', 'It looked for the dish 0'], 0, 'At which station did it stop?', 'The text abc could not become a long, so there was no value to call the method with. The exception that you see in the log comes from Spring, not from your code. A breakpoint in byId would never be reached.'),
    quiz('m', 'Why does the service use separate records for the request and the answer?', ['A client cannot set fields it should not, and a new inner field does not leak out', 'Jackson cannot use one record for both directions', 'Two records are faster', 'Records with an id cannot be read'], 0, 'Think of a purchase price.', 'Jackson would gladly use one type for everything, and exactly that is the danger. With two types each field crosses the border only because somebody wrote it down there. Speed plays no role.'),
    quiz('h', 'The mappings are version = "1.0" and version = "1.1+", and the service supports 1.0, 1.1 and 1.2. Who answers a request for 1.2?', ['The method with 1.1+', 'The method with 1.0', 'Nobody, the answer is 404', 'Both, one after the other'], 0, 'The newest that is not newer.', 'Both are not newer than 1.2, the second is the newer of the two, and its plus sign covers later versions. If it said 1.1 without a plus, the answer would be 400 and not the method for 1.0.'),
    quiz('h', 'You switch on versions with a header and give no default. What happens to old clients that call /dishes/2, which has no version in its mapping?', ['They get 400, because the version is demanded for the whole application', 'Nothing changes for them', 'They get the newest version', 'They get 404'], 0, 'Look at the run without the default.', 'The version is read before a mapping is chosen, and a missing one is an error. That nothing changes sounds natural, since this mapping never mentioned a version, but the real run showed 400. A default or an optional version avoids it.'),
    quiz('h', 'A service computes for 50 ms per request and hardly waits. What do virtual threads change?', ['Almost nothing, the processor cores are the limit', 'It handles many times more requests', 'Each request becomes faster', 'It needs no processor any more'], 0, 'Waiting or working?', 'A virtual thread needs a carrier, and so a core, whenever it computes. The gain comes only from waiting, during which the carrier can serve others. Even then a single request does not become faster.'),
    quiz('h', 'After the change to virtual threads the database reports too many clients. Why?', ['The limit of 200 worker threads had also limited the number of queries at one time', 'Virtual threads open two connections each', 'The database does not support virtual threads', 'The driver runs in the wrong time zone'], 0, 'Which gate was removed?', 'The pool was a gate nobody had planned. Without it all waiting requests go on to the next scarce thing. The cure is a limit at that place, such as the size of the connection pool. The database cannot even see what kind of thread is asking.'),
    quiz('h', 'Two threads run dishes.put on a plain HashMap in a controller at the same time. What is the problem?', ['The controller is one shared object and HashMap is not made for several threads', 'Each request gets its own controller, so the data is lost', 'HashMap cannot store records', 'There is none, Spring puts a lock around controllers'], 0, 'How many controllers are there?', 'A controller is a singleton. Entries can be lost, and the damage does not show in a test with one user. The second answer describes a request scope, which nobody asked for here. Spring adds no lock, because then all requests would wait for one another.'),
])

CALC = [
    calc('e', 'Tomcat has 10 threads. 40 requests arrive at once, and each waits 500 ms. After how many ms are all done, without extra work?', '2000', 'How many rounds?', ['<span class="eq">40 ÷ 10 = 4 rounds</span>', '<span class="eq">4 × 500 = 2,000 ms</span>', 'The real run took only a little longer.']),
    calc('e', 'The menu has dishes for 120, 60 and 260 rupees. How many come back for ?maxPrice=120 ?', '2', 'Is 120 included?', ['The code keeps prices that are smaller than or equal to the limit.', '120 and 60 stay, 260 goes.']),
    calc('m', 'A thread is held for 50 ms per request. How many requests per second can a pool of 200 threads finish at most?', '4000', 'First one thread.', ['<span class="eq">1,000 ÷ 50 = 20 per second</span>', '<span class="eq">20 × 200 = 4,000</span>']),
    calc('m', 'The database becomes slow and holds each thread for 2 seconds. What does the same pool of 200 finish per second?', '100', 'Half a request per thread.', ['<span class="eq">1 ÷ 2 = 0.5 per second</span>', '<span class="eq">0.5 × 200 = 100</span>', 'This is 40 times less, although the service itself has not changed.']),
    calc('m', 'A list answer holds 200,000 orders of 300 bytes each. How many MB does it have (1 MB = 1,000,000 bytes)?', '60', 'Multiply, then divide.', ['<span class="eq">200,000 × 300 = 60,000,000 bytes</span>', '<span class="eq">60,000,000 ÷ 1,000,000 = 60 MB</span>']),
    calc('m', 'The menu starts with 3 dishes. A client sends the same POST three times and then DELETE /dishes/4 twice. How many dishes are there now?', '5', 'Which method may be repeated?', ['Three POST calls make the dishes 4, 5 and 6: <span class="eq">3 + 3 = 6</span>', 'The first DELETE removes dish 4, the second changes nothing: <span class="eq">6 − 1 = 5</span>']),
    calc('h', 'Each request computes for 5 ms, and the machine has 4 cores. How many requests per second are possible at most, however many threads there are?', '800', 'What can one core do in a second?', ['<span class="eq">1,000 ÷ 5 = 200 per core</span>', '<span class="eq">200 × 4 = 800</span>']),
    calc('x', '300 requests per second arrive, and each waits 0.4 seconds for a partner. How many threads are waiting on average?', '120', 'Arrivals per second times the time that each one stays.', ['<span class="eq">300 × 0.4 = 120</span>', 'This is known as the law of Little. A pool of 100 would be too small here, and a queue would grow.']),
]

T = {
    'slug': 'java-spring-web', 'title': 'REST controllers, JSON and API versions', 'short': 'REST controllers', 'emoji': '🛎️', 'module': MODULE, 'minutes': 90, 'added': '2026-12-25', 'spring': True,
    'lead': 'A request walks into your application like a visitor into a large office: past the guards, to one reception desk, and from there to the one person who knows the answer. This chapter follows it all the way with real Spring Boot 4.2.1 apps. You build a menu service, read and change data with honest status codes, control what goes in and out as JSON, learn to read each 4xx answer, give your API versions, and measure what virtual threads change.',
    'desc': 'Spring MVC REST controllers with real Spring Boot 4.2.1 runs: the DispatcherServlet and filters, @RestController, @GetMapping, path variables and query parameters, POST, PUT and DELETE, ResponseEntity, 201 and Location, idempotence, records and Jackson 3, 400, 404, 405, 406 and 415 explained, ProblemDetail, Spring Framework 7 API versioning, OpenAPI with springdoc, Tomcat threads and virtual threads.',
    'summary': 'The path of a request through filters, DispatcherServlet and message converters, reading with paths and query parameters, changing data with POST, PUT and DELETE, records and Jackson 3, the meaning of each 4xx answer, API versions and OpenAPI, and platform against virtual threads, all from real runs, with a lab and assignments.',
    'keywords': ['Spring MVC', 'REST controller', 'DispatcherServlet', '@GetMapping', '@PostMapping', '@RequestBody', 'ResponseEntity', 'HTTP status codes', 'idempotent', 'Jackson 3', 'API versioning', 'OpenAPI', 'springdoc', 'virtual threads', 'Tomcat threads'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
