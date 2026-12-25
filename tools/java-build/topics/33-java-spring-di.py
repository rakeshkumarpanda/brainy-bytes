# Chapter 33: beans, dependency injection and proxies in Spring Boot 4.2. The container as a restaurant that hires its
# own staff, component scan and bean definitions, constructor injection, what happens when a bean is missing or doubled,
# @Primary, @Qualifier and lists of beans, @Bean methods, scopes, the lifecycle, conditions on your own beans, circular
# dependencies, and AOP proxies with the self call trap. Every app on the page is really built and run.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main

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
                                                   ('@Around("execution(* com.example.diner.OrderDesk.*(..))")', 'The pointcut: every public method of OrderDesk.'),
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

DG = {
    'lifecycle': {'t': 'The life of a singleton bean', 'w': 900, 'h': 250, 'mw': 640,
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
}

PARTS = [
    part('picture', '🍽️', 'A restaurant that hires its own staff', '''
<p>Picture two restaurants. In the first, the cook must find a stove, buy knives and hire a helper before cooking anything. Every cook does this alone, and if the helper is sick, the cook cannot work. In the second restaurant a <b>manager</b> hires everyone at opening time. The cook writes a list, "I need a stove and a helper", and the manager hands those over. To test a new cook, the manager can hand over a practice stove instead.</p>
<p>The Spring <b>container</b> (the ApplicationContext) is that manager. Your classes are the staff. Each class says what it needs in its constructor, and the container creates the objects in the right order and passes them in. This is called <b>dependency injection</b>, and the general idea, letting someone else create and connect your objects, is called <b>inversion of control</b>. The objects the container manages are called <b>beans</b>.</p>
[[nospring]]
<div class="viz" data-viz="jbeans"></div>
<p>If interfaces and constructors still feel new, read <a href="./oops-concepts.html">OOP concepts</a> and the strategy pattern in <a href="./java-design-patterns.html">design patterns</a> first. Dependency injection is those ideas, automated.</p>
''', kw=['dependency injection', 'DI', 'inversion of control', 'IoC', 'Spring container', 'ApplicationContext', 'bean', 'what is a bean', 'restaurant analogy']),
    part('wiring', '🔌', 'Component scan and constructor injection', '''
<p>The container finds your classes with <b>component scan</b>. It starts at the package of the class with <code>@SpringBootApplication</code> and looks in that package and every package below it for <code>@Component</code> and its relatives <code>@Service</code>, <code>@Repository</code>, <code>@Controller</code>, <code>@RestController</code> and <code>@Configuration</code>. For each one it writes a <b>bean definition</b>, then it creates the beans. Here is a real run, with the order the constructors were called:</p>
[[wiring]]
<p>Kitchen and UpiGateway were created before OrderService, because OrderService needs them. You did not write <code>new</code> anywhere, and you did not tell Spring the order. The container read the constructor parameters and worked it out. The bean names are the class names with a small first letter. The container also holds about 50 of Spring's own beans, which is why the total is much bigger than your five.</p>
<div class="tw"><table class="jt"><tr><th>Injection style</th><th>How</th><th>Use it</th></tr>
<tr><td>Constructor</td><td>parameters of the only constructor</td><td>always, for required needs</td></tr>
<tr><td>Setter</td><td><code>@Autowired</code> on a setter</td><td>rarely, for optional needs</td></tr>
<tr><td>Field</td><td><code>@Autowired</code> on a field</td><td>avoid in new code</td></tr></table></div>
[[field]]
<div class="tip">A class outside the main package and its sub packages is not found by the scan. If a bean is "not found" although the class has @Component, check its package first.</div>
''', kw=['component scan', '@Component', '@Service', '@Repository', '@Configuration', 'constructor injection', '@Autowired', 'field injection', 'setter injection', 'bean definition', 'bean name', 'CommandLineRunner', 'creation order']),
    part('choose', '🎯', 'Missing beans, two beans and how to choose', '''
<p>A manager can fail in two ways: nobody can do the job, or two people can and nobody said which one. The container refuses to guess in both cases. It stops at start up with <b>APPLICATION FAILED TO START</b> and a clear message, which is far better than a crash at midnight on the first real order. First, with no PaymentGateway at all:</p>
[[missing]]
<p>Then with two gateways and no hint. The last lines of this message are a general hint about compiler settings, and the Boot parent POM already handles them. The important part is "required a single bean, but 2 were found":</p>
[[two]]
<p>There are three ways out. <code>@Primary</code> marks the default. <code>@Qualifier("name")</code> asks for one bean by name. And when you really want all of them, ask for a <code>List</code> or a <code>Map</code>:</p>
[[choose]]
<p>The creation order changed in this run: UpiGateway came before Kitchen. The container only promises that a bean is created after the beans it needs, not any other order, so never depend on it. Asking for a List of every gateway is how plugins work: add a new class with @Component and it joins the list without any other change.</p>
''', kw=['NoSuchBeanDefinitionException', 'NoUniqueBeanDefinitionException', 'APPLICATION FAILED TO START', 'required a bean of type', 'required a single bean, but 2 were found', '@Primary', '@Qualifier', 'inject a List of beans', 'inject a Map of beans', 'bean name']),
    part('scopes', '🍽️', '@Bean methods and scopes', '''
<p>You cannot put <code>@Component</code> on a class from a library, such as a JsonMapper or an HTTP client. For those, write a <code>@Bean</code> method in a <code>@Configuration</code> class: what it returns becomes a bean (chapter 1 did this for the JsonMapper).</p>
<p>A <b>scope</b> says how many objects of a bean exist. The default, <b>singleton</b>, means one object for the whole app, like the one kitchen every cook shares. <b>prototype</b> means a new object every time someone asks, like a clean plate for every guest. Web apps also have <b>request</b> and <b>session</b> scope: one per HTTP request or per user session.</p>
[[scopes]]
<div class="warn">A singleton is shared by every request at the same time. Never keep per request data, such as the current user or a running total, in a field of a singleton. That is a race between threads (see <a href="./java-concurrency.html">concurrency</a>). Keep singletons stateless, or use request scope.</div>
<p>A prototype injected into a singleton is created only once, when the singleton is made, so it stops being fresh. Use <code>ObjectProvider</code> as above when a singleton needs a new one each time.</p>
''', kw=['@Bean', '@Configuration', 'bean scope', 'singleton', 'prototype', 'request scope', 'session scope', '@Scope', 'ObjectProvider', 'stateless beans', 'thread safety']),
    part('life', '🔥', 'The life of a bean', '''
<p>A bean has a life: it is created, set up, used, and closed down. Like an oven that is delivered, then heated, then used all day, then switched off at closing time.</p>
<div class="viz" data-viz="flow" data-k="lifecycle"></div>
[[life]]
<p>In the constructor, the oven is not hot yet. In <code>@PostConstruct</code> every injected field is ready, so it is the right place to warm a cache or check a setting. <code>@PreDestroy</code> runs when the container closes, so a web app gets it on Ctrl+C, after the graceful shutdown you saw in chapter 1. These two annotations come from <code>jakarta.annotation</code>, part of Jakarta EE.</p>
<div class="tip">Heavy work in <code>@PostConstruct</code> slows start up for everybody. If the work can wait until the app is ready, listen for <code>ApplicationReadyEvent</code> instead, or use a CommandLineRunner as in these examples.</div>
''', kw=['bean lifecycle', '@PostConstruct', '@PreDestroy', 'init method', 'destroy method', 'jakarta.annotation', 'ApplicationReadyEvent', 'shutdown', 'start up work']),
    part('conditions', '🔀', 'Conditions on your own beans, and circles', '''
<p>Chapter 1 showed Boot choosing its own beans with conditions. You can use the same conditions on yours. Here one setting decides between the real payment gateway and a fake one for tests and demos. The conditions report lists your own beans too:</p>
[[choose-prop]]
<p>Now a mistake that the container catches for you. The waiter needs the chef in its constructor, and the chef needs the waiter. Neither can be made first. Spring Boot has refused such circles by default since version 2.6 of November 2021, and the real message even draws the circle:</p>
[[cycle]]
<p>A circle almost always means two classes do each other's jobs. Fix the design: move the shared part into a third bean that both use, or let one side publish an event instead of calling the other (chapter 12). The setting the message mentions exists only as a last resort for old code.</p>
''', kw=['@ConditionalOnProperty', 'havingValue', 'matchIfMissing', 'fake bean for tests', 'circular dependency', 'circular references', 'BeanCurrentlyInCreationException', 'dependency cycle', 'spring.main.allow-circular-references']),
    part('proxies', '🪞', 'Proxies and AOP: the receptionist in front', '''
<p>Some jobs belong to no single class: timing every call, opening a database transaction, checking security, retrying. Writing that code in every method would be messy. <b>Aspect oriented programming</b> (AOP) lets you write it once as <b>advice</b>, and Spring runs it around the chosen methods. It works through a <b>proxy</b>: an object that stands in front of your bean, like a receptionist who stamps every letter before passing it to you.</p>
<div class="viz" data-viz="jproxy"></div>
[[proxy]]
<p>Read the output slowly. The object injected into Front is <code>OrderDesk$$SpringCGLIB$$0</code>, a subclass that Spring made at start up. Calling <code>place()</code> from outside went through the proxy, so it was timed. But inside <code>place()</code>, the call to <code>audit()</code> was a self call on <code>this</code>, the real object, and it was not timed. Called from outside, <code>audit()</code> was timed.</p>
<div class="tw"><table class="jt"><tr><th>Annotation</th><th>What the proxy does</th><th>Chapter</th></tr>
<tr><td><code>@Transactional</code></td><td>begins a transaction, commits or rolls back</td><td>5</td></tr>
<tr><td><code>@PreAuthorize</code></td><td>checks the caller's rights first</td><td>7</td></tr>
<tr><td><code>@Retryable</code>, <code>@ConcurrencyLimit</code></td><td>tries again, limits parallel calls (Framework 7)</td><td>10</td></tr>
<tr><td><code>@Cacheable</code></td><td>returns a stored answer</td><td>11</td></tr>
<tr><td><code>@Async</code></td><td>runs the method on another thread</td><td>12</td></tr></table></div>
<div class="warn">The self call trap is one of the most common Spring bugs in real teams: a <code>@Transactional</code> method called from another method of the same class runs without a transaction, and nothing warns you. Also, proxies only work on public methods that a subclass can override, so final classes and final methods cannot be advised by a CGLIB proxy.</div>
''', kw=['AOP', 'aspect oriented programming', 'proxy', 'CGLIB', 'SpringCGLIB', '@Aspect', '@Around', 'pointcut', 'advice', 'self invocation', 'self call', '@Transactional proxy', 'spring-boot-starter-aspectj', 'AopUtils']),
    part('lab', '🧪', 'Hands on lab and assignments', '''
<div class="lab"><p><b>Lab: a restaurant that wires itself.</b> About 40 minutes. Start from a project made at start.spring.io with no dependencies (only spring-boot-starter), artifact <code>diner</code>.</p>
<ol>
<li>Copy PaymentGateway, Kitchen, UpiGateway, OrderService and FirstGuest from this page into <code>src/main/java/com/example/diner</code>.</li>
<li>Run <code>./mvnw -q package</code> and <code>java -jar target/diner-0.0.1-SNAPSHOT.jar</code>. Check that the numbered lines print in the same order as above.</li>
<li>Delete UpiGateway.java and run again. Read the APPLICATION FAILED TO START message and find the parameter number it names.</li>
<li>Put UpiGateway back, add CardGateway, run, then fix the error first with @Primary and then with @Qualifier.</li>
<li>Make Kitchen a prototype with <code>@Scope("prototype")</code> and print <code>System.identityHashCode(kitchen)</code> in two different beans.</li>
<li>Add spring-boot-starter-aspectj, copy the TimingAspect, and prove the self call trap with your own two methods.</li>
</ol></div>
<div class="assign">
<div><b class="lv">Easy</b>Add a <code>Cashier</code> bean that needs OrderService and prints a bill in a CommandLineRunner.</div>
<div><b class="lv">Medium</b>Write a unit test for OrderService without Spring: <code>new OrderService(new Kitchen(), rupees -&gt; "fake")</code>. Explain why constructor injection made this one line.</div>
<div><b class="lv">Medium</b>Make three DiscountRule beans and have Checkout take a <code>List&lt;DiscountRule&gt;</code>. Use <code>@Order</code> to control the order in the list.</div>
<div><b class="lv">Hard</b>Fix the self call trap in OrderDesk two ways: move audit() into its own AuditLog bean, and inject <code>ObjectProvider&lt;OrderDesk&gt;</code> to call through the proxy. Say which one you prefer and why.</div>
<div><b class="lv">Hard</b>Give a singleton a counter field and hit it from 100 virtual threads. Show the lost updates, then fix them with an AtomicInteger.</div>
</div>
''', kw=['Spring DI lab', 'assignments', 'exercise', 'practice', 'unit test without Spring']),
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

QUIZ = [
    quiz('e', 'What is a bean in Spring?', ['An object that the Spring container creates and manages', 'Any Java class', 'A coffee break', 'A JSON file'], 0, 'Managed object.', 'The container creates it, wires it and closes it.'),
    quiz('e', 'Which annotation makes component scan pick up a class?', ['@Component (or @Service, @Repository, @RestController)', '@Override', '@FunctionalInterface', '@Test'], 0, 'Scan finds stereotypes.', 'They are all specialised forms of @Component.'),
    quiz('e', 'Which injection style does this module use for required needs?', ['Constructor injection', 'Field injection', 'Static fields', 'Global variables'], 0, 'Visible needs, final fields.', 'A unit test can call the constructor with fakes.'),
    quiz('m', 'Two beans implement PaymentGateway and OrderService asks for one with no hint. What happens?', ['Start up fails: required a single bean, but 2 were found', 'The first one alphabetically is used', 'Both are injected', 'A random one is used'], 0, 'No guessing.', 'Use @Primary, @Qualifier or a List.'),
    quiz('m', 'What do you get when a constructor asks for List&lt;PaymentGateway&gt;?', ['Every bean of that type', 'Only the @Primary one', 'An empty list', 'An error'], 0, 'All of them.', 'A Map gives them keyed by bean name.'),
    quiz('m', 'How many objects exist for a bean with the default scope?', ['One, shared by the whole app', 'One per request', 'One per injection point', 'One per thread'], 0, 'Singleton.', 'Prototype gives a new one each time.'),
    quiz('m', 'When does a @PostConstruct method run?', ['After the constructor, once every dependency is injected', 'Before the constructor', 'On every method call', 'Only on shutdown'], 0, 'Post means after.', '@PreDestroy runs when the container closes.'),
    quiz('h', 'Inside a bean, method a() calls this.b(), and b() has @Transactional. What happens?', ['b() runs without a new transaction, because the call does not go through the proxy', 'b() starts a transaction as usual', 'Compile error', 'Spring throws an exception'], 0, 'Self call.', 'Move b() into another bean, or call it through the proxy.'),
    quiz('h', 'What class name did the injected OrderDesk have in the AOP example?', ['com.example.diner.OrderDesk$$SpringCGLIB$$0', 'com.example.diner.OrderDesk', 'java.lang.reflect.Proxy', 'TimingAspect'], 0, 'A subclass made at start up.', 'CGLIB proxies extend your class.'),
    quiz('h', 'A prototype bean is injected into a singleton. How many prototype objects does that singleton see over its life?', ['One, made when the singleton was created, unless it uses ObjectProvider', 'A new one on every method call', 'None', 'One per thread'], 0, 'Injection happens once.', 'ObjectProvider.getObject() asks the container again each time.'),
    quiz('h', 'Waiter needs Chef in its constructor and Chef needs Waiter. What does Boot 4 do by default?', ['Stops start up with "form a cycle" and draws the circle', 'Creates both with nulls', 'Picks one at random', 'Loops forever'], 0, 'Prohibited by default since 2.6.', 'Fix the design with a third bean or an event.'),
    quiz('h', 'Why can a CGLIB proxy not advise a final method?', ['The proxy is a subclass and cannot override a final method', 'Final methods are private', 'AspectJ forbids it by licence', 'It can, there is no limit'], 0, 'Subclass.', 'The same is true for final classes.'),
]

CALC = [
    calc('e', 'The wiring app printed 5 beans of its own and 57 beans in the whole container. How many beans came from Spring and Boot?', '52', 'Subtract.', ['<span class="eq">57 − 5 = 52</span>']),
    calc('e', 'The scopes example asked for 2 Plates by injection and 2 through ObjectProvider. How many Plate objects were made?', '4', 'Prototype: one per request.', ['<span class="eq">2 + 2 = 4</span>', 'The numbers 1 to 4 in the output show it.']),
    calc('m', 'A prototype bean is asked for 3 times per HTTP request, and the app serves 200 requests per second. How many objects per second does the container create for it?', '600', 'Multiply.', ['<span class="eq">3 × 200 = 600</span>', 'Cheap for small objects, but a singleton makes none.']),
    calc('m', 'OrderService has 2 dependencies, Kitchen has 0, UpiGateway has 0 and FirstGuest has 2. How many injections does the container make in total?', '4', 'Add the parameters.', ['<span class="eq">2 + 0 + 0 + 2 = 4</span>']),
    calc('m', 'Checkout received 2 gateways in its List. You add 3 more @Component gateways. How many does the List hold now?', '5', 'Every bean of the type.', ['<span class="eq">2 + 3 = 5</span>']),
    calc('h', 'A timing aspect adds 0.002 ms per advised call. A request makes 40 advised calls and the app serves 500 requests per second. How many ms of advice run per second?', '40', 'Multiply all three.', ['<span class="eq">0.002 × 40 × 500 = 40 ms</span>', 'Spread over many cores, that is small.']),
    calc('h', 'A singleton keeps a plain int counter. 1000 requests each add 1 at the same moment and 37 updates are lost to races. What value is left?', '963', 'Lost updates disappear.', ['<span class="eq">1000 − 37 = 963</span>', 'An AtomicInteger loses none.']),
    calc('x', '5 beans form a chain where each needs the next one. The container creates them one at a time, deepest first, in 3 ms each. How many ms until the first bean of the chain exists?', '15', 'All five must be made first.', ['The first bean needs the second, which needs the third, and so on.', '<span class="eq">5 × 3 = 15 ms</span>']),
]

T = {
    'slug': 'java-spring-di', 'title': 'Beans, dependency injection and proxies', 'short': 'Beans and DI', 'emoji': '🫘', 'module': MODULE, 'minutes': 35, 'added': '2026-12-25', 'spring': True,
    'lead': 'The Spring container is a manager who hires your classes as staff and hands each one the helpers it asked for. This chapter runs real Spring Boot 4.2.1 apps to show component scan, constructor injection, the errors when a bean is missing or doubled, scopes, the bean lifecycle, conditions on your own beans, and the proxies behind @Transactional, with the self call trap that catches so many teams.',
    'desc': 'Spring dependency injection with real Spring Boot 4.2.1 runs: the ApplicationContext, inversion of control, component scan, constructor injection, NoSuchBean and NoUniqueBean start up failures, @Primary, @Qualifier, injecting a List and a Map, @Bean and @Configuration, singleton and prototype scopes, ObjectProvider, @PostConstruct and @PreDestroy, @ConditionalOnProperty on your own beans, circular dependencies, AOP with @Aspect and @Around, CGLIB proxies and the self invocation trap.',
    'summary': 'The container as a restaurant manager, component scan and constructor injection, missing and doubled beans with @Primary, @Qualifier and lists, @Bean methods and scopes, the bean lifecycle, conditions on your own beans and circular dependencies, and AOP proxies with the self call trap, all from real runs, with a lab and assignments.',
    'keywords': ['dependency injection', 'Spring beans', 'ApplicationContext', 'inversion of control', 'constructor injection', 'component scan', '@Primary', '@Qualifier', 'bean scope', 'singleton', 'prototype', '@PostConstruct', 'AOP', 'proxy', 'self invocation'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
