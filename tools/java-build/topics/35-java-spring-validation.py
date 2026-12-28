# Chapter 35: validation and errors. Constraints on records, @Valid and what happens without it, nested objects and
# lists, parameters, own constraints and rules over two fields, groups against two records, ProblemDetail and one
# @RestControllerAdvice, validation inside the application and of settings, and a lab with solutions.
# Behaviour was tried on Spring Boot 4.2.1 (Hibernate Validator 9.1.6) in December 2026. Every app on the page is really run.
from kit import part, j, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

PK = 'com.example.booking'
SRC = 'src/main/java/com/example/booking/'
POM = pom('booking', ['spring-boot-starter-webmvc', 'spring-boot-starter-validation'])
POM0 = pom('booking', ['spring-boot-starter-webmvc'])
MAIN = app_main(PK, 'BookingApplication')
YAML = '''spring:
  application:
    name: booking
'''
HJ = "-H 'Content-Type: application/json' "


def post(body, path='/bookings', opts='-i ', **kw):
    kw.setdefault('keep', r'^(HTTP|Location|Content-Type|\{|\[| |\}|\])')
    return curl(f"{opts}localhost:8080{path} {HJ}-d '{body}'", **kw)


REQ0 = '''package com.example.booking;

import java.time.LocalDate;

public record BookingRequest(String name, String email, int guests, LocalDate day) {}
'''
CTRL0 = '''package com.example.booking;

import java.net.URI;
import java.time.LocalDate;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class BookingController {

    record Booking(long id, String name, int guests, LocalDate day, int deposit) {}

    private final AtomicLong lastId = new AtomicLong();

    @PostMapping("/bookings")
    public ResponseEntity<Booking> book(@RequestBody BookingRequest r) {
        long id = lastId.incrementAndGet();
        var booking = new Booking(id, r.name(), r.guests(), r.day(), r.guests() * 200);
        return ResponseEntity.created(URI.create("/bookings/" + id)).body(booking);
    }
}
'''
REQ1 = '''package com.example.booking;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.FutureOrPresent;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.time.LocalDate;

public record BookingRequest(
        @NotBlank @Size(max = 40) String name,
        @Email String email,
        @Min(1) @Max(12) int guests,
        @NotNull @FutureOrPresent LocalDate day) {}
'''
CTRL1 = CTRL0.replace('@RequestBody BookingRequest r', '@Valid @RequestBody BookingRequest r').replace('import java.net.URI;', 'import jakarta.validation.Valid;\nimport java.net.URI;')
BASE0 = {'pom.xml': POM0, SRC + 'BookingApplication.java': MAIN, SRC + 'BookingRequest.java': REQ0, SRC + 'BookingController.java': CTRL0, 'src/main/resources/application.yaml': YAML}
BASE1 = {'pom.xml': POM, SRC + 'BookingApplication.java': MAIN, SRC + 'BookingRequest.java': REQ1, SRC + 'BookingController.java': CTRL1, 'src/main/resources/application.yaml': YAML}
GOOD = '{"name":"Asha","email":"asha@example.com","guests":4,"day":"2027-08-15"}'
BAD = '{"name":"  ","email":"asha.example.com","guests":20,"day":"2020-01-01"}'

LINE = '''package com.example.booking;

import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;

public record Line(@NotBlank String dish, @Min(1) int quantity) {}
'''
ORDER = '''package com.example.booking;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;
import java.util.List;

public record OrderRequest(
        @Valid Address address,
        @NotEmpty List<@Valid Line> lines,
        List<@Size(max = 10) String> notes) {}
'''
ADDRESS = '''package com.example.booking;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

public record Address(@NotBlank String street, @Pattern(regexp = "[1-9][0-9]{5}") String pin) {}
'''
OCTRL = '''package com.example.booking;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class OrderController {

    @PostMapping("/orders")
    public String order(@Valid @RequestBody OrderRequest order) {
        return "accepted, " + order.lines().size() + " lines";
    }

    @GetMapping("/orders")
    public String page(@RequestParam(defaultValue = "20") @Min(1) @Max(100) int size) {
        return "a page of " + size + " orders";
    }
}
'''
ERRYAML = YAML + '''  web:
    error:
      include-binding-errors: always
'''
NEST = {'pom.xml': POM, SRC + 'BookingApplication.java': MAIN, SRC + 'OrderRequest.java': ORDER, SRC + 'Line.java': LINE, SRC + 'Address.java': ADDRESS, SRC + 'OrderController.java': OCTRL, 'src/main/resources/application.yaml': ERRYAML}
ORDBAD = '{"address":{"street":"MG Road","pin":"0560"},"lines":[{"dish":"Idli","quantity":2},{"dish":"","quantity":0}],"notes":["no onions please"]}'
OPEN_ON = '''package com.example.booking;

import static java.lang.annotation.ElementType.FIELD;
import static java.lang.annotation.ElementType.PARAMETER;

import jakarta.validation.Constraint;
import jakarta.validation.Payload;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

@Constraint(validatedBy = OpenDayValidator.class)
@Target({FIELD, PARAMETER})
@Retention(RetentionPolicy.RUNTIME)
public @interface OpenDay {

    String message() default "we are closed on that day";

    Class<?>[] groups() default {};

    Class<? extends Payload>[] payload() default {};
}
'''
OPEN_VAL = '''package com.example.booking;

import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;
import java.time.LocalDate;

public class OpenDayValidator implements ConstraintValidator<OpenDay, LocalDate> {

    private final OpeningHours hours;

    public OpenDayValidator(OpeningHours hours) {
        this.hours = hours;
    }

    @Override
    public boolean isValid(LocalDate day, ConstraintValidatorContext context) {
        return day == null || hours.isOpen(day);
    }
}
'''
HOURS = '''package com.example.booking;

import java.time.DayOfWeek;
import java.time.LocalDate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public class OpeningHours {

    private final DayOfWeek closed;

    public OpeningHours(@Value("${booking.closed-on}") DayOfWeek closed) {
        this.closed = closed;
    }

    public boolean isOpen(LocalDate day) {
        return day.getDayOfWeek() != closed;
    }
}
'''
PARTY = '''package com.example.booking;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.FutureOrPresent;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.time.LocalDate;
import java.time.LocalTime;

public record PartyRequest(
        @NotBlank String name,
        @Min(1) int adults,
        @Min(0) int children,
        @NotNull @FutureOrPresent @OpenDay LocalDate day,
        @NotNull LocalTime from,
        @NotNull LocalTime until) {

    @AssertTrue(message = "until must be later than from")
    boolean isTimeInOrder() {
        return from == null || until == null || until.isAfter(from);
    }
}
'''
PCTRL = '''package com.example.booking;

import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class PartyController {

    @PostMapping("/parties")
    public String book(@Valid @RequestBody PartyRequest party) {
        return "booked for " + (party.adults() + party.children()) + " on " + party.day();
    }
}
'''
OWNYAML = ERRYAML + '''booking:
  closed-on: monday
'''
OWN = {'pom.xml': POM, SRC + 'BookingApplication.java': MAIN, SRC+'OpenDay.java': OPEN_ON, SRC+'OpenDayValidator.java': OPEN_VAL, SRC+'OpeningHours.java': HOURS, SRC+'PartyRequest.java': PARTY, SRC+'PartyController.java': PCTRL, 'src/main/resources/application.yaml': OWNYAML}
GCTRL = '''package com.example.booking;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Null;
import jakarta.validation.constraints.Min;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class GuestController {

    interface OnCreate {}

    interface OnUpdate {}

    record GuestForm(
            @Null(groups = OnCreate.class) @NotNull(groups = OnUpdate.class) Long id,
            @NotBlank(groups = {OnCreate.class, OnUpdate.class}) String name,
            @Min(0) int points) {}

    @PostMapping("/guests")
    public String create(@Validated(OnCreate.class) @RequestBody GuestForm form) {
        return "created " + form;
    }

    @PutMapping("/guests")
    public String update(@Validated(OnUpdate.class) @RequestBody GuestForm form) {
        return "updated " + form;
    }
}
'''
GROUPS = {'pom.xml': POM, SRC + 'BookingApplication.java': MAIN, SRC+'GuestController.java': GCTRL, 'src/main/resources/application.yaml': ERRYAML}

TABLES = '''package com.example.booking;

import java.time.LocalDate;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.stereotype.Service;

@Service
public class Tables {

    private final Map<LocalDate, String> dates = new ConcurrentHashMap<>();

    public void reserve(LocalDate day, String name) {
        if (dates.putIfAbsent(day, name) != null) {
            throw new HouseFullException(day);
        }
    }

    public String nameOn(LocalDate day) {
        return dates.get(day).toUpperCase();
    }
}
'''
FULL = '''package com.example.booking;

import java.time.LocalDate;

public class HouseFullException extends RuntimeException {

    private final LocalDate day;

    public HouseFullException(LocalDate day) {
        super("no table left on " + day);
        this.day = day;
    }

    public LocalDate day() {
        return day;
    }
}
'''
ACTRL = '''package com.example.booking;

import jakarta.validation.Valid;
import java.time.LocalDate;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class BookingController {

    private final Tables tables;

    public BookingController(Tables tables) {
        this.tables = tables;
    }

    @PostMapping("/bookings")
    @ResponseStatus(HttpStatus.CREATED)
    public String book(@Valid @RequestBody BookingRequest r) {
        tables.reserve(r.day(), r.name());
        return "booked";
    }

    @GetMapping("/bookings/{day}")
    public String who(@PathVariable LocalDate day) {
        return tables.nameOn(day);
    }
}
'''
ADVICE = '''package com.example.booking;

import java.net.URI;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.WebRequest;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;

@RestControllerAdvice
public class ErrorAnswers extends ResponseEntityExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(ErrorAnswers.class);

    record Wrong(String field, String message) {}

    @Override
    protected ResponseEntity<Object> handleMethodArgumentNotValid(MethodArgumentNotValidException ex,
            HttpHeaders headers, HttpStatusCode status, WebRequest request) {
        List<Wrong> errors = ex.getBindingResult().getFieldErrors().stream()
                .map(e -> new Wrong(e.getField(), e.getDefaultMessage()))
                .sorted(Comparator.comparing(Wrong::field))
                .toList();
        ProblemDetail problem = ex.getBody();
        problem.setDetail(errors.size() + " fields need a change.");
        problem.setProperty("errors", errors);
        return handleExceptionInternal(ex, problem, headers, status, request);
    }

    @ExceptionHandler
    ProblemDetail houseFull(HouseFullException ex) {
        ProblemDetail problem = ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, ex.getMessage());
        problem.setType(URI.create("https://example.com/problems/house-full"));
        problem.setTitle("No table left");
        problem.setProperty("day", ex.day());
        return problem;
    }

    @ExceptionHandler
    ProblemDetail anythingElse(Exception ex) {
        String ticket = UUID.randomUUID().toString().substring(0, 8);
        log.error("ticket {}", ticket, ex);
        return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR,
                "Something went wrong on our side. Quote ticket " + ticket + ".");
    }
}
'''
ADV = {'pom.xml': POM, SRC + 'BookingApplication.java': MAIN, SRC+'BookingRequest.java': REQ1, SRC+'Tables.java': TABLES, SRC+'HouseFullException.java': FULL, SRC+'BookingController.java': ACTRL, SRC+'ErrorAnswers.java': ADVICE, 'src/main/resources/application.yaml': YAML}

PROPS = '''package com.example.booking;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties("booking")
public record BookingSettings(@Min(1) @Max(500) int seats, @NotBlank @Email String contact) {}
'''
SERVICE = '''package com.example.booking;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Positive;
import org.springframework.stereotype.Service;
import org.springframework.validation.annotation.Validated;

@Service
@Validated
public class Vouchers {

    public String issue(@Positive int rupees, @Valid BookingRequest guest) {
        return "voucher over " + rupees + " for " + guest.name();
    }

    public String issueTwice(int rupees, BookingRequest guest) {
        return issue(rupees, guest) + ", and again";
    }
}
'''
RUNNER = '''package com.example.booking;

import jakarta.validation.ConstraintViolationException;
import java.time.LocalDate;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class ImportJob implements CommandLineRunner {

    private final Vouchers vouchers;

    public ImportJob(Vouchers vouchers) {
        this.vouchers = vouchers;
    }

    @Override
    public void run(String... args) {
        var guest = new BookingRequest("Asha", null, 2, LocalDate.of(2099, 1, 1));
        System.out.println("1. " + vouchers.issue(500, guest));
        try {
            vouchers.issue(-500, new BookingRequest("", null, 2, LocalDate.of(2099, 1, 1)));
        } catch (ConstraintViolationException e) {
            e.getConstraintViolations().stream().map(v -> v.getPropertyPath() + " " + v.getMessage()).sorted()
                    .forEach(line -> System.out.println("2. refused: " + line));
        }
        System.out.println("3. " + vouchers.issueTwice(-500, guest));
    }
}
'''
POMV = pom('booking', ['spring-boot-starter-validation'])
INS = {'pom.xml': POMV, SRC + 'BookingApplication.java': MAIN, SRC+'BookingRequest.java': REQ1, SRC+'Vouchers.java': SERVICE, SRC+'ImportJob.java': RUNNER, 'src/main/resources/application.yaml': YAML}
MAINP = app_main(PK, 'BookingApplication', '\nimport org.springframework.boot.context.properties.ConfigurationPropertiesScan;', '\n@ConfigurationPropertiesScan')
SET = {'pom.xml': POMV, SRC + 'BookingApplication.java': MAINP, SRC+'BookingSettings.java': PROPS, 'src/main/resources/application.yaml': YAML+'booking:\n  seats: 0\n  contact: manager\n'}
P1='{"name":"Asha","adults":2,"children":1,"day":"2027-08-16","from":"20:00","until":"19:00"}'
P2='{"name":"Asha","adults":2,"children":1,"day":"2027-08-17","from":"19:00","until":"21:30"}'
IN_ORDER = '''package com.example.booking;

import jakarta.validation.Constraint;
import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;
import jakarta.validation.Payload;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

@Constraint(validatedBy = TimesInOrder.Check.class)
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
public @interface TimesInOrder {

    String message() default "must be later than from";

    Class<?>[] groups() default {};

    Class<? extends Payload>[] payload() default {};

    class Check implements ConstraintValidator<TimesInOrder, PartyRequest> {

        @Override
        public boolean isValid(PartyRequest p, ConstraintValidatorContext context) {
            if (p == null || p.from() == null || p.until() == null || p.until().isAfter(p.from())) {
                return true;
            }
            context.disableDefaultConstraintViolation();
            context.buildConstraintViolationWithTemplate(context.getDefaultConstraintMessageTemplate())
                    .addPropertyNode("until").addConstraintViolation();
            return false;
        }
    }
}
'''
PARTY2 = PARTY.replace('''        @NotNull LocalTime until) {

    @AssertTrue(message = "until must be later than from")
    boolean isTimeInOrder() {
        return from == null || until == null || until.isAfter(from);
    }
}''','        @NotNull LocalTime until) {}').replace('import jakarta.validation.constraints.AssertTrue;\n','').replace('public record','@TimesInOrder\npublic record')
NOTNULL=REQ1.replace('@Min(1) @Max(12) int guests','@NotNull @Min(1) @Max(12) Integer guests').replace('@Email String email','@NotBlank(message = "we need an address for the confirmation") @Email String email')

# ---------- everything the page runs ----------
SHORT = """jq -c '.errors[] | [.field, .defaultMessage]'"""


def errs(body, path, extra='', **kw):
    return curl(f"-s localhost:8080{path} {HJ}{extra}-d '{body}' | {SHORT}", **kw)


JAVA = lambda *names: [SRC + n + '.java' for n in names]
FORM_YAML = 'src/main/resources/application.yaml'
MSG_BODY = '{"lines":[{"dish":"","quantity":0}]}'

CODES = {
    'open': boot(BASE0, [mvn(), start(keep='Started'), post(GOOD), post('{"name":"","guests":-3,"day":"1999-01-01"}'), stop(keep='^$')],
                 'A booking service that believes everything', keep=JAVA('BookingRequest', 'BookingController'),
                 notes={SRC + 'BookingController.java': [
                     ('@RequestBody BookingRequest r', 'Jackson builds the record from the JSON. It checks types, nothing else.'),
                     ('r.guests() * 200', 'The deposit is 200 rupees for each guest. The method trusts the number it was given.')]}),
    'rules': boot(BASE1, [mvn(), start(keep='Started'), post(GOOD), post(BAD), log(keep=r'^WARN'),
                          post('{"name":"Ravi","guests":2,"day":"2027-08-15"}'), post('{"name":"Ravi","day":"2027-08-15"}'), log(keep=r'^WARN'), stop(keep='^$')],
                  'The same service with rules on the record', keep=['pom.xml', SRC + 'BookingRequest.java', SRC + 'BookingController.java'],
                  notes={'pom.xml': [('spring-boot-starter-validation', 'Brings Hibernate Validator, the library that reads the rules and checks them.')],
                         SRC + 'BookingRequest.java': [
                             ('@NotBlank @Size(max = 40)', 'Two rules on one field. The name must hold at least one visible character and at most 40 in all.'),
                             ('@Email String email', 'The email may be missing, because most rules accept null. If it is there, it must look like an address.'),
                             ('@Min(1) @Max(12) int guests', 'An int cannot be null. A missing number is already refused by Jackson.'),
                             ('@NotNull @FutureOrPresent', 'Needed, and not in the past.')],
                         SRC + 'BookingController.java': [('@Valid @RequestBody', 'This one word makes Spring hand the finished record to the validator before the method runs.')]}),
    'forgot': boot({**BASE1, SRC + 'BookingController.java': CTRL0}, [mvn(), start(keep='Started'), post(BAD), stop(keep='^$')],
                   'The rules are on the record, but the controller has no @Valid', keep=[]),
    'nested': boot(NEST, [mvn(), start(keep='Started'), errs(ORDBAD, '/orders'), curl("-s 'localhost:8080/orders?size=50'"),
                          curl("-s 'localhost:8080/orders?size=5000' | jq -c '[.status, .errors[0].defaultMessage]'"), stop(keep='^$')],
                   'An order with an address and several lines', keep=JAVA('OrderRequest', 'Line', 'Address', 'OrderController') + [FORM_YAML],
                   notes={SRC + 'OrderRequest.java': [
                       ('@Valid Address address', 'Go into the address and check its rules too.'),
                       ('@NotEmpty List<@Valid Line>', '@NotEmpty is about the list, @Valid inside the brackets is about each line in it.'),
                       ('List<@Size(max = 10) String> notes', 'A rule for each text in the list. The list itself may be missing.')],
                       SRC + 'OrderController.java': [('@Min(1) @Max(100) int size', 'A rule directly on a parameter. No @Valid is needed for this.')],
                       FORM_YAML: [('include-binding-errors: always', 'Lets the default error body list the broken rules. It is here for learning. The part on answers replaces it.')]}),
    'nested0': boot({**NEST, SRC + 'OrderRequest.java': ORDER.replace('@Valid ', '').replace('import jakarta.validation.Valid;\n', '')},
                    [mvn(), start(keep='Started'), errs(ORDBAD, '/orders'), stop(keep='^$')], 'The same order without the two inner @Valid', keep=[]),
    'lang': boot(NEST, [mvn(), start(keep='Started'), errs(MSG_BODY, '/orders', "-H 'Accept-Language: de' "), errs(MSG_BODY, '/orders', "-H 'Accept-Language: hi' "), stop(keep='^$')],
                 'The messages follow the language of the client', keep=[]),
    'own': boot(OWN, [mvn(), start(keep='Started'), errs(P1, '/parties'), curl(f"-s localhost:8080/parties {HJ}-d '{P2}'"), stop(keep='^$'),
                      start('--booking.closed-on=tuesday', keep='Started'), errs(P2, '/parties'), stop(keep='^$')],
                'A rule about opening days and a rule over two fields', keep=JAVA('OpenDay', 'OpenDayValidator', 'OpeningHours', 'PartyRequest'),
                notes={SRC + 'OpenDay.java': [
                    ('@Constraint(validatedBy', 'Connects the label with the class that does the check.'),
                    ('String message()', 'What the client reads when the rule is broken.'),
                    ('Class<?>[] groups()', 'This and payload must be there, the standard demands them. Groups are the topic of the next part.')],
                    SRC + 'OpenDayValidator.java': [
                        ('public OpenDayValidator(OpeningHours hours)', 'Spring creates the validator, so its constructor can ask for a bean.'),
                        ('return day == null ||', 'Null passes. Whether the day may be missing is the business of @NotNull.')],
                    SRC + 'PartyRequest.java': [
                        ('@OpenDay LocalDate day', 'The new label is used like the built in ones.'),
                        ('@AssertTrue', 'The method must return true. It can see all fields, so it can compare two of them.')]}),
    'groups': boot(GROUPS, [mvn(), start(keep='Started'), errs('{"id":7,"name":"Asha","points":0}', '/guests'), errs('{"name":"","points":0}', '/guests', '-X PUT '),
                            curl(f"-s localhost:8080/guests {HJ}-d '" + '{"name":"Asha","points":-50}\''), stop(keep='^$')],
                   'One form, two situations', keep=JAVA('GuestController'),
                   notes={SRC + 'GuestController.java': [
                       ('interface OnCreate', 'A group is an empty interface. Only its name matters.'),
                       ('@Null(groups = OnCreate.class)', 'A new guest must not bring an id, an update must have one.'),
                       ('@Min(0) int points', 'No group is named here. Watch what happens to this rule.'),
                       ('@Validated(OnCreate.class)', 'The Spring label with a choice. Only rules of this group are checked.')]}),
    'advice': boot(ADV, [mvn(), start(keep='Started'), post(BAD), post(GOOD, keep=r'^(HTTP)'), post(GOOD), curl('-s localhost:8080/bookings/someday'), curl('-s localhost:8080/nothing'),
                         curl('-s localhost:8080/bookings/2030-01-01'), log(keep=r'^(ERROR|java\.lang|\tat com\.example\.booking\.(Tables|BookingController)\.\w+\()'), stop(keep='^$')],
                   'One class that turns every failure into a ProblemDetail', keep=JAVA('ErrorAnswers', 'HouseFullException', 'Tables', 'BookingController'),
                   notes={SRC + 'ErrorAnswers.java': [
                       ('@RestControllerAdvice', 'Its methods apply to all controllers.'),
                       ('extends ResponseEntityExceptionHandler', 'This class from Spring already answers the errors of Spring MVC, such as 405 and 415, as ProblemDetail.'),
                       ('.map(e -> new Wrong(', 'Only the field and the message. The rejected value and the inner codes stay inside.'),
                       ('ProblemDetail houseFull(HouseFullException ex)', 'The type of the parameter says which exception this method answers.'),
                       ('ProblemDetail anythingElse(Exception ex)', 'The net under everything. The details go to the log, the client gets a number.')],
                       SRC + 'Tables.java': [
                           ('putIfAbsent', 'Looks and writes in one step, so two guests cannot take the same table at once.'),
                           ('dates.get(day).toUpperCase()', 'A mistake on purpose. For a day without a booking get returns null.')]}),
    'inside': boot(INS, [mvn(), start(wait_exit=True, keep=r'^\d\.')], 'Rules on a service, called by a job and not by a browser', keep=JAVA('Vouchers', 'ImportJob'),
                   notes={SRC + 'Vouchers.java': [
                       ('@Validated', 'On the class, it asks Spring to put a checking proxy in front of the bean.'),
                       ('@Positive int rupees, @Valid BookingRequest guest', 'Rules on parameters. @Valid goes into the record, as before.'),
                       ('return issue(rupees, guest)', 'A call from the object to itself. You know from chapter 2 what that means.')]}),
    'settings': boot(SET, [mvn(), start(wait_exit=True, fail=True, keep=r'^(Description:|Binding to|\s+(Property|Value|Reason):|Action:|Update your)'),
                           start('--booking.seats=40 --booking.contact=manager@example.com', keep='Started', wait_exit=True)],
                     'Settings with rules, checked before the door opens', keep=JAVA('BookingSettings') + [FORM_YAML],
                     notes={SRC + 'BookingSettings.java': [
                         ('@ConfigurationProperties("booking")', 'Spring fills this record from all settings that begin with booking. The main class carries @ConfigurationPropertiesScan so that it is found.')]}),
    'sol-need': boot({**BASE1, SRC + 'BookingRequest.java': NOTNULL, FORM_YAML: ERRYAML}, [mvn(), start(keep='Started'), errs('{"name":"Ravi","day":"2027-08-15"}', '/bookings'),
                     post('{"name":"Ravi","email":"ravi@example","guests":2,"day":"2027-08-15"}', keep='^HTTP'), stop(keep='^$')], 'A required email and a helpful answer for a missing number', keep=JAVA('BookingRequest')),
    'sol-times': boot({**OWN, SRC + 'PartyRequest.java': PARTY2, SRC + 'TimesInOrder.java': IN_ORDER}, [mvn(), start(keep='Started'), errs(P1, '/parties'), stop(keep='^$')],
                      'A rule on the class that points at one field', keep=JAVA('TimesInOrder', 'PartyRequest')),
}

DG = {
    'layers': {'t': 'Three places where a wrong booking can be stopped', 'w': 900, 'h': 300, 'mw': 540,
        'n': [['req', 20, 30, 180, 60, 'request', {'c': 1, 'sub': '4 guests, 15 August'}],
              ['form', 250, 30, 190, 60, 'form', {'c': 2, 'sub': 'types and rules'}],
              ['biz', 490, 30, 190, 60, 'business', {'c': 3, 'sub': 'is a table free?'}],
              ['db', 710, 30, 170, 60, 'database', {'c': 4, 'sub': 'the last word'}],
              ['r400', 250, 190, 190, 60, '400', {'c': 5, 'sub': 'repair the form'}],
              ['r409', 490, 190, 390, 60, '409', {'c': 5, 'sub': 'the form is fine, the world is not'}]],
        'e': [['req', 'form', {'id': 'a'}], ['form', 'biz', {'id': 'b'}], ['biz', 'db', {'id': 'c'}], ['form', 'r400', {'id': 'd'}], ['biz', 'r409', {'id': 'e'}], ['db', 'r409', {'id': 'f'}]],
        'st': [[['req'], 'A request arrives with some text in it. Nobody knows yet whether it makes sense.'],
               [['form', 'a'], 'The form is checked first. This needs nothing but the request itself, no database and no clock on another machine.'],
               [['r400', 'd'], 'A broken form goes back with 400. The client can repair it alone, and the answer should say which fields.'],
               [['biz', 'b'], 'A good form reaches the business rules. Is a table free on that day? This question needs knowledge that only the service has.'],
               [['r409', 'e'], 'A no at this point is a 409. The form was right, and sending it again tomorrow may work.'],
               [['db', 'c'], 'The database has the last word. Two guests can both see the free table, and only a rule inside the database can let one of them win.'],
               [['r409', 'f'], 'When the database refuses, the client gets a 409 as well. Each check catches what the one before it could not know.']]},
}

PARTS = [
    part('border', '🛂', 'Why a service must not believe its visitors', '''
<p>You arrive at a border with a passport and a form. The officer does not know you, and he does not have to dislike you either. He looks at the form. Is there a name on it? Is the date of birth a date? Is the passport still valid? Only then does he let you through, and behind the border nobody asks these questions again. The hotel, the taxi driver and the museum rely on the check at the border. If the officer fell asleep, each of them would have to become an officer.</p>
<p>A service has the same border. It is the line where data from outside becomes a Java object of yours. On one side is a text that anybody in the world can write. On the other side is code that calculates prices and stores bookings and has no time for suspicion. Checking the data on this line is called <b>validation</b>. The picture has one weak spot. A traveller at a border usually has one form and one chance. A program on the internet can send ten thousand forms a minute, each with a different mistake, and some of them are written by people who look for the one you forgot.</p>
<h3>What a type already checks, and what it does not</h3>
<p>In the last chapter Jackson refused the word abc where a number was expected. So part of the check is done by the types of your record. The question is how far that goes. The next program is a small booking service without any validation. A guest gives a name, an email, the number of guests and a day, and pays a deposit of 200 rupees for each guest. First an honest request is sent, then a strange one. Decide before you look which fields of the second one are caught.</p>
[[open]]
<p>None of them. The honest booking for four people got a deposit of 4 × 200 = 800 rupees. The strange one was accepted too, with status 201. It has an empty name and a day in 1999, and the number of guests is minus three. The program multiplied without hesitation, and the deposit became -3 × 200 = -600 rupees. If the next part of the program sends this to the payment service, the restaurant pays 600 rupees to a stranger.</p>
<p>From the view of the types all is well. An empty text is a <code>String</code>. Minus three is an <code>int</code>. The first of January 1999 is a <code>LocalDate</code>. A type says what kind of thing a value is. It does not say whether the value makes sense, and the meaning is the part that only you know.</p>
<h3>But the app already checks it</h3>
<p>The usual reply is that the phone app has a form, and the form does not allow minus three. That is true for people who use the form. The request above was sent with curl, without any app. An old version of the app, a script of a partner and a person with bad intentions can do the same. A check in the app is a kindness for the user, because the hint appears at once. It protects the service from nothing. Do both, and count only on the one in the service.</p>
<h3>What happens when the check looks at the wrong thing</h3>
<div class="scenario"><b>A real event</b><p>On 19 July 2024 an update for the security program CrowdStrike Falcon made Windows machines crash all over the world. The company described the cause in its <a href="https://crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf">root cause analysis of 6 August 2024</a>. The new kind of rule file defined 21 input fields, but the code that used it supplied only 20 values. There was a checking program, the Content Validator. It judged the file on the expectation that 21 inputs would be provided, and let it pass. The sensor then tried to read the 21st value, which did not exist. One of the repairs was a check of the bounds right in the code that reads the inputs.</p></div>
<p>The lesson for us is not that somebody was careless. A check existed. It compared the data with an idea of the receiver, and the idea was wrong. So keep the rule as close as possible to the code that relies on it, and keep one description of the rule and not two. In Spring the rules stand on the very record that your method receives, which is as close as it gets.</p>
<h3>Three questions, three places</h3>
<p>Not every wrong booking can be caught at the border. An officer can see that a form is complete. He cannot see that the hotel is full. Watch in the animation where each question can be answered, and which answer goes back.</p>
<div class="viz" data-viz="flow" data-k="layers"></div>
<p>The first question is about the form alone. Is a value there, is it in its range, does it look like an address? You need nothing but the request to answer it. The second is about the world. Is there still a table, may this guest use this voucher? The third is about two people at the same moment. Both look, both see one free table, both book. The program cannot decide this by looking first, however carefully it looks. Only the place where the booking is stored can let one win. In this chapter that place is a map in memory, and in the next it is a database.</p>
<p>These three are answered with different numbers. 400 tells the client to repair the form. 409 tells it that the form was right and the situation is against it. A client program can show the first beside the field and the second as a sentence, but only if you keep them apart.</p>
<h3>What it costs, and how to notice that it is missing</h3>
<p>The check itself is cheap. It compares a few values in memory. The price is the care for the rules. A limit of 12 guests that was sensible last year keeps a wedding party out this year, and the person who is turned away rarely tells you. A name rule that allows only the letters A to Z tells half the world that its name is invalid. So make a rule only when something behind it would break or cost money.</p>
<p>A missing check shows itself late and elsewhere. A report has a total that is slightly too low, an email cannot be delivered, a page fails for one single customer. When you find such a value in the database, do not only correct the row. Ask through which door it came in, and put the rule there.</p>
''', kw=['validation', 'input validation', 'why validate on the server', 'client side validation', 'trust boundary', 'negative quantity', 'CrowdStrike 2024', '400 or 409', 'business rule', 'types are not enough']),
    part('rules', '📋', 'Rules on the record, and one word that switches them on', '''
<p>On the form at the hotel desk there is small print beside each box: capital letters please, required, at most 40 characters. The person who designed the form wrote it once. Every guest reads the same words, and the clerk at the desk does not need a list of his own. He compares each box with what is printed next to it. And he has one habit that saves everybody time. He does not hand the form back at the first mistake. He goes through all boxes, marks each wrong one and gives it back once.</p>
<p>In Java the small print is an annotation on a field, and it is called a <b>constraint</b>. The common language for it is a standard named <b>Jakarta Validation</b>, and many people still say Bean Validation. The clerk is a library that knows this language. Boot uses <b>Hibernate Validator</b>, and you get it with the starter <code>spring-boot-starter-validation</code>. Despite its name it has nothing to do with a database. In one point the clerk in the picture is wiser than the library. He would notice that Mr. Mickey Mouse is a joke. The library checks what is printed, and nothing more.</p>
<h3>From a pile of ifs to a line of small print</h3>
<p>Without the standard you would write the checks at the start of the method: if the name is null or blank, if it is longer than 40, if the guests are below 1. Four fields with two rules each give eight ifs, and each needs a text and a place to collect it. The method that changes a booking needs the same eight. After a year the two copies differ. What we want is to write each rule once, beside the field it belongs to, and let one program do the comparing. That is all this standard is.</p>
<h3>The booking service with rules</h3>
<p>The next program is the old one with three changes: a starter in the pom.xml, constraints on the record and the word <code>@Valid</code> in the controller. It gets the honest request, then one in which all four fields are wrong. After that Ravi books without an email, and then without a number of guests. The page shows the warning lines that the application wrote.</p>
[[rules]]
<p>The honest request still works. The second is refused with 400, and the controller method did not run, so no id was used up. You can see it at Ravi. His booking has the number 2, right after Asha with number 1. Now read the first warning in the log. It is long, but it has a simple structure. It says 4 errors, and then comes a block for each: the field, the rejected value, a few codes and at the end a readable message such as must not be blank. All four mistakes were found in one go, like the clerk with the good habit.</p>
<p>The answer to the client says nothing of that. It has a status, a title and a path. This is the careful default of Boot that you know from the last chapter. We will open it later in a controlled way.</p>
<p>Ravi without an email was accepted. This surprises many people, since the field carries <code>@Email</code>. The rule of the standard is that nearly every constraint accepts <code>null</code>. <code>@Email</code> means that if there is something, it must look like an address. Whether something must be there is a separate question, and <code>@NotNull</code> or <code>@NotBlank</code> answers it. This is a sensible split, because otherwise an optional field could have no rules at all. But you have to know it.</p>
<p>The last request has no number of guests and got a 400 as well, yet the second warning tells another story. It is no validation error but a parse error. An <code>int</code> has no way to say nothing, so Jackson gave up before the clerk had his turn. If you want a friendly message for a missing number, use <code>Integer</code> with <code>@NotNull</code>. The first assignment does that.</p>
<h3>Try your own booking</h3>
<p>The animation goes through the same record. Change the values and predict the number of violations before you press Play. Then write the word two into the field for guests and see how early it ends.</p>
<div class="viz" data-viz="jvalid"></div>
<p>With the values it began with, three rules failed and the check went on after each of them. With a word in place of the number there was no list at all. The record could not even be built, and a clerk cannot check a form that nobody has filled in. So an answer with 400 has two sources, reading and checking, and the client should be able to understand both.</p>
<h3>The word that is easy to forget</h3>
<p>Now the most common mistake with this topic. The constraints are on the record, the starter is there, but the controller has no <code>@Valid</code>. Here is that program with the bad request.</p>
[[forgot]]
<p>The booking of a guest without a name, for twenty people, on a day in the past, was accepted with 201. There was no warning at the start and none in the log. The small print is on the form, but nobody asked the clerk to read it. An annotation does nothing by itself, and constraints are no exception. This is why each endpoint deserves one test that sends something wrong and expects a 400. Chapter 8 shows how to write it.</p>
<h3>The constraints you will use</h3>
<p>For text there are three that sound alike. <code>@NotNull</code> refuses only null. <code>@NotEmpty</code> also refuses a text without characters. <code>@NotBlank</code> refuses in addition a text that consists only of spaces, and that is nearly always the one you want for a name. For lists use <code>@NotEmpty</code>, because blank has no meaning there. The table collects the others.</p>
<div class="tw"><table class="jt"><tr><th>Constraint</th><th>Meaning</th></tr>
<tr><td><code>@Size(min, max)</code></td><td>length of a text or number of elements in a list</td></tr>
<tr><td><code>@Min</code>, <code>@Max</code>, <code>@Positive</code>, <code>@PositiveOrZero</code></td><td>limits for a number</td></tr>
<tr><td><code>@Digits(integer, fraction)</code></td><td>how many digits an amount of money may have</td></tr>
<tr><td><code>@Pattern(regexp)</code></td><td>the text must fit a regular expression</td></tr>
<tr><td><code>@Past</code>, <code>@FutureOrPresent</code></td><td>a date compared with today</td></tr>
<tr><td><code>@Email</code></td><td>looks like an address</td></tr></table></div>
<p>Do not expect too much from <code>@Email</code>. It accepts <code>ravi@example</code>, as one of the solutions at the end shows. No pattern can tell whether a mailbox exists. The only proof is a message to that address with a link that comes back.</p>
<h3>Always set an upper limit</h3>
<p>One rule is missing in most services that I would call almost finished: a limit for the size of everything. A name without <code>@Size</code> may have ten million characters. It is stored, copied into logs and sent to other services. Put a maximum on every text and every list, even if it is generous. It costs one word and takes away the simplest way to fill your memory from outside.</p>
''', kw=['Bean Validation', 'Jakarta Validation', 'Hibernate Validator', 'spring-boot-starter-validation', '@Valid', '@NotNull', '@NotEmpty', '@NotBlank', '@Size', '@Min', '@Max', '@Email', '@Pattern', '@FutureOrPresent', 'null is valid', 'MethodArgumentNotValidException', 'forgot @Valid']),
    part('nested', '📦', 'Orders inside orders: lists, objects and parameters', '''
<p>A customs officer opens a crate. The label on the crate is correct. Inside are ten boxes, and each has a label too. If his instruction says check the crate, he reads one label and waves it through. If it says check the crate and look into each box, he reads eleven. Nobody would call the first officer lazy. He did what the instruction said.</p>
<p>JSON is often such a crate. An order has an address and a list of lines, and each line has a dish and a quantity. In Java this is a record that contains other records. The validator checks the outer one and stops there, unless you tell it at the place in question to go deeper. The instruction to look inside is again <code>@Valid</code>. Going from an object into the objects it contains is called <b>cascading</b>. The comparison has a limit. An officer who walks past ten closed boxes would at least mention them. The validator says nothing about a box it did not open, neither in the answer nor in the log.</p>
<h3>Three places for a rule in a list</h3>
<p>Read the type <code>@NotEmpty List&lt;@Valid Line&gt; lines</code> slowly, since each word has its place. <code>@NotEmpty</code> stands before the list and is about the list. An order without lines is refused. <code>@Valid</code> stands inside the angle brackets and is about each element. The rules of <code>Line</code> are checked once for each line. The third form is a constraint inside the brackets, as in <code>List&lt;@Size(max = 10) String&gt;</code>, for elements that are plain values and have no rules of their own.</p>
<p>The order in the next run has a wrong postal code, since an Indian PIN has six digits and does not begin with zero. Its second line has no dish and a quantity of zero, and the note is too long. So four rules are broken at three depths. For this lesson the service is told to list the broken rules in its answer, and <code>jq</code> picks the name of the field and the message out of the JSON.</p>
[[nested]]
<p>Look at the names of the fields. <code>address.pin</code> has a dot, because the value sits inside the address. <code>lines[1].quantity</code> has a number in brackets, and since counting begins at zero, it means the second line. Such a path is what a phone app needs to paint the right box red. Do not rely on the order of the entries. The validator collects them in a set, and another run may list them differently.</p>
<p>The last two calls show a rule on a plain parameter. <code>?size=50</code> is fine and <code>?size=5000</code> is refused with 400, so nobody can ask for the whole table in one page. Here the constraint stands directly on the parameter and no <code>@Valid</code> is needed. Spring sees at the start that the method has such constraints and checks them on each call. Older tutorials add <code>@Validated</code> on the controller class for this. Since Spring Framework 6.1 that is no longer necessary.</p>
<h3>Walk through the crate</h3>
<p>In the animation you decide which boxes the officer is told to open. Switch off the word on the list and count what is still found.</p>
<div class="viz" data-viz="jcascade"></div>
<p>The mistakes did not go away. Only the finding of them did. Whatever lies below a closed box is treated as correct, and the more deeply your data is nested, the more boxes there are to forget. The real program behaves in the same way. This is the same order, sent to a version in which the two inner <code>@Valid</code> were removed.</p>
[[nested0]]
<p>Of the four mistakes one is left, the note, because its rule stands on the elements themselves and needs no step into another record. A quantity of zero and a line without a dish would have gone to the kitchen. In a code review look for this pattern: a record type as a field, or a list of records, without the word <code>@Valid</code>.</p>
<h3>Messages in the language of the guest</h3>
<p>Nobody in our code wrote must not be blank. Hibernate Validator brings these texts and translations of them. Spring reads the header <code>Accept-Language</code> of the request and picks the matching one. The same wrong order, first from a German client and then from a Hindi one:</p>
[[lang]]
<p>The German client got German sentences. For Hindi there is no translation in the library, so the default was used, which is English on this server. You can bring your own texts. Put a file named <code>ValidationMessages.properties</code> into the resources, with one file for each language, such as <code>ValidationMessages_hi.properties</code>, and write the key in curly brackets as the message: <code>@NotBlank(message = "{booking.name.missing}")</code>.</p>
<p>Think before you do so. The messages of an interface are read by programs and by the people who write these programs. Many teams keep the server messages in English for developers, and let the app write the sentence for the guest. It knows the field, the rule and the tone of the rest of the screen. Translate on the server when the server also makes the page.</p>
<h3>Under the surface, and what a deep check costs</h3>
<p>When the validator meets a class for the first time, it reads all annotations and keeps a description of them. Later checks use this description, so the cost for each request is a walk over the values. A list with 1,000 lines and two rules each takes 2,000 small comparisons, which is still far cheaper than reading the JSON. The danger is not one list but a list without an end. <code>@Size(max = 200)</code> on the list itself limits the work before the elements are looked at by your code. The JSON has already been read completely by then, so a limit for the size of the whole request belongs in front of the application, for example in the gateway.</p>
<p>A common wrong belief is that <code>@Valid</code> on the controller parameter covers everything below it. It covers one record. Each step down needs its own permission, and that is a good default for records that point to each other in circles, but a poor surprise for an order with lines.</p>
''', kw=['nested validation', 'cascading', '@Valid on a list', 'List<@Valid Line>', 'container element constraints', 'validate request parameter', '@RequestParam @Min', 'HandlerMethodValidationException', 'field path', 'lines[1].quantity', 'Accept-Language', 'ValidationMessages.properties', 'include-binding-errors']),
    part('own', '✏️', 'Rules of your own, and rules over two fields', '''
<p>A theatre sells tickets. That a ticket has a seat and a date is the same in every theatre of the world, and a printed form can say so. That there is no performance on Mondays is known only in this house. And that the return trip must come after the outward trip cannot be said about one box on the form at all. You need to look at two boxes together. So there are three kinds of rules: common ones, house rules and rules about how things fit together.</p>
<p>For the first kind the standard has ready made constraints. For the second you make your own annotation. For the third you put the rule on the whole form and not on a field. You could also check the last two with an if in the method. That works, and for a rule that is used in one place it is often the better choice. A house rule earns its own label when it appears on several forms, because then its name says more than its code.</p>
<h3>A label needs a reader</h3>
<p>A constraint of your own has two parts. The first is an annotation, here <code>@OpenDay</code>. Like every annotation it does nothing. The second is a class that implements <code>ConstraintValidator</code>, with one method that gets the value and says true or false. The annotation names the class, and so the library knows whom to ask. Three members are fixed by the standard: <code>message</code>, <code>groups</code> and <code>payload</code>. If one is missing, the check fails with an error as soon as it is used for the first time.</p>
<p>What makes this pleasant in Spring is the constructor of the validator. It asks for <code>OpeningHours</code>, a normal bean, and gets it. Hibernate Validator would create the class by itself with an empty constructor, but Boot has told it to let Spring do that. So a rule can use everything the application knows, for example a setting that names the closed day.</p>
[[own]]
<p>The first party is on 16 August 2027, which is a Monday, and it ends before it begins. Both rules reported. The first message comes from our annotation. The second party is one day later, from 19:00 to 21:30, and was accepted for 2 + 1 = 3 people. Then we started the same jar with <code>--booking.closed-on=tuesday</code>, and the party that had just been fine was refused. The rule is in the code, the day is in the settings.</p>
<p>Follow the first party through both checks. The validator class gets 2027-08-16 and asks <code>OpeningHours</code>. The weekday of this date is MONDAY, the closed day from the settings is MONDAY too, so <code>isOpen</code> returns false and the first message is written down. Then the method with the times is called. It asks whether 19:00 is after 20:00, the answer is false, and the second message joins the first. Neither check knows of the other, and the order in which they run does not matter.</p>
<h3>Comparing two fields</h3>
<p>For the times we used the short way. A method in the record, marked with <code>@AssertTrue</code>, may look at every field and returns whether they fit. Its name must begin with <code>is</code>, since the validator treats it like a property that can be read. Look at the first line of the condition. If one of the times is missing, the method returns true. That sounds wrong, but <code>@NotNull</code> on the fields has already complained. Without this line the comparison would throw a NullPointerException, and the client would get a 500 for a form that is only incomplete.</p>
<p>The short way has a flaw that you can see in the output. The field is called <code>timeInOrder</code>. No client has ever heard of such a field, and no app can paint it red. When this matters, write a constraint for the class. It gets the whole record and can say to which field the message belongs. One of the assignments at the end builds it.</p>
<h3>Where a rule may look, and where it should not</h3>
<p>Since a validator can have any bean, it is tempting to give it a repository and to write <code>@UniqueEmail</code>. Many tutorials do. Think of the three questions from the first part. Whether an address is free is a question about the world, and the answer can change in the moment between the check and the storing. Work it out with two guests.</p>
<ol>
<li>At 10:00:00.000 the request of Asha is checked. No guest has this address. The rule says yes.</li>
<li>At 10:00:00.005 a second request with the same address is checked. Asha is not stored yet. The rule says yes again.</li>
<li>At 10:00:00.020 the first is stored.</li>
<li>At 10:00:00.025 the second is stored. Now the address exists twice.</li>
</ol>
<p>A gap of 20 milliseconds was enough, and a double click on a button is all it takes to hit it. The rule looked right in every test, since tests send one request at a time. The cure is a unique constraint in the database, which looks and writes in one step, and an answer with 409 when it refuses. A validator that asks the database also costs a query for each check, even for forms that fail for another reason. So keep validators to things that are known without waiting.</p>
<h3>Never build the message from what the user sent</h3>
<p>One warning belongs here, because it is hard to see. A constraint may create its message by hand with <code>buildConstraintViolationWithTemplate</code>. The word template is meant literally. The library looks for expressions in this text and evaluates them. If you paste the value of the user into it, a stranger writes part of a small program that your server runs.</p>
<div class="scenario"><b>A real event</b><p>In 2020 the GitHub Security Lab reported exactly this for the framework Dropwizard, known as <a href="https://securitylab.github.com/advisories/GHSL-2020-030-dropwizard">CVE-2020-5245 and CVE-2020-11002</a>. The report says that whoever can bring data into the template can run arbitrary Java code, and it advises against putting checked values into error messages.</p></div>
<p>The rule that follows is simple. A message is a fixed text. It says what is wrong and never repeats the value. The client knows what it sent.</p>
<h3>When an if is enough</h3>
<p>An own constraint costs two files and a jump for the reader. If the rule belongs to one single use, for example that a voucher may only be used on the birthday, write it as an if in the service and throw an exception with a good name. It is tested like normal code and stands where the work is done. People sometimes believe that a clean project has all its rules in annotations. The form belongs there. What your business decides belongs in methods that somebody can read from top to bottom.</p>
''', kw=['custom constraint', 'ConstraintValidator', '@Constraint', 'cross field validation', '@AssertTrue', 'class level constraint', 'inject bean into validator', 'unique email validator', 'race condition', 'buildConstraintViolationWithTemplate', 'CVE-2020-5245', 'expression language injection', 'Dropwizard']),
    part('situations', '🔀', 'The same guest, two situations: groups or two forms', '''
<p>At the doctor a new patient fills in a sheet. Name, address, birthday, insurance, all required. The number of the patient file is left free, because the practice gives it out. Next year the same patient moves house. Now the sheet needs the file number first, and the name is only there to compare. The paper is the same, but what is required depends on why you are holding it.</p>
<p>Your service has the same two moments, creating and changing. On creation the id must be missing, because the server chooses it. On a change it must be there. If one record is used for both, its rules contradict each other. There are two ways out: teach the rules about situations, or print two forms. The standard offers the first under the name <b>groups</b>. Most teams do better with the second. To choose well you should see both.</p>
<h3>How a group works</h3>
<p>A group is an empty interface. It has no methods and is never implemented. It is a name that the compiler can check. Each constraint can say to which groups it belongs, and the one who starts the check says which group is wanted. Plain <code>@Valid</code> has no place for this choice, so Spring has its own label, <code>@Validated(OnCreate.class)</code>. It means the same as <code>@Valid</code>, plus the name of a group.</p>
<p>The guest form in the next program has an id, a name and points from a loyalty card. We create a guest who brings an id, then we change a guest who has neither an id nor a name. At last we create a guest with minus 50 points. The rule <code>@Min(0)</code> is right there on the field. Decide whether it will hold.</p>
[[groups]]
<p>The first two answers are as planned. On creation the id must be null, and on an update it must not be null and the name must not be blank. The third one is the trap. A guest with minus 50 points was created. The rule <code>@Min(0)</code> names no group, and a constraint without a group belongs to a group called <code>Default</code>. We asked for <code>OnCreate</code> and for nothing else. So the rule was skipped, without a word.</p>
<p>The animation lets you move the rules between groups and choose which group is checked. Put the points rule into the right group, and then try the other repair, which is to check two groups at once.</p>
<div class="viz" data-viz="jgroups"></div>
<p>A rule was used only when its group was among the ones that were asked for. There is no error for a rule that is never used, because from the outside it looks as if somebody wanted it so. There are two repairs. You can ask for both, <code>@Validated({OnCreate.class, Default.class})</code>, or you can let <code>OnCreate</code> extend <code>Default</code>, so that it includes the rules without a group. Both work as long as everybody on the team knows about it.</p>
<p>Take the guest with minus 50 points through the first repair. The controller now asks for two groups. <code>@Null</code> on the id belongs to OnCreate, it is read, and no id was sent, so it holds. <code>@NotBlank</code> on the name holds as well. <code>@Min(0)</code> belongs to Default, which is now on the list, so it is read, and -50 is below 0. One violation is enough for a 400. Nothing on the record was changed. Only the question was.</p>
<h3>Two forms</h3>
<p>Now the other way. Chapter 3 used one record for what comes in and one for what goes out. Take one more step and make one record for each use.</p>
[[twoforms]]
<p>Read them as a stranger would. A new guest has a name and points, and there is no id at all, so nobody can send one. For a change the id comes from the path of the request, <code>PUT /guests/7</code>, and the body holds what may be changed. No rule needs a condition. The generated description of the interface is right by itself, because it shows two forms and not one with eleven remarks. And the compiler helps. If code tries to read the id of a new guest, it does not compile.</p>
<p>The price is repetition. The name appears twice with the same constraints. This bothers programmers who have learned not to repeat themselves. But the two are equal by accident and not by nature. Next month a guest may change the name only with a proof, and then the forms differ. Repeating a rule that has one reason is a mistake. Repeating a line that has two reasons is not. If the rule itself is long, give it a name as your own constraint, <code>@GuestName</code>, and use the label in both.</p>
<h3>How to choose</h3>
<p>Begin with two records. Reach for groups when the same large object really passes several stages, such as a loan application that is saved as a draft, then submitted, then approved. A draft may have gaps, and each stage demands more. There the groups mirror something real, and twenty fields would have to be repeated otherwise. In all other cases the groups are a small language on top of your record, and each new reader has to learn it.</p>
<h3>A stage more: one after the other</h3>
<p>The standard can also put groups in an order, with <code>@GroupSequence</code>. The second group is checked only if the first had no violations. This is useful when a costly check should not run on a value that is empty anyway. For your clients it has a side effect. They no longer get all mistakes at once, but in rounds. After the first round is repaired, the second list appears, and people who fill in forms dislike nothing more.</p>
<h3>How such a gap is noticed</h3>
<p>A rule that is skipped makes no noise. No status, no log line, no exception. What helps is a test for each rule and each situation that sends the wrong value and expects a refusal. Count them. A form with 6 rules and 2 situations has 12 combinations, and if your tests cover 6, you know which half to look at. With two records the number of combinations drops, because each form has only its own rules. That may be the best argument for them.</p>
''', kw=['validation groups', '@Validated', 'Default group', '@GroupSequence', 'create and update', 'separate DTOs', 'two records', 'NewGuest', 'PUT id in path', 'optional on create', 'partial validation']),
    part('answers', '📮', 'From exception to answer: one place for all errors', '''
<p>A large company gets hundreds of complaints a day. If each department answers its own, one customer gets a form letter, the next a phone call and the third a copy of an internal note that was never meant for him. So the company opens a mail room. Every department sends its trouble there with a short remark about what happened. The mail room writes all the letters, in one form, with a reference number, and it knows what must not leave the house.</p>
<p>In a Spring application the trouble is an <b>exception</b>, and the mail room is a class marked <code>@RestControllerAdvice</code>. Your services throw exceptions with good names and know nothing of status codes. The advice translates them. In one way it is better than a mail room. It cannot be bypassed, because every exception that leaves a controller passes through Spring anyway.</p>
<h3>Why not catch it in the controller</h3>
<p>The first idea is a try and catch in each method. With 40 endpoints and 4 kinds of trouble that is 160 catch blocks. They are written by different people on different days, so some return a text, some a map, and one returns 200 with the word error in it. A client that uses ten of your addresses has to handle ten shapes. We want the opposite, that the shape of an error does not depend on where it happened. So the knowledge has to sit in one place, and the exceptions have to find it.</p>
<h3>A shape everybody knows</h3>
<p>For the shape there is a standard, <a href="https://www.rfc-editor.org/rfc/rfc9457.html">RFC 9457 of July 2023</a>. It names five members. <code>type</code> is an address that identifies the kind of problem, and programs should decide by it. <code>title</code> is a short name of the kind, the same each time. <code>status</code> repeats the HTTP status. <code>detail</code> is a sentence about this one case, and it should help the client to repair it. <code>instance</code> names this one occurrence. If <code>type</code> is missing, the problem means no more than its status says. You may add members of your own. Spring has the class <code>ProblemDetail</code> for this, and the content type is <code>application/problem+json</code>.</p>
<h3>The mail room in code</h3>
<p>Our advice has three methods. The first improves the answer for a form with wrong fields. The second translates an exception of our own business. The third is the net for everything that nobody expected. It also extends a class of Spring that knows the errors of the framework. In the service itself there is a mistake on purpose: asking for the name on a day without a booking ends in a NullPointerException. Follow six requests: a bad form, a good one, the same good one again, a word that is not a date, an unknown address, and the hidden mistake.</p>
[[advice]]
<p>The <b>first</b> answer is what we have been waiting for. Four fields need a change, and each is named with its message. An app can now mark all four boxes in one go. The rejected values are not in it, and we left them out on purpose.</p>
<p>The <b>second</b> request got 201 and the <b>third</b>, the same again, 409. Compare the two refusals. The form was perfect both times. The type <code>https://example.com/problems/house-full</code> tells a program precisely what happened, so it can offer another day. It does not have to understand the English sentence. Behind the address you should put a page that explains the problem, but it works as a name even without one. <code>Tables</code> knows nothing of all this. It only throws <code>HouseFullException</code>.</p>
<p>The <b>fourth</b> and <b>fifth</b> were not handled by us at all. The parent class turned them into the same shape, 400 for a word that is not a day and 404 for an unknown address. Without this parent, our net for all exceptions would have caught them, and every wrong address would have become a 500. This is a common accident when somebody adds a handler for <code>Exception</code> and forgets the rest.</p>
<p>The <b>sixth</b> is the hidden mistake. The client reads that something went wrong and gets a ticket number. The log has the same number, the kind of the exception and the line in <code>Tables</code> where it happened. A person in support can search for the number and be at the right place in a minute. RFC 9457 asks for exactly this caution. Problem details should not expose the inside of the program, and it names a stack dump as an example.</p>
<h3>Who answers when several could</h3>
<p>A NullPointerException is a RuntimeException, and that is an Exception. If there are handlers for two of them, which one runs? Choose an exception in the animation, switch handlers on and off, and watch the search.</p>
<div class="viz" data-viz="jadvice"></div>
<p>The closest type won. A handler for the exact class is distance 0, for the parent distance 1, and so on. The order of the methods in the file does not matter. If no handler fits, Spring asks its older helpers, and at last Boot writes the plain body with timestamp and path that you have seen before. When there are several advice classes, the order of the classes comes first, and only within one class the closest type decides. So an advice that is meant as the last net should carry <code>@Order(Ordered.LOWEST_PRECEDENCE)</code> or be the only one.</p>
<h3>What the advice cannot see</h3>
<p>The mail room is inside the building. An exception that is thrown in a filter, before the request reaches the DispatcherServlet, never comes here. Spring Security works in filters, and that is why its 401 and 403 need their own setting, which chapter 7 shows. The second blind spot is an answer that has already begun. When half of a large list has been sent and then the database fails, the status 200 is long gone. No advice can take it back.</p>
<h3>What it costs</h3>
<p>For a small internal tool the setting <code>spring.mvc.problemdetails.enabled=true</code> is enough. It gives the errors of the framework this shape without any class. Write an advice as soon as you have exceptions of your own. And watch the net. It makes a program look calm that is not. If you count only broken connections and not the number of 500 answers, a mistake can hide behind polite sentences for weeks. The line with <code>log.error</code> is not decoration. Without it the net swallows the only trace.</p>
''', kw=['@RestControllerAdvice', '@ControllerAdvice', '@ExceptionHandler', 'ProblemDetail', 'RFC 9457', 'application/problem+json', 'ResponseEntityExceptionHandler', 'handleMethodArgumentNotValid', '409 Conflict', 'global exception handler', 'stack trace leak', 'error id', 'exception in filter', 'spring.mvc.problemdetails.enabled']),
    part('inside', '🏠', 'Checks where no browser is involved: services and settings', '''
<p>A bakery checks every guest at the shop door. At five in the morning, though, the flour comes through the back door, and nobody stands there. One day the truck brings sugar in flour sacks. The guard at the front did nothing wrong. He guards the front.</p>
<p>A service has back doors as well. A job reads a file at night. A message arrives from a queue. An administrator starts an import. The settings themselves come in from outside too, since somebody typed them on a server at half past six in the evening. None of this passes a controller, and so none of it is seen by the <code>@Valid</code> in the controller. The same small print can be used at these doors, only the clerk is called in another way.</p>
<h3>Rules on a service</h3>
<p>Write <code>@Validated</code> on the class and constraints on the parameters. When the container sees the label, it puts a proxy in front of the bean, the assistant from chapter 2, who checks the parameters before she passes the call on. If something is wrong, she throws a <code>ConstraintViolationException</code> and the method does not run. In the next program a job calls a service that issues vouchers. The first call is fine. The second has a negative amount and a guest without a name. The third takes a detour through a method of the same class.</p>
[[inside]]
<p>Line 1 is the normal case. The two lines with number 2 are the refusal. The path begins with the name of the method, <code>issue.rupees</code>, and goes into the record with <code>issue.guest.name</code>. Now line 3. A voucher over -500 rupees was issued, and once more on top. <code>issueTwice</code> has no constraints on its parameters, so the assistant let it pass. Then it called <code>issue</code> on itself. The manager wrote a note to himself, and the assistant never saw it. This is the self call again, and it applies to validation exactly as it applies to transactions.</p>
<p>Walk through line 3 step by step.</p>
<ol>
<li>The job calls <code>issueTwice(-500, guest)</code> on the proxy.</li>
<li>The proxy looks for constraints on this method and finds none.</li>
<li>The real object runs <code>issueTwice</code> and calls <code>this.issue(-500, guest)</code>.</li>
<li><code>this</code> is the real object. The proxy is not on the way, so <code>@Positive</code> is never read.</li>
</ol>
<p>The cure is to put the constraints on every method that others may call. A public method is a door, and each door needs its own small print.</p>
<p>If your service has an interface, write the constraints on the interface and not on the class that implements it. The standard forbids an implementation to add demands of its own, and Hibernate Validator throws a <code>ConstraintDeclarationException</code> when you try. The reason is fair. A caller sees only the interface. If the class behind it were stricter than the promise in front, a caller who kept to every written rule could still be refused.</p>
<h3>The wrong status by accident</h3>
<p>There is a second trap for those who call such a service from a controller. A <code>ConstraintViolationException</code> does not mean 400 to Spring. It comes from the inside, and so it is treated like any other unexpected exception and gives 500. That is mostly right. If the controller has checked the form and the service still refuses, then your own code has passed on something wrong, and this is a mistake of the server. Do not hide it with a handler that turns it into a 400. Repair the controller.</p>
<h3>Checking where you want to</h3>
<p>Sometimes no annotation fits, for example when a file has 5,000 rows and three bad ones should not stop the rest. Then ask the clerk yourself. The bean <code>jakarta.validation.Validator</code> is there as soon as the starter is. <code>validator.validate(row)</code> returns a set of violations. It throws nothing, and an empty set means that all is well. You decide what to do with a bad row: write it into a second file with the reasons, and go on.</p>
<p>Compare the two ways with the numbers of this file. With an exception at the first bad row, a mistake in row 12 leaves 11 rows stored and 4,988 rows never looked at. Somebody repairs row 12, starts again and stops at the next mistake, and has to take care that the first 11 rows are not stored twice. With your own call to the validator, one run stores 4,997 rows and writes 3 rows with their reasons into the second file. The person who gets this file can repair all three before lunch.</p>
<h3>Settings are input too</h3>
<p>Now the back door that is opened most often. A wrong setting is a quiet guest. A pool size of zero, an address with a typing mistake, a missing key. The application starts, the check mark turns green, and the first customer who needs that part finds the mistake. We want the start to fail at once, with a message that names the setting. For this, group the settings in a record, put <code>@ConfigurationProperties</code> on it and add the same constraints as before.</p>
[[settings]]
<p>The program did not start. The message names both settings, the value that was found and the broken rule. The complete report on your screen also gives the file, the line and the column. Compare this with the mail from a customer that you would have got otherwise. Then the same jar was started with two better values, and it came up. The words <b>fail fast</b> are used for this habit: if something must go wrong, let it go wrong early, loudly and in front of the person who can repair it.</p>
<p>There is a benefit in the background. When such a program is rolled out to several machines one after the other, the first copy refuses to start, the platform stops the rollout, and the old copies go on serving. A wrong value costs you a red line on a screen and not an evening.</p>
<h3>How much checking is enough</h3>
<p>If each layer checks everything, the same rule is written four times, and every change has to find all four. If only the controller checks, the back doors are open. A useful habit is to check the form once at each door through which data enters, to let the types carry the result further, and to let the database guard what must never be broken. A type can carry a lot. A record <code>Rupees</code> whose constructor refuses negative numbers needs no annotation at all, and wherever you meet a <code>Rupees</code>, you know that it is fine.</p>
<p>That is also the answer to the belief that validation is a matter for the web layer. It is a matter for each border, and the web is only the busiest of them.</p>
''', kw=['@Validated on a service', 'method validation', 'ConstraintViolationException', 'self invocation', 'programmatic validation', 'jakarta.validation.Validator', '@ConfigurationProperties validation', 'fail fast', 'configuration validation', 'APPLICATION FAILED TO START', 'batch import', 'value object', 'compact constructor']),
    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>In this lab you build the booking service, attack it with bad forms and give it answers that a stranger could work with. Plan about 50 minutes, with one terminal for the server and one for curl. You need JDK 25, curl and jq. If the first two are missing, chapter 1 shows how to install them on Windows, macOS and Linux. For jq use <code>winget install jqlang.jq</code>, <code>brew install jq</code> or <code>sudo apt install jq</code>.</p>
<div class="lab"><p><b>Lab: a desk that explains itself.</b></p>
<ol>
<li>Generate a project at start.spring.io with Spring Web and Validation, artifact <code>booking</code>, Java 25. Copy BookingRequest without constraints and BookingController from the first part.</li>
<li>Send the request with minus three guests and note the deposit.</li>
<li>Add the constraints, but not yet <code>@Valid</code>. Send the same request again. Then add <code>@Valid</code> and send it a third time.</li>
<li>Find the line in the log that names the broken rules. Count them.</li>
<li>Add ErrorAnswers with the first method only, and compare the answer with the one before.</li>
<li>Add Tables and HouseFullException. Book the same day twice and get a 409.</li>
<li>Ask for a day that nobody has booked. Find the ticket number of the answer in the log.</li>
<li>Remove <code>extends ResponseEntityExceptionHandler</code> together with the first method, and call an address that does not exist. Explain the status that you get.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. The programs in the solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Name the constraint or constraints for each field: a nickname that may be missing but must have 3 to 20 characters if it is there, a rating from 1 to 5, a list of at least one and at most ten tags, a birthday.
<details class="sol"><summary>Solution</summary><p><code>@Size(min = 3, max = 20) String nickname</code> is enough, because null passes. Adding <code>@NotBlank</code> is tempting and would make the field required. The rating is <code>@Min(1) @Max(5) int rating</code>. The tags are <code>@NotEmpty @Size(max = 10) List&lt;@NotBlank @Size(max = 30) String&gt; tags</code>, with rules for the list and for each tag. The birthday is <code>@NotNull @Past LocalDate</code>. If you leave out <code>@NotNull</code>, a missing birthday is accepted.</p></details></div>
<div><b class="lv">Medium</b>Make the email required, with a message of your own, and let a missing number of guests appear in the list of errors like every other mistake.
<details class="sol"><summary>Solution</summary>[[sol-need]]<p>With <code>Integer</code> the record can be built although the number is missing, so the validator gets its turn and reports it together with the email. With <code>int</code> Jackson stops first, and the client learns only one thing. The second request shows how little <code>@Email</code> demands. <code>ravi@example</code> was accepted.</p></details></div>
<div><b class="lv">Medium</b>A colleague adds a handler for <code>Exception</code> that returns 500. Since then every wrong address gives 500 and no longer 404. Explain it and name two repairs.
<details class="sol"><summary>Solution</summary><p>An unknown address also ends in an exception, <code>NoResourceFoundException</code>. Before the change Spring's own helper answered it with 404. Handlers in an advice are asked before that helper, and <code>Exception</code> fits everything. The best repair is to extend <code>ResponseEntityExceptionHandler</code>, which has closer handlers for all exceptions of the framework, and the closest one wins. The other is to handle only the exceptions you know and to leave the rest to Boot. It is tempting to add one more handler for the 404 alone. Then 405, 406 and 415 are still wrong, and you will notice them one after the other.</p></details></div>
<div><b class="lv">Hard</b>Replace the method with <code>@AssertTrue</code> by a constraint on the class, so that the message appears at the field <code>until</code>.
<details class="sol"><summary>Solution</summary>[[sol-times]]<p>The annotation has the target TYPE and stands above the record. The validator gets the whole record. It switches off the normal violation, which would have no field name, and creates one that points to <code>until</code>. The template it uses is the fixed text of the annotation and never a value from the client. The check for null comes first, since a missing time is the business of <code>@NotNull</code>.</p></details></div>
<div><b class="lv">Hard</b>A sign up form must refuse an email address that already exists. Describe where each part of the check belongs and which status the client gets.
<details class="sol"><summary>Solution</summary><p>The form is checked in the controller with <code>@NotBlank</code>, <code>@Email</code> and <code>@Size</code>, and a failure gives 400. Whether the address is taken is decided by a unique constraint in the database. The service tries to store the guest, catches the exception that reports the duplicate, and throws <code>EmailTakenException</code>, which the advice turns into 409. A query before storing may be added to give a friendly answer early, but it is only a convenience, because two requests can pass it together. For a public sign up form there is one more thought. The answer that an address exists tells a stranger who is your customer. Many services therefore answer the same in both cases and send an email to the address.</p></details></div>
</div>
''', kw=['validation lab', 'assignments', 'solutions', 'exercise', 'jq', 'NoResourceFoundException', 'email already taken']),
]
CODES['twoforms'] = show('''public record NewGuest(@NotBlank @Size(max = 40) String name,
                       @Min(0) int points) {}

public record GuestChange(@NotBlank @Size(max = 40) String name) {}

@PostMapping("/guests")
public Guest create(@Valid @RequestBody NewGuest guest) { ... }

@PutMapping("/guests/{id}")
public Guest change(@PathVariable long id, @Valid @RequestBody GuestChange change) { ... }''', 'One record for each use', note='A sketch, not run on this page', result='The path names the guest, the body holds only what may change.')

INFO = {'title': 'The clerk at the desk', 'panels': [
    panel([['e', '🛂'], ['t', '-3 guests x 200 = -600', {'b': 1, 'size': 10}]], 'Never trust', 'A type is not a meaning.', 'Check at every door.'),
    panel([['e', '📋'], ['t', '@Valid + @NotBlank', {'b': 1, 'size': 11}]], 'Small print', 'Rules stand on the record.', '@Valid wakes the clerk.'),
    panel([['e', '📦'], ['t', 'List<@Valid Line>', {'b': 1, 'size': 11}]], 'Look inside', 'Each level needs @Valid.', 'Closed boxes pass.'),
    panel([['e', '📮'], ['t', '400 form, 409 world', {'b': 1, 'size': 10}]], 'One mail room', 'Advice writes every letter.', 'The stack stays in the log.')],
    'remember': 'Put the rules on the record and wake them with @Valid, once for each level. Null passes almost every rule, so say separately what must be there. Answer a broken form with 400 and all its fields, a clash with the world with 409, and an unknown failure with 500 and a number that is also in the log. Services, imports and settings are doors too.'}

REAL = [
    ['🧾', 'CrowdStrike, 19 July 2024', 'A rule file defined 21 inputs, the code supplied 20, and the checking program expected 21, so it let the file pass. Windows machines crashed around the world. <a href="https://crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf">Root cause analysis</a>'],
    ['🧨', 'Dropwizard, 2020', 'Checked values were pasted into the text of an error message, and the library evaluated expressions in it. A stranger could run code. <a href="https://securitylab.github.com/advisories/GHSL-2020-030-dropwizard">GitHub Security Lab</a>'],
    ['📄', 'RFC 9457, July 2023', 'The standard form for errors in HTTP interfaces replaced RFC 7807. Spring has the class ProblemDetail for it. <a href="https://www.rfc-editor.org/rfc/rfc9457.html">RFC 9457</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to validation and errors. You will put rules on a form, and give wrong requests an answer that helps.',
        'Validation और errors में स्वागत है। हम form पर नियम लगाएँगे और गलत requests को काम का जवाब देंगे।',
        'Validation ಮತ್ತು errors ಗೆ ಸ್ವಾಗತ. Form ಮೇಲೆ ನಿಯಮಗಳನ್ನು ಹಾಕೋಣ.',
        'Validation ଓ errors କୁ ସ୍ୱାଗତ। Form ଉପରେ ନିୟମ ଲଗାଇବା।',
        'مرحبًا بك في التحقق من البيانات والأخطاء. سنضع قواعد على النموذج ونعطي الطلب الخاطئ إجابة مفيدة.',
        'Willkommen zu Prüfung und Fehlern. Wir schreiben Regeln auf ein Formular und geben falschen Anfragen eine hilfreiche Antwort.'),
    say('border', 'The border', 'A type says what kind of thing a value is, not whether it makes sense. Minus three guests is a perfect integer.',
        'Type बताता है कि value किस तरह की है, यह नहीं कि वह सही है। माइनस तीन मेहमान भी एक integer है।',
        'Type ಮೌಲ್ಯದ ಬಗೆಯನ್ನು ಹೇಳುತ್ತದೆ, ಅರ್ಥವನ್ನು ಅಲ್ಲ.',
        'Type କେବଳ ପ୍ରକାର କହେ, ଅର୍ଥ ନୁହେଁ।',
        'النوع يخبرك بصنف القيمة لا بمعناها، فناقص ثلاثة ضيوف عدد صحيح سليم.',
        'Ein Typ sagt, was für ein Ding ein Wert ist, nicht ob er Sinn ergibt. Minus drei Gäste sind ein gültiger int.'),
    say('rules', 'Rules', 'Write the rules on the record, and wake them with the word Valid. Null passes almost every rule.',
        'नियम record पर लिखिए और Valid शब्द से उन्हें जगाइए। Null लगभग हर नियम से निकल जाता है।',
        'ನಿಯಮಗಳನ್ನು record ಮೇಲೆ ಬರೆಯಿರಿ, Valid ಅವನ್ನು ಎಬ್ಬಿಸುತ್ತದೆ.',
        'ନିୟମ record ଉପରେ ଲେଖନ୍ତୁ, Valid ତାକୁ ଜଗାଏ।',
        'اكتب القواعد على السجل وأيقظها بكلمة Valid، وتذكر أن null يمر من معظم القواعد.',
        'Schreibe die Regeln an den Record und wecke sie mit Valid. Null besteht fast jede Regel.'),
    say('nested', 'Inside the crate', 'The validator does not open inner boxes by itself. Each list and each inner record needs its own Valid.',
        'Validator अंदर के डिब्बे खुद नहीं खोलता। हर list और अंदर के record को अपना Valid चाहिए।',
        'ಒಳಗಿನ ಪ್ರತಿ record ಗೆ ತನ್ನದೇ Valid ಬೇಕು.',
        'ଭିତରର ପ୍ରତି record ପାଇଁ ନିଜର Valid ଦରକାର।',
        'لا يفتح المدقق الصناديق الداخلية من تلقاء نفسه، فكل قائمة وكل سجل داخلي يحتاج إلى Valid خاصة به.',
        'Der Prüfer öffnet innere Kisten nicht von selbst. Jede Liste und jeder innere Record braucht sein eigenes Valid.'),
    say('own', 'Your own rules', 'A house rule becomes an annotation with a small validator class. Leave questions about other data to the database.',
        'घर का नियम एक annotation और एक छोटी validator class बनता है। दूसरी data के सवाल database पर छोड़िए।',
        'ಮನೆಯ ನಿಯಮ ಒಂದು annotation ಆಗುತ್ತದೆ.',
        'ଘରର ନିୟମ ଗୋଟିଏ annotation ହୁଏ।',
        'تصبح قاعدة البيت وسمًا مع صنف صغير للتحقق، واترك الأسئلة عن البيانات الأخرى لقاعدة البيانات.',
        'Eine Hausregel wird zu einer Annotation mit einer kleinen Prüfklasse. Fragen zu anderen Daten gehören in die Datenbank.'),
    say('situations', 'Two situations', 'A rule without a group is skipped when you ask for a group. Two small records are usually the better answer.',
        'जिस नियम का group नहीं है, वह group माँगने पर छूट जाता है। अक्सर दो छोटे records बेहतर हैं।',
        'ಎರಡು ಚಿಕ್ಕ records ಸಾಮಾನ್ಯವಾಗಿ ಉತ್ತಮ.',
        'ଦୁଇଟି ଛୋଟ records ସାଧାରଣତଃ ଭଲ।',
        'القاعدة التي لا تنتمي إلى مجموعة تُهمل عندما تطلب مجموعة محددة، وغالبًا يكون سجلان صغيران أفضل.',
        'Eine Regel ohne Gruppe wird übersprungen, wenn du eine Gruppe verlangst. Zwei kleine Records sind meist besser.'),
    say('answers', 'Answers', 'One advice class turns every exception into the same kind of answer. The client gets help, the log gets the details.',
        'एक advice class हर exception को एक ही तरह के जवाब में बदलती है। Client को मदद और log को पूरी जानकारी मिलती है।',
        'ಒಂದು advice class ಎಲ್ಲಾ exceptions ಗೆ ಉತ್ತರ ಬರೆಯುತ್ತದೆ.',
        'ଗୋଟିଏ advice class ସବୁ exceptions ର ଉତ୍ତର ଲେଖେ।',
        'صنف واحد يحول كل استثناء إلى إجابة من الشكل نفسه، فالعميل يحصل على المساعدة والسجل على التفاصيل.',
        'Eine Advice Klasse macht aus jeder Exception dieselbe Art von Antwort. Der Client bekommt Hilfe, das Log die Einzelheiten.'),
    say('inside', 'Back doors', 'Jobs, messages and settings come in through back doors. Put the same rules there, and let a wrong setting stop the start.',
        'Jobs, messages और settings पीछे के दरवाज़े से आते हैं। वहाँ भी वही नियम लगाइए।',
        'ಹಿಂದಿನ ಬಾಗಿಲಿಗೂ ಅದೇ ನಿಯಮಗಳನ್ನು ಹಾಕಿ.',
        'ପଛ ଦୁଆରରେ ମଧ୍ୟ ସେହି ନିୟମ ଲଗାନ୍ତୁ।',
        'تدخل المهام والرسائل والإعدادات من الأبواب الخلفية، فضع القواعد نفسها هناك ودع الإعداد الخاطئ يوقف التشغيل.',
        'Jobs, Nachrichten und Einstellungen kommen durch die Hintertür. Setze dort dieselben Regeln.'),
    say('lab', 'Lab', 'Build the booking desk, send it bad forms, and make its answers useful.',
        'Booking desk बनाइए, गलत forms भेजिए और जवाब को उपयोगी बनाइए।',
        'Booking desk ಮಾಡಿ, ತಪ್ಪು forms ಕಳುಹಿಸಿ.',
        'Booking desk ବନାନ୍ତୁ, ଭୁଲ forms ପଠାନ୍ତୁ।',
        'ابنِ مكتب الحجز، وأرسل إليه نماذج خاطئة، واجعل إجاباته مفيدة.',
        'Baue den Buchungstisch, schicke ihm schlechte Formulare und mache seine Antworten nützlich.'),
]

QUIZ = spread([
    quiz('e', 'A record has @Min(1) on guests, but a request with -3 is accepted. What is the most likely cause?', ['@Valid is missing on the controller parameter', '-3 is not an int', '@Min works only for text', 'Jackson changed the number'], 0, 'Who wakes the clerk?', 'Constraints are labels, and @Valid is what makes Spring call the validator. Minus three is a normal int, so the type does not help. @Min is made for numbers, and Jackson passes on the number as it was sent.'),
    quiz('e', 'Which constraint refuses a name that consists of three spaces?', ['@NotBlank', '@NotNull', '@NotEmpty', '@Size(min = 1)'], 0, 'Spaces are characters too.', 'Only @NotBlank asks for a visible character. Three spaces are not null, they are not empty, and their size is 3, so the other three are satisfied.'),
    quiz('e', 'The phone app already checks the form. Why check again in the service?', ['Anybody can send a request without the app', 'The app is always slower', 'Spring demands it', 'It is not needed'], 0, 'Think of curl.', 'A check in the app helps the user, but the service cannot know who sent the request. Spring demands nothing, and a service without checks starts happily. That is the danger.'),
    quiz('e', 'A field has only @Email. The request leaves it out. What happens?', ['It is accepted, because null passes @Email', 'It is refused with 400', 'It becomes an empty text', 'The app fails with 500'], 0, 'May and must are two questions.', 'Nearly all constraints accept null, so that optional fields can have rules. Add @NotBlank when the field must be there. The value stays null and does not turn into an empty text.'),
    quiz('m', 'An order has List<Line> lines, and Line has constraints. The controller parameter has @Valid. A line with quantity 0 is accepted. Why?', ['The list needs @Valid inside the brackets, List<@Valid Line>', 'Constraints do not work in lists', 'Quantity 0 is allowed by @Min(1)', 'The list is too short'], 0, 'Which boxes was the officer told to open?', '@Valid on the parameter covers one record. For each level below it, you must say so again. Constraints work well in lists, and @Min(1) refuses 0 as soon as it is asked.'),
    quiz('m', 'All tables on a day are taken. The form was correct. Which status fits best?', ['409 Conflict', '400 Bad Request', '500 Internal Server Error', '200 with an error text'], 0, 'Who has to change something?', 'The form needs no repair, the state of the world is against it, and that is 409. 400 would send the client looking for a mistake that is not there. 500 would report a broken server, and 200 hides the refusal from every program.'),
    quiz('m', 'Two handlers exist, for RuntimeException and for Exception. A NullPointerException is thrown. Which runs?', ['The one for RuntimeException, the closest type', 'The one for Exception', 'Both, one after the other', 'The one that stands first in the file'], 0, 'Count the steps up to the parent.', 'NullPointerException is one step below RuntimeException and two below Exception. The shorter distance wins. Only one handler runs, and the order in the file plays no role.'),
    quiz('m', 'Why should an answer with status 500 not contain the text of the exception?', ['It may reveal the inside of the program, such as class names or queries', 'JSON cannot hold it', 'Clients would ignore the status', 'It makes the answer too slow'], 0, 'Who else reads the answer?', 'An unexpected exception carries words that nobody chose for strangers. Write it into the log and give the client a number to quote. JSON could hold it easily, and that is why it happens so often.'),
    quiz('h', 'A form is checked with @Validated(OnCreate.class). A field has @Min(0) without a group. Is the rule checked?', ['No, it belongs to the group Default, which was not asked for', 'Yes, rules without a group are always checked', 'Yes, but only as a warning', 'The app does not start'], 0, 'minus 50 points were accepted.', 'A constraint without a group is a member of Default. It feels natural that such a rule should always hold, and that is why this gap is found so late. There is neither a warning nor an error.'),
    quiz('h', 'Why is a validator @UniqueEmail that asks the database not enough?', ['Two requests can both pass the check before either is stored', 'Validators cannot use beans', 'Emails are never unique', 'The database is asked twice'], 0, 'Look, then write.', 'Between the look and the write there is a gap. Only a unique constraint in the database does both in one step. Validators can use beans, which is what makes this idea so tempting.'),
    quiz('h', 'A service bean has @Validated and a constraint on issue(). The method issueTwice() of the same class calls issue(). Is the constraint checked?', ['No, the call does not pass the proxy', 'Yes, on every call', 'Only the first time', 'It gives a compile error'], 0, 'A note to himself.', 'The check lives in the proxy in front of the bean. A call through this goes from the real object to itself. The compiler sees nothing wrong with it.'),
    quiz('h', 'What is the danger in buildConstraintViolationWithTemplate("bad value: " + value)?', ['The text is evaluated as a template, so the user could bring in an expression', 'The text gets too long', 'The message is not translated', 'It works only for text fields'], 0, 'The word template is meant literally.', 'Hibernate Validator looks for expressions in the template. A value from outside must never become part of it. A long or an untranslated message would only be a blemish.'),
])

CALC = [
    calc('e', 'The deposit is 200 rupees for each guest. A service without checks books -7 guests. What is the deposit in rupees?', '-1400', 'Multiply as the program does.', ['<span class="eq">-7 × 200 = -1400</span>', 'The program would owe the stranger 1,400 rupees.']),
    calc('e', 'An order record has 3 rules of its own. Each of its 8 lines has 2 rules. How many checks run if every level has @Valid?', '19', 'The order once, the lines eight times.', ['<span class="eq">8 × 2 = 16</span>', '<span class="eq">16 + 3 = 19</span>']),
    calc('m', 'The same order, but the @Valid inside the list is missing. How many of the 19 checks run?', '3', 'The boxes stay closed.', ['Only the rules of the order itself are read.', '<span class="eq">19 − 16 = 3</span>']),
    calc('m', 'A service has 40 endpoints and 4 kinds of failure. How many catch blocks does one advice class with 4 handlers save?', '156', 'Every endpoint with every kind, minus the four handlers.', ['<span class="eq">40 × 4 = 160</span>', '<span class="eq">160 − 4 = 156</span>']),
    calc('m', 'A form has 6 rules and is used in 2 situations with groups. How many combinations of rule and situation should be tested?', '12', 'Each rule in each situation.', ['<span class="eq">6 × 2 = 12</span>', 'A rule that should be skipped in a situation deserves a test too.']),
    calc('h', 'A check for a free address and the storing lie 20 ms apart. A user double clicks, and the second request arrives 15 ms after the first. Both checks take no time. How many ms before the storing of the first does the second check run?', '5', 'Draw both on one line.', ['The first is stored at 20 ms, the second checks at 15 ms.', '<span class="eq">20 − 15 = 5</span>', 'So both see a free address.']),
    calc('h', 'A person fills in a form with 5 mistakes. Each round trip takes 8 seconds with thinking. How many seconds are saved if all mistakes are reported at once and not one by one? Count only the rounds that end in a refusal.', '32', 'Five rounds against one.', ['One by one: <span class="eq">5 × 8 = 40 s</span>', 'All at once: <span class="eq">1 × 8 = 8 s</span>', '<span class="eq">40 − 8 = 32 s</span>']),
]

T = {
    'slug': 'java-spring-validation', 'title': 'Validation and errors in Spring Boot', 'short': 'Validation and errors', 'emoji': '📋', 'module': MODULE, 'minutes': 80, 'added': '2026-12-25', 'spring': True,
    'lead': 'A stranger sends minus three guests, and a careless service pays him money. This chapter puts rules on the form itself, wakes them with one word, looks into lists and inner objects, adds rules of your own, and gives every wrong request one kind of answer that helps the client and betrays nothing.',
    'desc': 'Validation and error handling in Spring Boot 4.2: Jakarta Validation constraints on records, @Valid and what happens without it, null handling, nested objects and lists, request parameters, translated messages, custom constraints with injected beans, cross field rules, validation groups or separate records, ProblemDetail and RFC 9457 with @RestControllerAdvice, 400 and 409, method validation on services and checked @ConfigurationProperties. Every output comes from a real run.',
    'summary': 'Why types are not enough, constraints on records, @Valid and its traps, nested lists and parameters, own constraints and rules over two fields, groups against two records, one advice class that writes ProblemDetail answers, and validation of services and settings, with a lab, assignments and solutions.',
    'keywords': ['Bean Validation', 'Jakarta Validation', '@Valid', '@Validated', 'ConstraintValidator', 'ProblemDetail', 'RFC 9457', '@RestControllerAdvice', '@ExceptionHandler', 'validation groups', 'nested validation', '@ConfigurationProperties', 'Hibernate Validator', 'Spring Boot error handling'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
