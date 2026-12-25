# Chapter 34: REST controllers in Spring Boot 4.2. The reception desk picture, the request path through Tomcat, the
# filters and the DispatcherServlet, mappings and arguments, records as request and response bodies with Jackson 3,
# status codes and ResponseEntity, the errors Spring answers before your method runs, Framework 7 API versioning,
# OpenAPI with springdoc, and virtual threads. Every request on the page was really sent to a running app.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, SPRINGDOC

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

WHO = '''package com.example.menu;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ThreadController {

    @GetMapping("/thread")
    public String thread() {
        Thread t = Thread.currentThread();
        return "name=" + t.getName() + " virtual=" + t.isVirtual();
    }
}
'''

CODES = {
    'crud': boot(FILES, [
        mvn(), start(keep=r'Started'),
        curl('-s localhost:8080/dishes'),
        curl("-s 'localhost:8080/dishes?veg=true&maxPrice=100'"),
        curl('-s localhost:8080/dishes/2'),
        curl('-i -X POST localhost:8080/dishes -H "Content-Type: application/json" -d \'{"name":"Pongal","price":90,"veg":true}\''),
        curl('-i -X DELETE localhost:8080/dishes/1'),
        curl('-s localhost:8080/dishes'),
        stop(keep=QUIET),
    ], 'A small menu API: list, filter, read, create, delete', keep=[P + 'Dish.java', P + 'NewDish.java', P + 'DishController.java'],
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
    'threads': boot({**FILES, P + 'ThreadController.java': WHO}, [
        mvn(), start(keep=r'Started'), curl('-s localhost:8080/thread'), stop(keep=QUIET),
        start('--spring.threads.virtual.enabled=true', keep=r'Started'), curl('-s localhost:8080/thread'), stop(keep=QUIET),
    ], 'Platform threads and virtual threads, one setting apart', keep=[P + 'ThreadController.java']),
}
PYEND = True
