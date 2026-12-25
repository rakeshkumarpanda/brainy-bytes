# Chapter 33: beans, dependency injection and proxies in Spring Boot 4.2. The container as a restaurant that hires its
# own staff, component scan and bean definitions, constructor injection, what happens when a bean is missing or doubled,
# @Primary, @Qualifier and lists of beans, @Bean methods, scopes, the lifecycle, conditions on your own beans, circular
# dependencies, and AOP proxies with the self call trap. Every app on the page is really built and run.
from kit import part, j, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

P = 'src/main/java/com/example/diner/'
POM = pom('diner', ['spring-boot-starter'])
POM_AOP = pom('diner', ['spring-boot-starter', 'spring-boot-starter-aspectj'])
MAIN = app_main('com.example.diner', 'DinerApplication')

GATEWAY = '''package com.example.diner;

public interface PaymentGateway {
    String pay(int rupees);
}
'''
UPI = '''package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class UpiGateway implements PaymentGateway {

    public UpiGateway() {
        System.out.println("2. UpiGateway created");
    }

    public String pay(int rupees) {
        return "paid " + rupees + " by UPI";
    }
}
'''
CARD = '''package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class CardGateway implements PaymentGateway {

    public String pay(int rupees) {
        return "paid " + rupees + " by card";
    }
}
'''
KITCHEN = '''package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class Kitchen {

    public Kitchen() {
        System.out.println("1. Kitchen created");
    }

    public String cook(String dish) {
        return dish + " is ready";
    }
}
'''
SERVICE = '''package com.example.diner;

import org.springframework.stereotype.Service;

@Service
public class OrderService {

    private final Kitchen kitchen;
    private final PaymentGateway payments;

    public OrderService(Kitchen kitchen, PaymentGateway payments) {
        this.kitchen = kitchen;
        this.payments = payments;
        System.out.println("3. OrderService created with " + payments.getClass().getSimpleName());
    }

    public String place(String dish, int rupees) {
        return kitchen.cook(dish) + ", " + payments.pay(rupees);
    }
}
'''
RUNNER = '''package com.example.diner;

import java.util.Arrays;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.ApplicationContext;
import org.springframework.stereotype.Component;

@Component
public class FirstGuest implements CommandLineRunner {

    private final OrderService orders;
    private final ApplicationContext context;

    public FirstGuest(OrderService orders, ApplicationContext context) {
        this.orders = orders;
        this.context = context;
    }

    @Override
    public void run(String... args) {
        System.out.println("4. " + orders.place("Masala dosa", 120));
        String[] mine = Arrays.stream(context.getBeanDefinitionNames())
                .filter(n -> context.getType(n).getPackageName().equals("com.example.diner"))
                .toArray(String[]::new);
        System.out.println("5. my beans: " + String.join(", ", mine));
        System.out.println("6. beans in the whole container: " + context.getBeanDefinitionCount());
    }
}
'''
BASE = {'pom.xml': POM, P + 'DinerApplication.java': MAIN, P + 'PaymentGateway.java': GATEWAY, P + 'Kitchen.java': KITCHEN,
        P + 'UpiGateway.java': UPI, P + 'OrderService.java': SERVICE, P + 'FirstGuest.java': RUNNER}
QUIET = '''spring:
  main:
    banner-mode: "off"
logging:
  level:
    root: warn
'''
BASE['src/main/resources/application.yaml'] = QUIET
NOLOG = r'^(?!\s*$)(?!.*(WARN|INFO)\s+\[)'   # keep what the program printed, drop empty lines and log lines

UPI_PRIMARY = UPI.replace('import org.springframework.stereotype.Component;', 'import org.springframework.context.annotation.Primary;\nimport org.springframework.stereotype.Component;').replace('@Component\npublic class UpiGateway', '@Component\n@Primary\npublic class UpiGateway')
CARD_Q = CARD.replace('@Component\npublic class CardGateway', '@Component("card")\npublic class CardGateway')
CHECKOUT = '''package com.example.diner;

import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Checkout implements CommandLineRunner {

    private final PaymentGateway usual;
    private final PaymentGateway card;
    private final List<PaymentGateway> all;
    private final Map<String, PaymentGateway> byName;

    public Checkout(PaymentGateway usual, @Qualifier("card") PaymentGateway card,
                    List<PaymentGateway> all, Map<String, PaymentGateway> byName) {
        this.usual = usual;
        this.card = card;
        this.all = all;
        this.byName = byName;
    }

    @Override
    public void run(String... args) {
        System.out.println("usual:   " + usual.pay(120));
        System.out.println("card:    " + card.pay(300));
        System.out.println("all:     " + all.size() + " gateways");
        System.out.println("by name: " + byName.keySet());
    }
}
'''

SCOPES_CFG = '''package com.example.diner;

import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Scope;

@Configuration
public class ScopeDemo {

    static final AtomicInteger made = new AtomicInteger();

    public record Plate(int number) {}

    @Bean
    @Scope("prototype")
    public Plate plate() {
        return new Plate(made.incrementAndGet());
    }

    @Bean
    public CommandLineRunner scopes(Kitchen k1, Kitchen k2, Plate p1, Plate p2, ObjectProvider<Plate> plates) {
        return args -> {
            System.out.println("Kitchen (singleton): same object? " + (k1 == k2));
            System.out.println("Plate (prototype):   same object? " + (p1 == p2) + ", plates " + p1.number() + " and " + p2.number());
            System.out.println("a fresh plate on demand: " + plates.getObject().number());
            System.out.println("and another one:         " + plates.getObject().number());
        };
    }
}
'''

LIFE = '''package com.example.diner;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import org.springframework.stereotype.Component;

@Component
public class Oven {

    private boolean hot;

    public Oven() {
        System.out.println("1. constructor: the oven is delivered, hot = " + hot);
    }

    @PostConstruct
    void heatUp() {
        hot = true;
        System.out.println("2. @PostConstruct: every dependency is in, heat up, hot = " + hot);
    }

    public String bake(String dish) {
        return dish + " baked, oven hot = " + hot;
    }

    @PreDestroy
    void coolDown() {
        System.out.println("5. @PreDestroy: the restaurant closes, switch the oven off");
    }
}
'''
LIFE_RUN = '''package com.example.diner;

import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Service implements CommandLineRunner {

    private final Oven oven;

    public Service(Oven oven) {
        this.oven = oven;
    }

    @Override
    public void run(String... args) {
        System.out.println("3. the app is ready, the first order comes in");
        System.out.println("4. " + oven.bake("Naan"));
    }
}
'''

CHOOSE = '''package com.example.diner;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class PaymentConfig {

    @Bean
    @ConditionalOnProperty(name = "app.payments.mode", havingValue = "real", matchIfMissing = true)
    public PaymentGateway upi() {
        return rupees -> "paid " + rupees + " by UPI";
    }

    @Bean
    @ConditionalOnProperty(name = "app.payments.mode", havingValue = "fake")
    public PaymentGateway fake() {
        return rupees -> "pretended to pay " + rupees + " (test mode)";
    }
}
'''
CHOOSE_RUN = '''package com.example.diner;

import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Till implements CommandLineRunner {

    private final PaymentGateway payments;

    public Till(PaymentGateway payments) {
        this.payments = payments;
    }

    @Override
    public void run(String... args) {
        System.out.println(payments.pay(250));
    }
}
'''

CYC_A = '''package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class Waiter {
    public Waiter(Chef chef) { }
}
'''
CYC_B = '''package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class Chef {
    public Chef(Waiter waiter) { }
}
'''

ASPECT = '''package com.example.diner;

import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.springframework.stereotype.Component;

@Aspect
@Component
public class TimingAspect {

    @Around("execution(* com.example.diner.OrderDesk.*(..))")
    public Object time(ProceedingJoinPoint call) throws Throwable {
        String name = call.getSignature().getName();
        System.out.println("  timing: start " + name);
        try {
            return call.proceed();
        } finally {
            System.out.println("  timing: end " + name);
        }
    }
}
'''
DESK = '''package com.example.diner;

import org.springframework.stereotype.Service;

@Service
public class OrderDesk {

    public String place(String dish) {
        audit(dish);                       // a self call: this.audit(dish)
        return dish + " ordered";
    }

    public void audit(String dish) {
        System.out.println("  audit: " + dish);
    }
}
'''
DESK_RUN = '''package com.example.diner;

import org.springframework.aop.support.AopUtils;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Front implements CommandLineRunner {

    private final OrderDesk desk;

    public Front(OrderDesk desk) {
        this.desk = desk;
    }

    @Override
    public void run(String... args) {
        System.out.println("injected class: " + desk.getClass().getName());
        System.out.println("is a proxy: " + AopUtils.isAopProxy(desk));
        System.out.println("call place() from outside:");
        System.out.println("  result: " + desk.place("Idli"));
        System.out.println("call audit() from outside:");
        desk.audit("Vada");
    }
}
'''
WS = dict(wait_exit=True, keep=NOLOG)
CODES = {
    'wiring': boot(BASE, [mvn(), start(**WS)], 'The container hires and wires the staff',
                   keep=[P + 'Kitchen.java', P + 'UpiGateway.java', P + 'OrderService.java', P + 'FirstGuest.java', 'src/main/resources/application.yaml'],
                   notes={P + 'Kitchen.java': [('@Component', 'Marks the class for component scan. The container will make one Kitchen and keep it.')],
                          P + 'OrderService.java': [('@Service', 'The same as @Component, with a name that says this class holds business logic.'),
                                                    ('private final Kitchen kitchen', 'Final fields: once the constructor has run, nobody can swap the kitchen. Easy to read, safe across threads.'),
                                                    ('public OrderService(Kitchen kitchen, PaymentGateway payments)', 'Constructor injection. The parameters are the shopping list. With a single constructor, no @Autowired is needed.'),
                                                    ('payments.getClass().getSimpleName()', 'OrderService asked for the interface, and the container found the one class that implements it.')],
                          P + 'FirstGuest.java': [('implements CommandLineRunner', 'Boot calls run() once, after every bean is ready. Good for a demo or a start up task.'),
                                                  ('context.getBeanDefinitionNames()', 'Asks the container for every bean name. Here we keep only the beans from our own package.')],
                          'src/main/resources/application.yaml': [('banner-mode', 'No banner, and only warnings in the log, so the output below is what the program printed.')]}),
    'missing': boot({k: v for k, v in BASE.items() if not k.endswith('UpiGateway.java')}, [mvn(), start(wait_exit=True, fail=True, keep=r'^(?!\s*$)(?!.*(Error starting|re-run your application|ERROR\s+\[|WARN\s+\[))')],
                    'No PaymentGateway at all', keep=[]),
    'two': boot({**BASE, P + 'CardGateway.java': CARD}, [mvn(), start(wait_exit=True, fail=True, keep=r'^(?!\s*$)(?!.*(Error starting|re-run your application|ERROR\s+\[|WARN\s+\[))')],
                'Two PaymentGateways and no hint', keep=[P + 'CardGateway.java']),
    'choose': boot({**BASE, P + 'UpiGateway.java': UPI_PRIMARY, P + 'CardGateway.java': CARD_Q, P + 'Checkout.java': CHECKOUT}, [mvn(), start(**WS)],
                   'Choosing: @Primary, @Qualifier, a List and a Map', keep=[P + 'UpiGateway.java', P + 'CardGateway.java', P + 'Checkout.java'],
                   notes={P + 'UpiGateway.java': [('@Primary', 'When someone asks for one PaymentGateway and says nothing more, they get this one.')],
                          P + 'CardGateway.java': [('@Component("card")', 'Gives the bean the name card instead of the default cardGateway.')],
                          P + 'Checkout.java': [('PaymentGateway usual', 'No hint here, so the @Primary bean comes in.'),
                                                ('@Qualifier("card")', 'Asks for the bean named card, whatever is primary.'),
                                                ('List<PaymentGateway> all, Map', 'Ask for a List and you get every bean of that type. Ask for a Map and the keys are the bean names.')]}),
    'scopes': boot({**BASE, P + 'ScopeDemo.java': SCOPES_CFG}, [mvn(), start(keep=r'^(Kitchen|Plate|a fresh|and another)', wait_exit=True)], 'Singleton and prototype',
                   keep=[P + 'ScopeDemo.java'],
                   notes={P + 'ScopeDemo.java': [('@Configuration', 'A class of @Bean methods. Use it for objects from libraries, which you cannot mark with @Component.'),
                                                 ('@Scope("prototype")', 'A new Plate every time someone asks. The container does not keep it and does not call its destroy methods.'),
                                                 ('Kitchen k1, Kitchen k2', 'Two parameters of a singleton type get the same object. Plate p1 and Plate p2 get two different plates. ObjectProvider<Plate> is a handle that asks the container later, each time getObject() is called. This is how a singleton gets fresh prototypes.'),
                                                 ('plates.getObject()', 'Each call makes a new Plate, numbers 3 and 4 in the output.')]}),
    'life': boot({'pom.xml': POM, P + 'DinerApplication.java': MAIN, P + 'Oven.java': LIFE, P + 'Service.java': LIFE_RUN, 'src/main/resources/application.yaml': QUIET},
                 [mvn(), start(**WS)], 'The life of a bean', keep=[P + 'Oven.java'],
                 notes={P + 'Oven.java': [('@PostConstruct', 'Runs once, after the constructor and after every injection. Put start up work here, not in the constructor.'),
                                          ('@PreDestroy', 'Runs when the container closes: Ctrl+C, a container stop, or the end of a program like this one.')]}),
    'choose-prop': boot({'pom.xml': POM, P + 'DinerApplication.java': MAIN, P + 'PaymentGateway.java': GATEWAY, P + 'PaymentConfig.java': CHOOSE, P + 'Till.java': CHOOSE_RUN, 'src/main/resources/application.yaml': QUIET},
                        [mvn(), start(**WS), start('--app.payments.mode=fake', **WS),
                         start('--app.payments.mode=fake --debug', wait_exit=True, para=r'\A\s*PaymentConfig#(upi|fake)( matched)?:')],
                        'Your own conditions: one setting picks the bean', keep=[P + 'PaymentConfig.java'],
                        notes={P + 'PaymentConfig.java': [('havingValue = "real", matchIfMissing = true', 'The real gateway is made when the setting is real, or when nobody set it at all.'),
                                                          ('return rupees ->', 'PaymentGateway has one method, so a lambda can be the bean.'),
                                                          ('havingValue = "fake"', 'The fake gateway is made only when the setting says fake. Tests and demos use this.')]}),
    'cycle': boot({'pom.xml': POM, P + 'DinerApplication.java': MAIN, P + 'Waiter.java': CYC_A, P + 'Chef.java': CYC_B, 'src/main/resources/application.yaml': QUIET},
                  [mvn(), start(wait_exit=True, fail=True, keep=r'^(?!\s*$)(?!.*(Error starting|re-run your application|ERROR\s+\[|WARN\s+\[))')], 'A circle of needs', keep=[P + 'Waiter.java', P + 'Chef.java']),
    'proxy': boot({'pom.xml': POM_AOP, P + 'DinerApplication.java': MAIN, P + 'TimingAspect.java': ASPECT, P + 'OrderDesk.java': DESK, P + 'Front.java': DESK_RUN, 'src/main/resources/application.yaml': QUIET},
                  [mvn(), start(**WS)], 'A proxy in front of your bean, and the self call that skips it', keep=['pom.xml', P + 'TimingAspect.java', P + 'OrderDesk.java', P + 'Front.java'],
                  notes={'pom.xml': [('spring-boot-starter-aspectj', 'Brings the AspectJ annotations and weaver. In Boot 3 this starter was called spring-boot-starter-aop.')],
                         P + 'TimingAspect.java': [('@Aspect', 'An aspect holds advice: code that runs around other methods without changing them.'),
                                                   ('@Around("execution(* com.example.diner.OrderDesk.*(..))")', 'The pointcut: every method of OrderDesk, with any parameters.'),
                                                   ('call.proceed()', 'Runs the real method. Code before it runs first, the finally block runs after.')],
                         P + 'OrderDesk.java': [('audit(dish);', 'This is this.audit(dish). It calls the real object directly, so the proxy never sees it.')],
                         P + 'Front.java': [('desk.getClass().getName()', 'Prints the class of the object that was injected. It is not OrderDesk, it is a subclass made at start up.')]}),
}
CODES['nospring'] = show('''// Without a container: main() builds every object and passes it on by hand
var kitchen = new Kitchen();
var payments = new UpiGateway();                 // change to CardGateway? edit and recompile
var orders = new OrderService(kitchen, payments);
var guest = new FirstGuest(orders, null);         // and so on, for every class in the app''', 'Wiring by hand, the way chapter 31 did it', note='Plain Java, the pattern the container automates',
                         result='This is fine for five classes. With five hundred, and with tests that need fakes, the container takes the job over.')
CODES['field'] = show('''@Service
public class OrderService {
    @Autowired private Kitchen kitchen;          // field injection: works, but hides the needs
    @Autowired private PaymentGateway payments;  // cannot be final, and a test must use reflection to set it
}''', 'Field injection, which this module does not use', note='Shown to recognise it in older code',
                      result='Prefer constructor injection: the needs are visible, fields are final, and a unit test can call new OrderService(fakeKitchen, fakeGateway).')

# ---- extra programs and the solutions ----
COUNTER = '''package com.example.diner;

import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class TableCounter implements CommandLineRunner {

    private int plain = 0;                                  // shared by every thread, not safe
    private final AtomicInteger safe = new AtomicInteger(); // shared by every thread, safe

    void guestArrives() {
        int seen = plain;       // read
        Thread.yield();         // another guest may arrive right here
        plain = seen + 1;       // write
        safe.incrementAndGet();
    }

    @Override
    public void run(String... args) {
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 1000; i++) {
                pool.submit(this::guestArrives);
            }
        }                                                   // waits until all 1000 are done
        System.out.println("all 1000 counted by the plain int: " + (plain == 1000));
        System.out.println("counted by the AtomicInteger:      " + safe.get());
    }
}
'''
KITCHENCFG = '''package com.example.diner;

import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class ToolConfig {

    public static class Clock {
        Clock() { System.out.println("a Clock is made"); }
    }
    public record Timer(Clock clock) {}
    public record Alarm(Clock clock) {}

    @Bean
    Clock clock() { return new Clock(); }

    @Bean
    Timer timer() { return new Timer(clock()); }

    @Bean
    Alarm alarm() { return new Alarm(clock()); }

    @Bean
    CommandLineRunner check(Timer timer, Alarm alarm) {
        return args -> System.out.println("same clock in both: " + (timer.clock() == alarm.clock()));
    }
}
'''
OUTSIDE = '''package com.example.garden;

import org.springframework.stereotype.Component;

@Component
public class HerbGarden {}
'''
NEEDS = '''package com.example.diner;

import com.example.garden.HerbGarden;
import org.springframework.stereotype.Component;

@Component
public class SaladBar {
    public SaladBar(HerbGarden garden) {}
}
'''
PROTO = '''package com.example.diner;

import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Scope;
import org.springframework.stereotype.Component;

@Component
public class Waiter implements CommandLineRunner {

    private static final AtomicInteger made = new AtomicInteger();

    @Component
    @Scope("prototype")
    public static class Plate {
        final int number = made.incrementAndGet();
    }

    private final Plate plate;
    private final ObjectProvider<Plate> plates;

    public Waiter(Plate plate, ObjectProvider<Plate> plates) {
        this.plate = plate;
        this.plates = plates;
    }

    @Override
    public void run(String... args) {
        for (int guest = 1; guest <= 3; guest++) {
            System.out.println("guest " + guest + ": injected plate " + plate.number + ", fresh plate " + plates.getObject().number);
        }
    }
}
'''
RULE = '''package com.example.diner;

public interface DiscountRule {
    int apply(int rupees);
}
'''
RULES = '''package com.example.diner;

import java.util.List;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;

@Configuration
public class Discounts {

    @Bean
    @Order(2)
    DiscountRule tenPercentOff() { return rupees -> rupees * 90 / 100; }

    @Bean
    @Order(1)
    DiscountRule fiftyOff() { return rupees -> rupees - 50; }

    @Bean
    CommandLineRunner bill(List<DiscountRule> rules) {
        return args -> {
            int price = 500;
            for (DiscountRule rule : rules) {
                price = rule.apply(price);
                System.out.println("after this rule: " + price);
            }
        };
    }
}
'''
AUDIT = '''package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class AuditLog {

    public void audit(String dish) {
        System.out.println("  audit: " + dish);
    }
}
'''
DESK2 = '''package com.example.diner;

import org.springframework.stereotype.Service;

@Service
public class OrderDesk {

    private final AuditLog log;

    public OrderDesk(AuditLog log) {
        this.log = log;
    }

    public String place(String dish) {
        log.audit(dish);                   // a call to another bean, so it meets that bean's proxy
        return dish + " ordered";
    }
}
'''
FR2 = '''package com.example.diner;

import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Front implements CommandLineRunner {

    private final OrderDesk desk;

    public Front(OrderDesk desk) {
        this.desk = desk;
    }

    @Override
    public void run(String... args) {
        System.out.println(desk.place("Idli"));
    }
}
'''
ASPECT2 = ASPECT.replace('execution(* com.example.diner.OrderDesk.*(..))', 'execution(* com.example.diner.OrderDesk.*(..)) || execution(* com.example.diner.AuditLog.*(..))')
DESK_FINAL = DESK.replace('public void audit', 'public final void audit')
SERVICE_BYNAME = SERVICE.replace('PaymentGateway payments)', 'PaymentGateway cardGateway)').replace('this.payments = payments;', 'this.payments = cardGateway;')
BOARD = """package com.example.diner;

import java.util.ArrayDeque;
import java.util.Queue;
import org.springframework.stereotype.Component;

@Component
public class OrderBoard {

    private final Queue<String> ready = new ArrayDeque<>();

    public void write(String dish) {
        ready.add(dish);
    }

    public String next() {
        return ready.poll();
    }
}
"""
CHEF2 = """package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class Chef {

    private final OrderBoard board;

    public Chef(OrderBoard board) {
        this.board = board;
    }

    public void cook(String dish) {
        board.write(dish);
    }
}
"""
WAITER2 = """package com.example.diner;

import org.springframework.stereotype.Component;

@Component
public class Waiter {

    private final OrderBoard board;

    public Waiter(OrderBoard board) {
        this.board = board;
    }

    public String serve() {
        return "serving " + board.next();
    }
}
"""
EVENING = """package com.example.diner;

import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Evening implements CommandLineRunner {

    private final Chef chef;
    private final Waiter waiter;

    public Evening(Chef chef, Waiter waiter) {
        this.chef = chef;
        this.waiter = waiter;
    }

    @Override
    public void run(String... args) {
        chef.cook("Naan");
        System.out.println(waiter.serve());
    }
}
"""
APP = {'pom.xml': POM, P + 'DinerApplication.java': MAIN, 'src/main/resources/application.yaml': QUIET}
FRAME = r'^(?!\s*$)(?!.*(Error starting|re-run your application|ERROR\s+\[|WARN\s+\[))'   # the APPLICATION FAILED TO START frame
CODES.update({
    'unit': j('''interface PaymentGateway { String pay(int rupees); }
class Kitchen { String cook(String dish) { return dish + " is ready"; } }
class OrderService {
    private final Kitchen kitchen;
    private final PaymentGateway payments;
    OrderService(Kitchen kitchen, PaymentGateway payments) { this.kitchen = kitchen; this.payments = payments; }
    String place(String dish, int rupees) { return kitchen.cook(dish) + ", " + payments.pay(rupees); }
}

void main() {
    var asked = new ArrayList<Integer>();
    PaymentGateway fake = rupees -> { asked.add(rupees); return "fake payment"; };
    var orders = new OrderService(new Kitchen(), fake);      // no Spring, no network, one line
    IO.println(orders.place("Idli", 60));
    IO.println("the service asked for " + asked);
}''', 'A service and a fake gateway, in plain Java', trace=False),
    'manual': j('''interface Desk { String place(String dish); }

class RealDesk implements Desk {
    public String place(String dish) { return dish + " ordered"; }
}

class TimedDesk implements Desk {                       // the same shape, standing in front
    private final Desk real;
    TimedDesk(Desk real) { this.real = real; }
    public String place(String dish) {
        IO.println("  timing: start place");
        try { return real.place(dish); }
        finally { IO.println("  timing: end place"); }
    }
}

void main() {
    Desk desk = new TimedDesk(new RealDesk());           // the caller only sees a Desk
    IO.println(desk.place("Idli"));
}''', 'A proxy written by hand', trace=False),
    'outside': boot({**APP, 'src/main/java/com/example/garden/HerbGarden.java': OUTSIDE, P + 'SaladBar.java': NEEDS}, [mvn(), start(wait_exit=True, fail=True, keep=FRAME)],
                    'A class outside the package of the main class', keep=['src/main/java/com/example/garden/HerbGarden.java', P + 'SaladBar.java']),
    'clock': boot({**APP, P + 'ToolConfig.java': KITCHENCFG}, [mvn(), start(**WS)], 'One @Bean method calls another', keep=[P + 'ToolConfig.java'],
                  notes={P + 'ToolConfig.java': [('Clock() {', 'Prints a line for every Clock that is made.'), ('return new Timer(clock());', 'Looks like an ordinary call that makes a new Clock.'), ('return new Alarm(clock());', 'A second call to the same method.'), ('CommandLineRunner check', 'A runner may also be a lambda from a @Bean method. Its parameters are injected.')]}),
    'proto': boot({**APP, P + 'Waiter.java': PROTO}, [mvn(), start(**WS)], 'One injected plate, and a fresh plate for each guest', keep=[P + 'Waiter.java'],
                  notes={P + 'Waiter.java': [('@Scope("prototype")', 'A new Plate for every wish at the container.'), ('private final Plate plate;', 'Filled once, when the waiter is created.'), ('ObjectProvider<Plate> plates;', 'A handle that can ask the container again later.'), ('plates.getObject()', 'One more wish, so one more plate.')]}),
    'counter': boot({**APP, P + 'TableCounter.java': COUNTER}, [mvn(), start(**WS)], 'A thousand guests, one shared object', keep=[P + 'TableCounter.java']),
    'final': boot({**APP, 'pom.xml': POM_AOP, P + 'TimingAspect.java': ASPECT, P + 'OrderDesk.java': DESK_FINAL, P + 'Front.java': DESK_RUN}, [mvn(), start(**WS)], 'The same program with a final method', keep=[P + 'OrderDesk.java']),
    'byname': boot({**BASE, P + 'CardGateway.java': CARD, P + 'OrderService.java': SERVICE_BYNAME}, [mvn(), start(wait_exit=True, keep=r'^[34]\. ')], 'Step 5 of the lab: the parameter name decides', keep=[P + 'OrderService.java']),
    'sol-rules': boot({**APP, P + 'DiscountRule.java': RULE, P + 'Discounts.java': RULES}, [mvn(), start(**WS)], 'A list of rules in a fixed order', keep=[P + 'DiscountRule.java', P + 'Discounts.java']),
    'sol-circle': boot({**APP, P + 'OrderBoard.java': BOARD, P + 'Chef.java': CHEF2, P + 'Waiter.java': WAITER2, P + 'Evening.java': EVENING}, [mvn(), start(**WS)], 'The circle is gone', keep=[P + 'OrderBoard.java', P + 'Chef.java', P + 'Waiter.java', P + 'Evening.java']),
    'sol-self': boot({**APP, 'pom.xml': POM_AOP, P + 'TimingAspect.java': ASPECT2, P + 'OrderDesk.java': DESK2, P + 'AuditLog.java': AUDIT, P + 'Front.java': FR2}, [mvn(), start(**WS)], 'The audit moved into its own bean', keep=[P + 'AuditLog.java', P + 'OrderDesk.java', P + 'Front.java', P + 'TimingAspect.java']),
})

DG = {
    'lifecycle': {'t': 'The life of a singleton bean', 'w': 900, 'h': 250, 'mw': 540,
        'n': [['def', 20, 30, 150, 56, 'Definition', {'c': 1, 'sub': 'found by the scan'}],
              ['ctor', 200, 30, 150, 56, 'Constructor', {'c': 2, 'sub': 'needs passed in'}],
              ['post', 380, 30, 150, 56, '@PostConstruct', {'c': 3, 'sub': 'start up work'}],
              ['proxy', 560, 30, 150, 56, 'Proxy?', {'c': 4, 'sub': 'if advice applies'}],
              ['use', 740, 30, 140, 56, 'In use', {'c': 4, 'sub': 'shared by all'}],
              ['pre', 560, 150, 150, 56, '@PreDestroy', {'c': 2, 'sub': 'on shutdown'}],
              ['gone', 380, 150, 150, 56, 'Gone', {'c': 1, 'sub': 'container closed'}]],
        'e': [['def', 'ctor', {'id': 'a'}], ['ctor', 'post', {'id': 'b'}], ['post', 'proxy', {'id': 'c'}], ['proxy', 'use', {'id': 'd'}], ['use', 'pre', {'id': 'e'}], ['pre', 'gone', {'id': 'f'}]],
        'st': [[['def'], 'Component scan or a @Bean method gives a bean definition. It is a recipe, not an object yet.'],
               [['ctor', 'a'], 'The container calls the constructor and passes in the beans listed as parameters.'],
               [['post', 'b'], 'Once every dependency is set, the @PostConstruct method runs. Start up work belongs here.'],
               [['proxy', 'c'], 'If an aspect, @Transactional or @Async applies, the container wraps the bean in a proxy. Others receive the proxy.'],
               [['use', 'd'], 'The bean is in use. A singleton is one shared object for the whole app, so keep it free of per request state.'],
               [['pre', 'e'], 'When the app stops, the container calls @PreDestroy on singletons, in the reverse order of creation.'],
               [['gone', 'f'], 'The container is closed. Prototype beans never get @PreDestroy, because the container did not keep them.']]},
    'circle': {'t': 'Why neither can be created first', 'w': 900, 'h': 290, 'mw': 540,
        'n': [['start', 20, 30, 190, 60, 'the container', {'c': 1, 'sub': 'wants a Waiter'}],
              ['w', 340, 30, 210, 60, 'Waiter(Chef chef)', {'c': 2, 'sub': 'being created'}],
              ['c', 670, 30, 210, 60, 'Chef(Waiter waiter)', {'c': 3, 'sub': 'being created'}],
              ['again', 340, 190, 210, 60, 'Waiter, again', {'c': 2, 'sub': 'already on the note'}],
              ['fail', 20, 190, 190, 60, 'the start fails', {'c': 4, 'sub': 'form a cycle'}]],
        'e': [['start', 'w', {'id': 'a'}], ['w', 'c', {'id': 'b'}], ['c', 'again', {'id': 'd'}], ['again', 'fail', {'id': 'e'}]],
        'st': [[['start'], 'The container goes through its definitions and wants to create the Waiter.'],
               [['w', 'a'], 'It writes Waiter on its note of beans in work. Then it reads the constructor and finds a wish for a Chef.'],
               [['c', 'b'], 'There is no Chef yet, so the Chef comes next. It goes on the note too, and its constructor wants a Waiter.'],
               [['again', 'd'], 'The container turns to the Waiter once more. But the Waiter is already on the note, and it is not finished.'],
               [['fail', 'e'], 'Nobody can be first. The container stops the start and draws the circle in the message.']]},
}

PARTS = [
    part('picture', '🍽️', 'Why somebody else should create your objects', '''
<p>Think of two restaurants. In the first, every cook looks after himself. In the morning he buys a stove, finds a helper, tries the helper out, and only then starts to cook. Four cooks buy four stoves. If the helper falls ill, that cook stands still. If the owner wants to try a new kind of stove, she has to speak to each cook in turn.</p>
<p>The second restaurant has a manager. Before opening time each cook hands in a short list, for example: I need a stove and a helper. The manager reads all the lists, buys one stove that everybody shares, hires the helpers and brings each cook what he asked for. The cook never learns where the stove came from. If a new cook must be tested, the manager hands him a practice stove, and he does not even notice.</p>
<p>In a Spring application your classes are the cooks. The list is the constructor of the class, because its parameters say what an object needs before it can exist. The manager is the <b>container</b>, a part of Spring that lives for as long as the program runs. In code it is called the <b>ApplicationContext</b>. An object that the container creates and looks after is called a <b>bean</b>. A helper that an object needs is called a <b>dependency</b>, and handing it over from outside is <b>dependency injection</b>. That is a big term for a small idea: do not fetch it, let it be given to you.</p>
<p>One part of the picture is misleading. A manager can be spoken to during the day, when a cook needs one more thing. A bean normally gets its helpers once, when it is created, and never again. That small difference will cause a surprise in the part on scopes.</p>
<h3>What is wrong with a simple new</h3>
<p>You know how to get an object in Java. You write <code>new</code>. Suppose the class that takes orders creates its own payment helper with <code>new UpiGateway()</code> in the middle of its code. That one word decides three things at once. It decides which class does the payment, so a card payment needs a change in the order class. It decides how the object is built, so if UpiGateway needs a password tomorrow, the order class must know the password too. And it decides that every test of the order class makes a real payment.</p>
<p>So we move the word <code>new</code> out of the class. The order class asks for an object that can pay and does not say which one. In Java, asking for an ability instead of a certain class is what an <b>interface</b> is for. Here is that idea in plain Java, without Spring. The interface PaymentGateway says that such an object can pay. The order service receives one in its constructor. The program hands it a fake that only writes down the amount.</p>
[[unit]]
<p>The first line shows that the service did its work with the fake. The second shows that we could look over its shoulder: it asked for a payment of 60, once. No money moved, and no network was needed. If you gave it a real gateway instead of the fake, not one character of OrderService would change. That is the whole benefit of dependency injection, and you have just seen it without any framework.</p>
<h3>Why a container is still worth having</h3>
<p>Moving <code>new</code> out of the classes leaves a question open. The objects have to be created somewhere, and somebody has to do it in the right order. In a small program this is a list in the main method.</p>
[[nospring]]
<p>With five classes this is pleasant to read. With five hundred it is a file of several hundred lines that everybody edits every day. The order matters too, because an object must exist before it can be handed on. Add one parameter to one constructor and you must find every place that calls it. But look at what the list contains. Nothing in it is a decision. That OrderService needs a Kitchen can be read from its constructor. That the Kitchen must come first follows from it. A program can work this out, and that program is the container.</p>
<p>The general name for this turn is <b>inversion of control</b>. Your code no longer runs the setup, the setup runs your code. Dependency injection is one way of doing it, and the most common.</p>
<h3>Watch the container do it</h3>
<p>In the animation choose how many payment gateways exist, then press Play. There are two phases, and it is worth noticing where the first ends and the second begins. In the first the container only collects descriptions. In the second it creates objects.</p>
<div class="viz" data-viz="jbeans"></div>
<p>A description is called a <b>bean definition</b>. It says which class to use and what the constructor needs. No object exists at that point. The container needs this first phase because it cannot know the right order before it has seen everybody's list. Then it began to create, and whenever a constructor asked for something that was missing, it created that first. With no gateway, or with two, it stopped, because it had no way to fulfil the wish without guessing.</p>
<h3>What it costs</h3>
<p>The price is that the connection between two classes is no longer written down in one line you can click on. In the manual list you see that the UPI gateway goes into the order service. With a container you have to know the rules, and rules can surprise you. The errors move as well. A missing argument to <code>new</code> is found by the compiler. A missing bean is found when the program starts. This is later, though still long before the first customer, and it is one reason why every Spring project should have at least one test that starts the application. The project from start.spring.io contains such a test from the first day.</p>
<p>Not every object should be a bean. A Dish, an order or a date is data. You create as many as you need, with <code>new</code>, exactly as before. Beans are the workers of a program: services, clients for other systems, controllers. A good question to ask is whether it makes sense to have one of it for the whole application.</p>
<p>It is a widespread belief that dependency injection needs Spring and annotations. The program above proves the opposite. It is a way of writing constructors. Spring only saves you the list in the main method, and because your classes do not depend on that, they can always be used without it. If interfaces and constructors still feel new, read <a href="./oops-concepts.html">OOP concepts</a> and the strategy pattern in <a href="./java-design-patterns.html">design patterns</a> before you go on.</p>
''', kw=['dependency injection', 'DI', 'inversion of control', 'IoC', 'Spring container', 'ApplicationContext', 'bean', 'what is a bean', 'bean definition', 'dependency', 'interface', 'fake for tests', 'unit test without Spring', 'when to use new']),
    part('wiring', '🔌', 'How the container finds your classes and connects them', '''
<p>On the first morning the manager must find out who works here. She walks through the house, room by room, and looks for people wearing the badge of the restaurant. She writes each one on her list. A guest without a badge is left alone. A cook who waits in the building next door is not found, however clearly he wears his badge, because she never goes there.</p>
<p>The walk is called <b>component scan</b>. The badge is the annotation <code>@Component</code>. The house is the package of your main class, together with every package below it. The building next door is any other package. In one respect the container is faster than the manager. It does not have to load and start a class to see its badge. It reads the compiled class files and picks out only the ones that wear one.</p>
<h3>From the badge to the object</h3>
<p>Some badges have more precise names. <code>@Service</code> says that a class holds business rules, <code>@Repository</code> that it talks to a database, <code>@RestController</code> that it answers requests, and <code>@Configuration</code> that it describes further beans. Each of these contains <code>@Component</code>, so the scan finds them all. Most of the difference is for the reader. Two of them do more: a repository gets its database errors translated into Spring's own, and controllers are asked for the requests they answer.</p>
<p>For each class found, the container writes a bean definition with a name. The name is the class name with a small first letter, so OrderService becomes <code>orderService</code>. Then the creation begins. To make an object, the container looks at the constructor. If there is only one, that is the one to use, and no further annotation is needed. For every parameter it searches among its beans for one of that type. If the bean does not exist yet, it is created first, by the same rule. So the order follows from the constructors, and you never write it down.</p>
<p>Take our diner by hand. OrderService needs a Kitchen and a PaymentGateway. FirstGuest needs the OrderService. The container meets the definitions in some order, say FirstGuest first. It cannot create it, because OrderService is missing. It turns to OrderService, and there the Kitchen is missing. The Kitchen needs nothing, so it is created. Back at OrderService the gateway is missing. UpiGateway needs nothing and is created. Now OrderService has everything, and after it FirstGuest. So the walk that began at FirstGuest gives the order Kitchen, UpiGateway, OrderService, FirstGuest.</p>
<h3>The real run</h3>
<p>The application below prints a numbered line in three constructors, so we can check that order. It has no web part. FirstGuest implements <code>CommandLineRunner</code>, an interface for code that Boot runs once when everything is ready. When it is done, the program ends.</p>
[[wiring]]
<p>Lines 1 to 3 confirm what we worked out by hand. Line 3 also shows that the service asked only for the interface and was given an UpiGateway, the one class that fits. Line 4 is the first real work, and it comes after every constructor. Line 5 lists the beans from our own package. One of the five is the main class itself. It carries <code>@SpringBootApplication</code>, which contains <code>@Configuration</code>, so it is a bean like the others. Line 6 says that the container holds 57 beans in total. The other 52 come from Spring and Boot, even in this small application without a web server. They are the tools that read settings, handle annotations such as the ones on this page, and pass on events.</p>
<h3>Three ways to receive a helper</h3>
<p>Until now every helper came through the constructor. Spring can also set it afterwards, through a setter method or directly into a field. In older code you will often see the last form.</p>
[[field]]
<p>It is shorter, and that made it popular. Think about what it gives up. The fields cannot be <code>final</code>, so nothing guarantees that they are filled or stay unchanged. The needs of the class are hidden among its private parts. And a test can no longer write <code>new OrderService(kitchen, fake)</code>, as we did in the first part. It would get an object with empty fields and a NullPointerException at the first call. With a constructor, an object that exists is complete.</p>
<p>The constructor has another advantage that feels like a disadvantage at first. When a class needs nine helpers, its constructor becomes ugly. Field injection hides that. The constructor shows you honestly that the class does too much and wants to be split. The <a href="https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html">Spring team recommends</a> constructors for what is required, and setters only for what is optional.</p>
<div class="tw"><table class="jt"><tr><th>Way</th><th>How it looks</th><th>When to use it</th></tr>
<tr><td>Constructor</td><td>parameters of the only constructor</td><td>always, for what the class needs to work</td></tr>
<tr><td>Setter</td><td><code>@Autowired</code> on a setter method</td><td>rarely, for something optional</td></tr>
<tr><td>Field</td><td><code>@Autowired</code> on a field</td><td>not in new code, but you should be able to read it</td></tr></table></div>
<h3>The class next door</h3>
<p>Here is the mistake that costs beginners an afternoon. HerbGarden carries <code>@Component</code> and everything about it is right, except its package. The main class lives in <code>com.example.diner</code> and HerbGarden in <code>com.example.garden</code>. SaladBar, in the diner package, needs it.</p>
[[outside]]
<p>The message claims that the bean could not be found, while you are looking at the class with its annotation. Both are true. The scan started at <code>com.example.diner</code> and never entered the garden. When you see this message, compare the package of the class with the package of the main class first, before anything else. Moving the class below the main package is the usual cure. The other one is to move the main class up, here to <code>com.example</code>, so that both packages lie below it.</p>
<p>Two smaller misunderstandings belong here. The annotation does not create an object at the moment you write <code>new OrderService(...)</code> yourself. Such an object is yours alone, and the container knows nothing about it. And the scan is no search at every request. It happens once, at the start.</p>
<p>So the container connects by type, it reads your needs from the constructor, and it only sees what lies in or below the package of the main class.</p>
''', kw=['component scan', '@Component', '@Service', '@Repository', '@Configuration', 'constructor injection', '@Autowired', 'field injection', 'setter injection', 'bean definition', 'bean name', 'CommandLineRunner', 'creation order', 'bean could not be found', 'package of the main class']),
    part('choose', '🎯', 'No bean, two beans, and how to say which one', '''
<p>A guest asks the manager for somebody who can take a payment. On a quiet morning nobody is there who can. In the evening there are two, one with the phone for UPI and one with the card machine. In both cases a poor manager would improvise: send a cook to the table, or push forward whoever stands closest. A good one says at once that the wish cannot be fulfilled as it was made, and names what is missing.</p>
<p>The container is the good manager. The wish is a constructor parameter with a type. The people are the beans. Where they differ is the moment. The manager answers when the guest asks, in the middle of the evening. The container checks all wishes before it opens the door. If one cannot be fulfilled, the program does not start.</p>
<h3>Nobody can do it</h3>
<p>We take the diner and delete UpiGateway. The code still compiles, since OrderService only mentions the interface. Then we start it.</p>
[[missing]]
<p>Learn to read this message, because you will meet it often. Parameter 1 means the second parameter, since counting starts at 0. The class that had the wish is OrderService. The type it asked for is PaymentGateway. So the search was for any bean that implements this interface, and there was none. The Action line says it in general words. In practice there are three usual reasons: the class has no <code>@Component</code>, it lies outside the packages that are searched, or a condition switched it off. Notice also line 1 above the frame. The Kitchen was already created when the problem was found, so a failed start does not mean that nothing has happened yet.</p>
<h3>Two can do it</h3>
<p>Now UpiGateway is back and CardGateway has joined it. Both implement the interface.</p>
[[two]]
<p>The container found two and refused to choose. It lists both by name, with the place where each was defined, which helps when one of them comes from a library that you did not think of. It could have taken the first in the alphabet. Then the day on which a colleague adds an AppleGateway would silently change how your customers pay. An error at the start is a much smaller problem.</p>
<p>The lines about <code>-parameters</code> are confusing until you know one more rule. When several beans fit, Spring also compares the name of the parameter with the names of the beans. Our parameter is called <code>payments</code>, and no bean has this name. For such a comparison the names of parameters must have been kept by the compiler, and the hint reminds you of it. The Boot parent does this for you, so here you can skip those lines.</p>
<h3>Decide it yourself first</h3>
<p>In the animation you switch gateways on and off, mark one as the usual one, or ask for one by name. Before you press Play, decide what will be injected. Try the case with two gateways and no hint, and then repair it in two different ways.</p>
<div class="viz" data-viz="jpick"></div>
<p>The container asked its questions in a fixed order. First the type, which removes everything that cannot do the job. Then a name given on purpose, then the mark for the usual one, then the name of the parameter. As soon as exactly one bean was left, it stopped. A qualifier is stronger than the primary mark, because it was written at this one place for this one wish, while primary is a general rule.</p>
<h3>All the ways in one program</h3>
<p>The next application has both gateways. UpiGateway carries <code>@Primary</code>, which makes it the answer whenever nobody says more. CardGateway was given the short name card. The class Checkout asks four times, each time in another way.</p>
[[choose]]
<p>The first wish had no hint, so the primary bean came. The second named card and got it, although it is not the primary one. The third asked for a <b>List</b>. That changes the meaning of the wish. It no longer says give me one, it says give me everyone who can do it, and so two beans are not a problem but the answer. The fourth asked for a <b>Map</b> and got the same two under their bean names, card and upiGateway.</p>
<p>Look at the first two lines of the output. This time UpiGateway was created before Kitchen. In the part before it was the other way round. The container promises only one thing about the order, that a bean exists before it is handed to another. Never build on more than that.</p>
<h3>When to use which</h3>
<p>If one implementation is the normal case and the other is the exception, mark the normal one with <code>@Primary</code> and name the exception where you need it. If two are equally important, use a qualifier in both places, so that a reader sees the decision where it matters. If your code should work with all of them, take the list. This is a strong design. A new payment method is then one new class, and nothing that exists has to be touched. When the order in the list matters, put <code>@Order</code> on the beans. It sorts the list. It does not change the order in which the beans are created.</p>
<p>Names have a price. A qualifier is a text, and the compiler does not check it. If someone renames the bean, the program fails at the next start. In a large code base teams therefore often write a small annotation of their own instead of the text. And since Spring Framework 6.2 there is also <a href="https://docs.spring.io/spring-framework/reference/core/beans/annotation-config/autowired-primary.html"><code>@Fallback</code></a>, the opposite of primary. It marks a bean that is used only when no regular one exists.</p>
<p>One trap remains. Two beans marked <code>@Primary</code> bring you back to the start, for now two of them claim to be the usual one, and the program fails again. Primary is a promise that there is only one.</p>
''', kw=['NoSuchBeanDefinitionException', 'NoUniqueBeanDefinitionException', 'APPLICATION FAILED TO START', 'required a bean of type', 'required a single bean, but 2 were found', '-parameters', '@Primary', '@Qualifier', '@Fallback', '@Order', 'inject a List of beans', 'inject a Map of beans', 'bean name']),
    part('scopes', '🧾', '@Bean methods, and how many objects there are', '''
<p>In a restaurant there is one kitchen, and all cooks share it. There is no point in building a second one for every order. Plates are different. Each guest gets a fresh one, and it would be unpleasant if two guests shared. So some things exist once and are shared, and others are made new each time. It depends on whether the thing keeps something that belongs to one person.</p>
<p>In Spring this choice is called the <b>scope</b> of a bean. The kitchen is a <b>singleton</b>: the container makes one object and gives the same one to everybody. The plate is a <b>prototype</b>: the container makes a new object each time somebody asks. Singleton is what you get when you say nothing. The word also names a design pattern in which a class prevents a second object of itself. Spring's singleton is milder. There is one per container and per definition, and nobody stops you from writing <code>new Kitchen()</code> yourself.</p>
<h3>Beans from classes that are not yours</h3>
<p>Before we compare scopes we need a second way to define beans. You can put <code>@Component</code> only on classes that you wrote. A JsonMapper or an HTTP client comes from a library, and you cannot edit it. For these you write a method. It sits in a class marked <code>@Configuration</code>, it carries <code>@Bean</code>, and what it returns becomes a bean with the name of the method. In chapter 1 this is how our own JsonMapper came in. Use the annotation on the class when the class is yours and needs nothing special. Use a method when it is not yours or when creating it takes some decisions.</p>
<p>One detail of these methods looks like a riddle. In the next program both <code>timer()</code> and <code>alarm()</code> call the method <code>clock()</code>. In plain Java that would make two clocks. The class Clock prints a line whenever one is made.</p>
[[clock]]
<p>Only one clock was made, and both share it. The reason is that Spring does not use your class directly. At the start it creates a subclass of <code>ToolConfig</code> that overrides the <code>@Bean</code> methods. When <code>timer()</code> calls <code>clock()</code>, the call lands in the subclass, and that one looks in the container first. If a clock is already there, it returns it. So a call between such methods means give me the bean, not make a new one. This works only in a class with <code>@Configuration</code>, and such a class must not be <code>final</code>, or there could be no subclass. If you prefer to avoid the riddle, let the method take a parameter, <code>Timer timer(Clock clock)</code>, and the container passes it in.</p>
<h3>Count the plates</h3>
<p>Now the scopes. The animation serves a number of guests that you choose. Each guest receives the plate that was injected into the waiter at the beginning. If you switch on fresh plates, the waiter asks the container again for each guest. Predict the number of plates before you press Play.</p>
<div class="viz" data-viz="jscope"></div>
<p>If the plate is a prototype but the waiter only uses the one from the constructor, everybody eats from the same plate. That looks like an error in Spring, but it follows from the rule in the first part of this chapter. A bean gets its helpers once, when it is created. The waiter is a singleton, so there was one moment of creation, one wish and one plate.</p>
<p>The real program shows both ways side by side. <code>ObjectProvider</code> is not a plate but a handle to the container. Each call of <code>getObject()</code> is a new wish.</p>
[[proto]]
<p>The number of the injected plate stays 1 for all three guests. The fresh plates are 2, 3 and 4. In total four objects were made: one for the constructor and one for each guest. If you changed the scope of Plate to singleton, all six numbers would be 1.</p>
<p>The next run asks the same question in a shorter way. It compares two parameters of each kind.</p>
[[scopes]]
<p>Two parameters of the type Kitchen hold the very same object. Two parameters of the type Plate hold different ones, because each parameter is a wish of its own.</p>
<h3>The danger of the shared object</h3>
<p>Singletons are a good default. They cost nothing after the start and there is only one to understand. But think about who uses them. A web server handles many requests at the same time, each on its own thread, and they all walk into the same object. If this object keeps something that belongs to one request, such as the name of the current user, the next request overwrites it. The first customer may then see the data of the second.</p>
<p>Even a simple counter goes wrong. To add 1, a program must read the number, add, and write it back. If two threads read 41 at the same time, both write 42, and one guest is lost. The next bean counts 1,000 guests on 1,000 threads, once with a plain <code>int</code> and once with a class made for sharing.</p>
[[counter]]
<p>The plain counter did not reach 1,000. The program prints only this fact and not the number, because the number is different in each run. The safe counter was right. Here a pause between reading and writing was put in on purpose, so that the loss shows every time. In real code the gap is much smaller. The fault then appears once in ten thousand requests, never on your laptop, and nobody can repeat it. That makes it so expensive.</p>
<p>The rule that follows is simple. A singleton may keep its helpers and its settings, which do not change after the start. Everything that belongs to one request travels through method parameters and local variables. If you must share something that changes, use a class made for it, as explained in <a href="./java-concurrency.html">concurrency</a>.</p>
<p>Web applications have more scopes. <b>Request</b> scope gives one object for each HTTP request, and <b>session</b> scope one for each user session. They are useful, but a parameter is easier to follow, so reach for the parameter first.</p>
<p>Prototype has a price too. The container forgets a prototype the moment it has handed it over, so it never cleans up after it. If the object holds a file or a connection, closing it is your job. In practice you need prototypes rarely. When you want a new object for each piece of work, it is usually data, and <code>new</code> is enough.</p>
''', kw=['@Bean', '@Configuration', 'proxyBeanMethods', 'bean scope', 'singleton', 'prototype', 'request scope', 'session scope', '@Scope', 'ObjectProvider', 'stateless beans', 'thread safety', 'race condition', 'lost update']),
    part('life', '🔥', 'The life of a bean, from delivery to closing time', '''
<p>An oven is delivered to the kitchen. It stands there, but it is cold and not even connected. Then somebody connects the gas and heats it up. Only now may the cooks use it, and they do, all day long. In the evening somebody turns it off before the lights go out. Nobody would put bread into it before it is hot, and nobody would go home and leave it burning.</p>
<p>A bean passes through the same stages. Delivery is the constructor. Connecting is the injection of its helpers. Heating is start up work, for example checking that a folder exists or loading a list of prices into memory. Turning it off is clean up work, such as closing a connection. Spring lets you attach your own code to two of these moments. A method with <code>@PostConstruct</code> runs once, right after the bean has all its helpers. A method with <code>@PreDestroy</code> runs once, when the container closes. In one way the bean has it easier than the oven: it is never cooled down and heated again. Each stage comes exactly once.</p>
<h3>Why the constructor is not enough</h3>
<p>With constructor injection you may wonder why a second method is needed, since all helpers are there inside the constructor. Often it is not needed. But there are three good reasons. A constructor that opens files or calls other systems makes the class hard to test, because you cannot even create an object without this work being done. If some helpers come through setters or fields, they are still empty while the constructor runs. And clean up has no natural place in Java at all. There is no method that Java calls reliably when an object is no longer needed. The container knows when the program ends, so it can offer that moment.</p>
<h3>All stages in order</h3>
<p>Step through the animation and stop at the fourth stage. It is easy to overlook, and it explains the last part of this chapter.</p>
<div class="viz" data-viz="flow" data-k="lifecycle"></div>
<p>After the start up work the container may wrap the bean in another object, a proxy, and hand out the wrapper. The start up method itself ran on the bare bean. That has a consequence which the <a href="https://docs.spring.io/spring-framework/reference/core/beans/factory-nature.html">reference documentation</a> spells out: extra behaviour that comes with a wrapper, such as a database transaction, is not active inside <code>@PostConstruct</code>. You will understand why once you know what a proxy does.</p>
<h3>An oven that tells its own story</h3>
<p>The class below prints a line at every stage and also the state of a field named <code>hot</code>. A second bean, which runs when the application is ready, bakes a naan.</p>
[[life]]
<p>In line 1 the oven exists, but <code>hot</code> is false. In line 2 the start up method has run and the field is true. Lines 3 and 4 are the work of the day. Notice that the bean which uses the oven never had to ask whether it is hot. The container gives a bean to others only after its <code>@PostConstruct</code> method has finished, so whoever receives an oven receives a hot one. Line 5 was printed although no line of our code asked for it. The program was finished, the container closed, and it called the clean up method on its way out.</p>
<p>In a web application line 5 appears after you press Ctrl+C, following the lines about graceful shutdown from chapter 1. The order makes sense. First the running requests are finished, then the beans that served them are closed. Beans are destroyed in the reverse order of their creation. A bean that uses another is closed before the one it uses, so nobody loses a helper while still working.</p>
<h3>What belongs in each place</h3>
<p>The documentation is strict about <code>@PostConstruct</code>. While it runs, the container is in the middle of creating things and holds a lock. The method should check settings and prepare simple data. It should not start long work, and it should not wait for other threads that may themselves need a bean, because both could then wait for each other for ever. If you want to load a million rows or call a remote service, let the application become ready first. Listen for the event <code>ApplicationReadyEvent</code> or use a CommandLineRunner, as the examples on this page do.</p>
<p>There is a difference between these two in the numbers a customer feels. If ten beans each spend 3 seconds in <code>@PostConstruct</code>, one after the other, the port opens 30 seconds later. A platform that watches the program may decide that it has hung and stop it, and then the start begins again from zero.</p>
<h3>What can go wrong at the end</h3>
<p>Do not trust <code>@PreDestroy</code> with anything that must never be lost. It runs when the program is asked to stop politely. It does not run when the power fails, when the process is killed by force, or when the machine runs out of memory and the system ends it. If an order must survive, write it to the database when it arrives, not when the program closes. Clean up methods are for returning things in good order: closing connections, telling others that you are leaving.</p>
<p>Prototype beans do not get this call at all, as you learned in the part before. Beans from <code>@Bean</code> methods have a small extra. If the class has a public method named <code>close</code> or <code>shutdown</code>, Spring calls it at the end without being told.</p>
<p>Many developers think that <code>@PostConstruct</code> belongs to Spring. It comes from Jakarta EE, in the package <code>jakarta.annotation</code>, and other frameworks understand it too. Older code imports it from <code>javax.annotation</code>. That one no longer has any effect in a current Spring version, and there is no error to tell you.</p>
''', kw=['bean lifecycle', '@PostConstruct', '@PreDestroy', 'init method', 'destroy method', 'jakarta.annotation', 'javax.annotation', 'ApplicationReadyEvent', 'shutdown', 'destruction order', 'start up work']),
    part('conditions', '🔀', 'Beans that depend on a setting, and circles that cannot start', '''
<p>A driving school owns two kinds of cars. The pupils drive real ones on the road, and before that they sit in a simulator. Everything else about the lesson is the same: the wheel, the pedals, the teacher. A slip of paper at the entrance decides each morning which kind is used. The pupil does not have to know.</p>
<p>Software needs the same trick. On a test machine nobody wants to move real money. The wheel and the pedals are the interface, the two kinds of cars are two classes that implement it, and the slip of paper is a setting. The comparison ends at the timing. The school can decide anew for every lesson. A Spring application decides once, at the start, and stays with it.</p>
<h3>Why not simply an if</h3>
<p>You could write one gateway class with an <code>if</code> in it: when the mode is fake, pretend, otherwise pay. That works for one place. Soon there is a second method with the same <code>if</code>, and a third. The code for tests is mixed into the code that moves money, and one wrong branch is enough for a real payment during a test. It is safer when the object that is not wanted does not exist at all. An object that was never created cannot be called by mistake.</p>
<p>In chapter 1 you saw that Boot attaches conditions to its own beans. They are open to you as well. Here two <code>@Bean</code> methods define the same type, and each has a condition on the setting <code>app.payments.mode</code>. We start the same jar three times: without the setting, with fake, and with fake and the report switched on.</p>
[[choose-prop]]
<p>In the first run nobody set the mode. The real gateway matched anyway, because <code>matchIfMissing = true</code> says that a missing setting counts as a yes. In the second run the setting was fake, so the first condition failed and the second held. The class Till, which uses the gateway, is the same in both runs and contains no decision. In the third run the report explains the choice for our own beans just as it does for those of Boot. It says that it found a different value in the property.</p>
<p>Consider what a third value would do. With <code>--app.payments.mode=fkae</code> both conditions fail, there is no gateway, and the program does not start. That is a good outcome, since a typing error is caught at once. It was also a decision to let a missing setting mean real. If you forget the setting on the test machine, real money moves. For something that dangerous you may want the opposite: no <code>matchIfMissing</code> at all, so that every machine has to state its mode.</p>
<p>Use such conditions rarely. Each one doubles the number of forms your program can take, and only the forms you test are known to work. With 5 switches there are 2<sup>5</sup> = 32 forms.</p>
<h3>Two people who wait for each other</h3>
<p>Now a different kind of trouble. At the door of a lift two polite people stand and each says: after you. Neither can go first, and so both stay. In code this happens when the constructor of Waiter needs a Chef and the constructor of Chef needs a Waiter. To create the Waiter, the container needs a finished Chef. To create the Chef, it needs a finished Waiter. No order works. This is a <b>circular dependency</b>.</p>
<div class="viz" data-viz="flow" data-k="circle"></div>
<p>The container notices the circle because it keeps a note of what it is creating at the moment. When it is asked for a waiter while the waiter is still on that note, it knows that it has walked in a circle. The real message even draws it.</p>
[[cycle]]
<p>Read it from top to bottom and follow the arrows. The chef needs the waiter, the waiter needs the chef. In a real project there may be six names in the drawing, and it is worth copying it onto paper.</p>
<h3>Why the setting in the message is a trap</h3>
<p>The last sentence mentions <code>spring.main.allow-circular-references</code>. With field or setter injection Spring can break a circle: it creates an empty waiter first, hands this unfinished object to the chef, and fills the waiter afterwards. For years this happened silently, and many applications had circles that nobody knew of. <a href="https://spring.io/blog/2021/11/19/spring-boot-2-6-is-now-available">Spring Boot 2.6, released on 19 November 2021</a>, changed the default, and its release notes say that circular references between beans are now prohibited. Teams that upgraded saw their hidden circles for the first time, as failed starts on their own machines.</p>
<p>In our example the setting would not even help. Both classes use constructors, and there is no such thing as half a constructor call. An unfinished object cannot be handed out before the constructor has begun to run.</p>
<p>The cure is in the design. Two classes that need each other are usually one job that was split in the wrong place, or two jobs with a third one hidden between them. Ask what exactly the chef wants from the waiter. If he only wants to say that a dish is ready, let both use a third bean, an order board: the chef writes on it and the waiter reads it. The arrows then point from both to the board, and the circle is gone. The other way is an event, a message to whoever is interested, which chapter 12 shows. It is tempting to see the error as an obstacle put up by Spring. It is a drawing of a problem that was in the code already.</p>
''', kw=['@ConditionalOnProperty', 'havingValue', 'matchIfMissing', 'fake bean for tests', 'feature switch', 'circular dependency', 'circular references', 'BeanCurrentlyInCreationException', 'dependency cycle', 'spring.main.allow-circular-references']),
    part('proxies', '🪞', 'Proxies: the assistant who stands in front of your bean', '''
<p>A busy manager has an assistant. Every letter goes to the assistant first. She stamps the date on it, writes it into a book and brings it in. When the manager has answered, she notes the time and sends the answer out. The manager does nothing but answer letters, and the people outside believe they are writing to the manager. But if the manager scribbles a note to himself at his own desk, there is no stamp and no entry in the book. The assistant never saw it.</p>
<p>Your bean is the manager. The assistant is a <b>proxy</b>, an object that has the same methods as your bean, stands in front of it and passes the calls on. The stamp and the book are work that has nothing to do with the content of the letter but must happen for each one. The scribbled note is the trap at the end of this part. Where the picture is too simple: a human assistant can decide to be flexible. A proxy does exactly the same for every call that reaches it.</p>
<h3>Work that belongs to no single class</h3>
<p>Suppose every method of your services should be timed. You could write two lines at the start and two at the end of each. With 60 methods that makes 240 lines that say nothing about your business, and somebody will forget them in method 61. The same goes for opening a database transaction, checking permissions and trying again after a failure. This kind of work cuts across all classes.</p>
<p>An old trick helps, and it needs no framework. Write a second class with the same interface that holds the real object. It does the extra work and calls the real one in between.</p>
[[manual]]
<p>The output shows the timing lines around the work, although RealDesk knows nothing about time. The caller only sees a Desk and cannot tell the difference. This is a proxy written by hand. But a hand made proxy must repeat every method of the interface, and you would need one for each of your classes. That is boring work with a fixed pattern, and so a program can do it.</p>
<h3>What Spring makes at the start</h3>
<p>The idea of keeping such work in one place is called <b>aspect oriented programming</b>, AOP for short. An <b>aspect</b> is the class where you write it. The <b>advice</b> is the method that does the work. The <b>pointcut</b> is a pattern that says which methods it applies to. When the container has created a bean, it checks whether a pointcut fits one of its methods. If so, it creates a new class while the program is running, a subclass of yours, and overrides the methods. The overridden method calls the advice, and the advice calls your real object. Other beans receive the object of this subclass.</p>
<p>Follow one call in the animation. Run it first for a call from outside and then for the self call. Keep an eye on the node with the name of the aspect.</p>
<div class="viz" data-viz="jproxy"></div>
<p>In the first case the call entered at the front and passed the aspect on its way in and on its way out. In the second case the outer call did too. But when <code>place()</code> called <code>this.audit()</code>, the word <code>this</code> meant the object in which the code was running, and that is the real one. The path from the real object to itself does not lead past the proxy.</p>
<h3>The same in a real application</h3>
<p>TimingAspect prints a line before and after every method of OrderDesk. OrderDesk has two methods, and <code>place()</code> calls <code>audit()</code>. The class Front first asks what kind of object it was given and then calls both methods from outside. Before you read the output, count how many times the word timing should appear.</p>
[[proxy]]
<p>The injected class is named <code>OrderDesk$$SpringCGLIB$$0</code>. CGLIB is the tool that builds such subclasses, and this one never existed as a file in your project. If you see such a name in a debugger or an error message, you now know what it is. Then <code>place()</code> was timed. The audit line stands between start and end without timing lines of its own, because it was a self call. When Front called <code>audit()</code> directly, it was timed. So the word appears four times and not six. The same method, with and without its extra work, depending only on who called it.</p>
<h3>Why this matters far beyond timing</h3>
<p>You may never write an aspect of your own. But you will use Spring features that are built in this way, and each of them has the same gap.</p>
<div class="tw"><table class="jt"><tr><th>Annotation</th><th>What the proxy does</th><th>Chapter of this module</th></tr>
<tr><td><code>@Transactional</code></td><td>begins a transaction, then commits or rolls back</td><td>5</td></tr>
<tr><td><code>@PreAuthorize</code></td><td>checks the rights of the caller first</td><td>7</td></tr>
<tr><td><code>@Retryable</code>, <code>@ConcurrencyLimit</code></td><td>tries again, limits how many calls run at once</td><td>10</td></tr>
<tr><td><code>@Cacheable</code></td><td>returns a stored answer without calling you</td><td>11</td></tr>
<tr><td><code>@Async</code></td><td>runs the method on another thread</td><td>12</td></tr></table></div>
<p>Take the first row. A method saves an order and then the payment, and it is marked <code>@Transactional</code>, so that both are saved or neither. If another method of the same class calls it, there is no transaction. When the payment fails, the order stays in the database without one. No exception, no warning. The annotation is right there in the code, and everybody who reads it believes in it. This is how the self call becomes one of the most expensive small mistakes in Spring.</p>
<h3>Three more limits</h3>
<p>The other limits follow from the word subclass. A <code>final</code> class cannot have one, so it cannot get such a proxy. A <code>final</code> or <code>private</code> method cannot be overridden, so the advice never runs for it. We made <code>audit()</code> final and ran the same program again.</p>
[[final]]
<p>Compare the end of both outputs. The direct call to <code>audit()</code> is no longer timed, and again nothing complained. The <a href="https://docs.spring.io/spring-framework/reference/core/aop/proxying.html">documentation</a> describes these limits, and it adds that Spring can also build a proxy from an interface instead of a subclass. Boot uses subclasses by default.</p>
<h3>What to do about it</h3>
<p>The best cure for the self call is to move the method into another bean. The call then goes from one bean to another, and so it meets a proxy. This often makes the code clearer too, because a method that needs its own transaction tends to be a job of its own. The solution to the last assignment shows it. A class can also receive its own proxy as a helper and call through that, but the next reader will wonder why.</p>
<p>A proxy costs a little time for each call. Compared with a database query, you will not notice it. The real price is that something happens which you cannot see in the method. So keep aspects for technical work that is the same everywhere. A discount for loyal customers does not belong in one, because the colleague who looks for it in the order service will never find it.</p>
''', kw=['AOP', 'aspect oriented programming', 'proxy', 'CGLIB', 'SpringCGLIB', '@Aspect', '@Around', 'pointcut', 'advice', 'self invocation', 'self call', '@Transactional proxy', 'final method', 'spring-boot-starter-aspectj', 'AopUtils']),
    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>In this lab you break a working application on purpose and repair it. The messages you meet here are the ones you will see on ordinary working days, and they lose their terror when you have caused them yourself. Plan about 45 minutes.</p>
<div class="lab"><p><b>Lab: a restaurant that wires itself.</b> Start from a project made at start.spring.io without any dependency, artifact <code>diner</code>.</p>
<ol>
<li>Copy PaymentGateway, Kitchen, UpiGateway, OrderService, FirstGuest and the application.yaml from the second part into your project. The interface PaymentGateway has a single method, <code>String pay(int rupees);</code></li>
<li>Run <code>./mvnw -q package</code> and <code>java -jar target/diner-0.0.1-SNAPSHOT.jar</code>. Check that the numbered lines come in the order of this page.</li>
<li>Take the <code>@Component</code> away from UpiGateway and run again. Find the parameter number and the missing type in the message.</li>
<li>Put it back and add CardGateway. Read the new message, then repair it once with <code>@Primary</code> and once with <code>@Qualifier</code>.</li>
<li>Rename the parameter in OrderService from <code>payments</code> to <code>cardGateway</code> and remove both annotations. The application starts. Explain why, and then decide whether you would like to depend on it.</li>
<li>Add the Oven from the part on the life of a bean, stop the program and look for the last line.</li>
<li>Add <code>spring-boot-starter-aspectj</code> to the pom.xml, copy TimingAspect, OrderDesk and Front, and show the self call with two methods of your own.</li>
</ol></div>
<p>Step 5 works because of the name rule. Two beans fit, no hint is given, so Spring compares the name of the parameter with the bean names and finds cardGateway. It is convenient and fragile, since a colleague who tidies up the parameter name changes which bank receives the money.</p>
[[byname]]
<h3>Assignments</h3>
<p>Try each one before you open its solution. The programs in the solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Explain in your own words why the first program of this chapter, the one with the fake gateway, needed only one line to build an OrderService. Then say what that line would look like if the class used field injection.
<details class="sol"><summary>Solution</summary><p>The constructor lists everything the object needs, so <code>new OrderService(new Kitchen(), fake)</code> gives a complete object, and the compiler checks that nothing is missing. With field injection there would be only <code>new OrderService()</code>. It compiles, but both fields are empty, and the first call ends in a NullPointerException. To fill private fields from outside, the test would have to use reflection or start a whole Spring container, which takes a second instead of a millisecond.</p></details></div>
<div><b class="lv">Medium</b>Write two discount rules as beans, one that takes 50 rupees off and one that takes 10 percent off. A third bean receives all rules as a list and applies them to a price of 500. Make sure that the 50 rupees come off first, and work out the final price by hand before you run it.
<details class="sol"><summary>Solution</summary>[[sol-rules]]<p>By hand: 500 − 50 = 450, and 90 percent of 450 is 405. In the other order it would be 500 × 0.9 = 450, then 450 − 50 = 400. The order changes the price by 5 rupees, so it must not be left to chance. <code>@Order</code> sorts the list, and the smaller number comes first. The method tenPercentOff stands first in the file, which shows that the position in the source does not decide here. It is tempting to rely on that position, because without <code>@Order</code> it often happens to work.</p></details></div>
<div><b class="lv">Medium</b>Put the message of the circle right. Waiter and Chef need each other. Change the design so that the program starts, without the setting from the error message.
<details class="sol"><summary>Solution</summary>[[sol-circle]]<p>Both classes now depend on the OrderBoard, and the board depends on nobody. There is an order that works again: the board first, then the other two in any order. The chef still tells the waiter that a dish is ready, but he does it by writing on the board. Moving one of the two needs into a setter would also make the program start, together with the setting. It would keep two classes that cannot be understood or tested apart, and that was the actual problem.</p></details></div>
<div><b class="lv">Hard</b>Repair the self call. After your change, a call to <code>place()</code> must also time <code>audit()</code>.
<details class="sol"><summary>Solution</summary>[[sol-self]]<p>The method moved into its own bean, AuditLog, and OrderDesk receives that bean through its constructor. What the container hands over is the proxy of AuditLog, so the call passes the aspect. Now there are four timing lines from a single call to <code>place()</code>, with the audit nested inside. The other known way is to inject an <code>ObjectProvider&lt;OrderDesk&gt;</code> into OrderDesk and to call <code>getObject().audit(dish)</code>. It works too, but the class then asks the container for itself, and readers must know the whole story of this chapter to understand why.</p></details></div>
</div>
''', kw=['Spring DI lab', 'assignments', 'solutions', 'exercise', 'practice', 'parameter name as bean name', 'order board', 'fix self invocation']),
]

INFO = {'title': 'The container is the manager', 'panels': [
    panel([['e', '📝'], ['t', 'OrderService(Kitchen k, PaymentGateway p)', {'b': 1, 'size': 9}]], 'Ask in the constructor', 'Write down what you need.', 'The container hands it over.'),
    panel([['e', '🎯'], ['t', '@Primary  @Qualifier', {'b': 1, 'size': 10}]], 'Choose', 'One bean, or name it.', 'Or take the whole List.'),
    panel([['e', '🍽️'], ['t', 'singleton / prototype', {'b': 1, 'size': 10}]], 'Scopes', 'One shared kitchen.', 'A fresh plate each time.'),
    panel([['e', '🪞'], ['t', 'OrderDesk$$SpringCGLIB$$0', {'b': 1, 'size': 9}]], 'Proxies', 'Advice runs at the door.', 'this.method() skips it.')],
    'remember': 'Beans ask for their needs in the constructor and the container creates them in the right order. A missing or doubled bean stops start up, and @Primary, @Qualifier or a List fix it. Singletons are shared, so keep them stateless. Advice such as @Transactional lives in a proxy, so a self call skips it.'}

REAL = [
    ['🔁', 'Spring Boot 2.6, 19 November 2021', 'Circular references between beans became an error by default. Teams that upgraded found hidden circles at start up instead of in production.'],
    ['🧱', 'Spring Framework 7.0, 13 November 2025', 'Added programmatic bean registration and core resilience features such as @Retryable and @ConcurrencyLimit, which work through the same proxies as @Transactional.'],
    ['🧪', 'Every team with good tests', 'Constructor injection lets a unit test build a class with fakes in one line, without starting Spring at all. Chapter 8 starts Spring only where it is needed.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to beans, dependency injection and proxies. Every app on this page was really built and run.',
        'Beans, dependency injection और proxies में स्वागत है। इस page का हर app सच में चला है।',
        'Beans ಮತ್ತು dependency injection ಗೆ ಸ್ವಾಗತ.',
        'Beans ଏବଂ dependency injection କୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في الكائنات وحقن الاعتماديات والوكلاء، وكل تطبيق هنا شُغّل فعلًا.',
        'Willkommen zu Beans, Dependency Injection und Proxys. Jede App auf dieser Seite lief wirklich.'),
    say('picture', 'The picture', 'The container is a manager who hires the staff and hands each one what they asked for. The objects it manages are called beans.',
        'Container एक manager है जो staff रखता है और हर एक को उसकी ज़रूरत की चीज़ देता है। इन objects को beans कहते हैं।',
        'Container ಒಬ್ಬ manager ಇದ್ದಂತೆ.',
        'Container ଜଣେ manager ପରି।',
        'الحاوية مدير يوظف العاملين ويعطي كل واحد ما طلبه، والكائنات التي يديرها تسمى beans.',
        'Der Container ist ein Manager, der das Personal einstellt und jedem gibt, was er braucht.'),
    say('wiring', 'Wiring', 'Component scan finds classes marked at Component. Each class lists its needs in the constructor, and the container creates them in the right order.',
        'Component scan at Component वाली classes ढूँढता है। हर class constructor में अपनी ज़रूरतें लिखती है।',
        'Constructor ನಲ್ಲಿ ಅಗತ್ಯಗಳನ್ನು ಬರೆಯಿರಿ.',
        'Constructor ରେ ଆବଶ୍ୟକତା ଲେଖନ୍ତୁ।',
        'يجد فحص المكونات الأصناف المعلّمة بـ Component، ويكتب كل صنف احتياجاته في المُنشئ.',
        'Der Component Scan findet Klassen mit at Component. Jede Klasse nennt ihre Bedürfnisse im Konstruktor.'),
    say('choose', 'Choosing', 'A missing bean or two candidates stop start up with a clear message. Primary, Qualifier, or a List of all beans fix it.',
        'Bean न मिले या दो मिलें तो app शुरू नहीं होता। Primary, Qualifier या List से ठीक करें।',
        'Primary ಅಥವಾ Qualifier ಬಳಸಿ.',
        'Primary କିମ୍ବା Qualifier ବ୍ୟବହାର କରନ୍ତୁ।',
        'غياب الكائن أو وجود اثنين يوقف التشغيل برسالة واضحة، ويحل ذلك Primary أو Qualifier أو قائمة.',
        'Eine fehlende oder doppelte Bean stoppt den Start. Primary, Qualifier oder eine Liste lösen es.'),
    say('scopes', 'Scopes', 'A singleton is one shared object, a prototype is new each time. Keep singletons free of per request data.',
        'Singleton एक साझा object है, prototype हर बार नया। Singleton में request का data न रखें।',
        'Singleton ಒಂದೇ, prototype ಪ್ರತಿ ಬಾರಿ ಹೊಸದು.',
        'Singleton ଗୋଟିଏ, prototype ପ୍ରତିଥର ନୂଆ।',
        'الكائن المفرد مشترك واحد، والنموذج جديد كل مرة، فلا تحفظ بيانات الطلب في المفرد.',
        'Ein Singleton ist ein geteiltes Objekt, ein Prototype jedes Mal neu.'),
    say('life', 'Lifecycle', 'Constructor first, then Post Construct when every dependency is in, and Pre Destroy when the container closes.',
        'पहले constructor, फिर Post Construct, और container बंद होने पर Pre Destroy।',
        'Constructor, Post Construct, Pre Destroy.',
        'Constructor, Post Construct, Pre Destroy।',
        'المُنشئ أولًا، ثم PostConstruct عند اكتمال الاعتماديات، ثم PreDestroy عند إغلاق الحاوية.',
        'Erst der Konstruktor, dann Post Construct, und Pre Destroy beim Schließen.'),
    say('conditions', 'Conditions', 'Your own beans can have conditions on a setting. A circle of constructor needs is refused at start up, so fix the design.',
        'अपने beans पर भी शर्तें लगा सकते हैं। Constructor का घेरा start पर रुक जाता है।',
        'ನಿಮ್ಮ beans ಗೆ ಷರತ್ತುಗಳು.',
        'ନିଜ beans ରେ ସର୍ତ୍ତ।',
        'يمكن لكائناتك أن تحمل شروطًا على إعداد، والدائرة بين المُنشئات تُرفض عند التشغيل.',
        'Eigene Beans können Bedingungen haben. Ein Kreis von Konstruktoren wird beim Start abgelehnt.'),
    say('proxies', 'Proxies', 'A proxy stands in front of your bean and runs advice around each call. A self call on this skips the proxy and its advice.',
        'Proxy आपके bean के आगे खड़ा होकर हर call के आसपास advice चलाता है। This से call proxy को छोड़ देता है।',
        'Proxy ನಿಮ್ಮ bean ಮುಂದೆ ನಿಲ್ಲುತ್ತದೆ.',
        'Proxy ଆପଣଙ୍କ bean ଆଗରେ ଠିଆ ହୁଏ।',
        'يقف الوكيل أمام كائنك وينفذ النصيحة حول كل استدعاء، والاستدعاء الذاتي يتخطاه.',
        'Ein Proxy steht vor deiner Bean und führt Advice um jeden Aufruf aus. Ein Selbstaufruf umgeht ihn.'),
    say('lab', 'Lab', 'Build the diner, break it on purpose, fix it with Primary and Qualifier, and prove the self call trap.',
        'Diner बनाइए, जानबूझकर तोड़िए, Primary और Qualifier से ठीक कीजिए।',
        'Diner ಮಾಡಿ, ಸರಿಪಡಿಸಿ.',
        'Diner ବନାନ୍ତୁ, ଠିକ୍ କରନ୍ତୁ।',
        'ابنِ المطعم، واكسره عمدًا، وأصلحه بـ Primary وQualifier.',
        'Baue das Diner, mach es absichtlich kaputt und repariere es.'),
]

QUIZ = spread([
    quiz('e', 'What is a bean in Spring?', ['An object that the container creates and looks after', 'Any object in the program', 'A class without methods', 'A setting in application.yaml'], 0, 'Who made it?', 'It is an ordinary Java object, and what makes it a bean is who creates it. An object that you make with new is not one, even if its class carries @Component. That is why any object is a tempting answer and still wrong.'),
    quiz('e', 'Which annotation makes component scan pick up a class?', ['@Component, or one that contains it, such as @Service', '@Override', '@Bean', '@Autowired'], 0, 'The badge.', 'The scan looks for @Component, also inside other annotations. @Bean belongs on a method and not on a class. @Autowired marks where a helper goes in, it does not register anything.'),
    quiz('e', 'Why is constructor injection better than field injection?', ['An object that exists is complete, its fields can be final, and a test can create it with new', 'It is faster at run time', 'Field injection was removed from Spring', 'It needs no container'], 0, 'Think of a test without Spring.', 'The constructor shows every need and the compiler checks it. The speed is the same. Field injection still works, which is why you will meet it in old code. With either form somebody has to create the objects.'),
    quiz('m', 'Two beans implement PaymentGateway, and a constructor asks for one with the parameter name payments and no hint. What happens?', ['The start fails with "required a single bean, but 2 were found"', 'The first in the alphabet is used', 'The one that was created first is used', 'null is passed in'], 0, 'No guessing.', 'Type leaves two candidates, there is no qualifier and no primary bean, and no bean is named payments. Spring stops, because any choice could change silently when a class is added. If the parameter were named cardGateway, the name would decide.'),
    quiz('m', 'A constructor asks for List<PaymentGateway>. What does it get?', ['Every bean of that type', 'Only the @Primary one', 'An error if there are two', 'A new gateway for each call'], 0, 'The wish has changed.', 'A list means everyone who can do it, so two beans are fine and @Primary plays no role. An error would come only for a wish for a single one.'),
    quiz('m', 'A singleton receives a prototype bean through its constructor and uses it for 100 requests. How many objects of the prototype does it use?', ['1', '100', '0', 'One for each thread'], 0, 'When is a helper handed over?', 'Injection happens once, when the singleton is created. 100 is tempting because prototype means new each time, but each time refers to each wish at the container, and there was only one. ObjectProvider makes a new wish for each call.'),
    quiz('m', 'Where is the safest place for the name of the current user in a singleton service?', ['In a method parameter', 'In a private field', 'In a static field', 'In a final field'], 0, 'Many threads, one object.', 'A parameter lives on the thread of its request. A field, private or static, is shared by all requests, so one user can overwrite another. A final field cannot change after the start, so it cannot hold a user at all.'),
    quiz('m', 'When does a @PostConstruct method run?', ['Once, after the constructor and after all helpers are in', 'Before the constructor', 'Before every method call', 'When the application closes'], 0, 'Post means after.', 'At that moment the bean is complete but nobody uses it yet. Before the constructor there is no object. The last answer describes @PreDestroy.'),
    quiz('h', 'Inside a bean, the method a() calls b(), and only b() has @Transactional. Another bean calls a(). What happens?', ['b() runs without a transaction, because the call never leaves the real object', 'b() runs in a transaction as usual', 'The program does not start', 'Spring logs a warning'], 0, 'The note to yourself.', 'The proxy sees the call to a(), which has no annotation. From there on this means the real object. There is neither an error nor a warning, and that makes the mistake dangerous. Moving b() into another bean repairs it.'),
    quiz('h', 'Why does advice not run for a final method?', ['The proxy is a subclass and cannot override it', 'Final methods are private', 'The pointcut skips the word final', 'The JVM removes such methods'], 0, 'What does a CGLIB proxy extend?', 'The proxy works by overriding, and final forbids exactly this. The pattern of the pointcut does match, so everything looks right, and still the call goes straight to your code.'),
    quiz('h', 'Waiter needs Chef in its constructor and Chef needs Waiter. Which change is a real cure?', ['A third bean that both use, so that neither needs the other', 'Setting spring.main.allow-circular-references to true', 'Making one of them a prototype', 'Putting @Primary on the Waiter'], 0, 'Look at the arrows.', 'With an order board both arrows point to it, and an order of creation exists. The setting cannot help here, since neither constructor can begin without the other object. A prototype would need a new partner again and again. @Primary only chooses between several candidates.'),
    quiz('h', 'The class HerbGarden has @Component, but Spring says that the bean could not be found. What do you check first?', ['Whether its package lies in or below the package of the main class', 'Whether the class is public', 'Whether it has a @Bean method', 'Whether the database is running'], 0, 'The building next door.', 'The scan starts at the package of the main class and goes down. A class need not be public to be found. A @Bean method would be a second way to register it, but the annotation is enough once the scan passes by.'),
])

CALC = [
    calc('e', 'The diner printed 5 beans of its own and 57 in the whole container. How many came from Spring and Boot?', '52', 'Subtract.', ['<span class="eq">57 − 5 = 52</span>']),
    calc('e', 'The waiter got one plate through the constructor and asked for a fresh one for each of 3 guests. How many Plate objects were made?', '4', 'One for each wish.', ['<span class="eq">1 + 3 = 4</span>', 'The highest number in the output is 4.']),
    calc('m', 'OrderService has 2 constructor parameters, Kitchen 0, UpiGateway 0 and FirstGuest 2. How many helpers does the container hand over in total?', '4', 'Add the parameters.', ['<span class="eq">2 + 0 + 0 + 2 = 4</span>']),
    calc('m', 'Ten beans each work for 3 seconds in @PostConstruct, one after the other. The rest of the start takes 2 seconds. After how many seconds does the port open?', '32', 'The port opens last.', ['<span class="eq">10 × 3 = 30 s</span>', '<span class="eq">30 + 2 = 32 s</span>']),
    calc('m', 'An application has 6 on and off settings that each switch a bean. In how many different forms can it run?', '64', 'Each setting doubles the number.', ['<span class="eq">2<sup>6</sup> = 64</span>', 'You will not test 64 forms, so keep such switches few.']),
    calc('h', 'A timing aspect adds 0.002 ms to each advised call. A request makes 40 such calls, and 500 requests arrive per second. How many ms of advice run in each second?', '40', 'Multiply all three.', ['<span class="eq">0.002 × 40 × 500 = 40 ms</span>', 'That is 4 percent of one processor core.']),
    calc('h', 'place() is called once from outside and calls this.audit() once. The aspect prints 2 lines for every call that it sees. How many lines does it print?', '2', 'Which calls pass the proxy?', ['The call to place() passes the proxy, which gives 2 lines.', 'The call to audit() is a self call and gives 0.', '<span class="eq">2 + 0 = 2</span>']),
    calc('x', 'Rules are applied in this order: 50 rupees off, then 10 percent off. The price is 800. What does the guest pay?', '675', 'One rule after the other.', ['<span class="eq">800 − 50 = 750</span>', '<span class="eq">750 × 0.9 = 675</span>', 'In the other order it would be 720 − 50 = 670.']),
]

T = {
    'slug': 'java-spring-di', 'title': 'Beans, dependency injection and proxies', 'short': 'Beans and DI', 'emoji': '🫘', 'module': MODULE, 'minutes': 85, 'added': '2026-12-25', 'spring': True,
    'lead': 'The Spring container is a manager who hires your classes as staff and hands each one the helpers it asked for. This chapter runs real Spring Boot 4.2.1 apps to show component scan, constructor injection, the errors when a bean is missing or doubled, scopes, the bean lifecycle, conditions on your own beans, and the proxies behind @Transactional, with the self call trap that catches so many teams.',
    'desc': 'Spring dependency injection with real Spring Boot 4.2.1 runs: the ApplicationContext, inversion of control, component scan, constructor injection, NoSuchBean and NoUniqueBean start up failures, @Primary, @Qualifier, injecting a List and a Map, @Bean and @Configuration, singleton and prototype scopes, ObjectProvider, @PostConstruct and @PreDestroy, @ConditionalOnProperty on your own beans, circular dependencies, AOP with @Aspect and @Around, CGLIB proxies and the self invocation trap.',
    'summary': 'The container as a restaurant manager, component scan and constructor injection, missing and doubled beans with @Primary, @Qualifier and lists, @Bean methods and scopes, the bean lifecycle, conditions on your own beans and circular dependencies, and AOP proxies with the self call trap, all from real runs, with a lab and assignments.',
    'keywords': ['dependency injection', 'Spring beans', 'ApplicationContext', 'inversion of control', 'constructor injection', 'component scan', '@Primary', '@Qualifier', 'bean scope', 'singleton', 'prototype', '@PostConstruct', 'AOP', 'proxy', 'self invocation'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
