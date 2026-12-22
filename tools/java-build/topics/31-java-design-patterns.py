# Chapter 31: design principles and patterns in modern Java. SOLID with one running example, then the Gang of Four patterns
# teams meet most: Singleton, Factory, Builder, Adapter, Decorator, Strategy, Observer and Command, each as a small program
# that runs, plus where the JDK itself uses them, how records, lambdas and sealed types simplify them, and when not to use them.
from kit import part, j, sh, show, say, quiz, calc, panel

MODULE = ('🛠️', 'Professional Java', 'projava', 'The tools of a working Java developer: dates and time zones, Maven and Gradle builds, tests with JUnit and Mockito, and the design patterns teams use every day.')

CODES = {
    'solid': j('''
// Open for extension, closed for change: new discount rules are new classes, checkout never changes
interface Discount {
    double apply(double total);
}

record FestivalSale(int percent) implements Discount {
    public double apply(double total) { return total * (100 - percent) / 100.0; }
}

record FlatOff(double amount) implements Discount {
    public double apply(double total) { return Math.max(0, total - amount); }
}

class Checkout {
    private final List<Discount> rules;             // depends on the interface, not on concrete rules
    Checkout(List<Discount> rules) { this.rules = rules; }

    double pay(double total) {
        for (Discount d : rules) total = d.apply(total);
        return total;
    }
}

void main() {
    Checkout diwali = new Checkout(List.of(new FestivalSale(20), new FlatOff(100)));
    IO.println("cart of 1500 costs " + diwali.pay(1500));
    Checkout normal = new Checkout(List.of());
    IO.println("same cart on a normal day " + normal.pay(1500));
}
''', 'SOLID in one example: new rules without touching Checkout'),
    'singleton': j('''
enum AppConfig {                       // the simplest safe singleton: Java creates exactly one INSTANCE
    INSTANCE;

    private final Map<String, String> values = new HashMap<>(Map.of("currency", "INR", "taxPercent", "18"));

    String get(String key) { return values.get(key); }
}

void main() {
    AppConfig a = AppConfig.INSTANCE;
    AppConfig b = AppConfig.INSTANCE;
    IO.println("currency " + a.get("currency") + ", tax " + b.get("taxPercent") + "%");
    IO.println("same object? " + (a == b));
    IO.println("the JDK does this too: Runtime has " + (Runtime.getRuntime() == Runtime.getRuntime() ? "one" : "many") + " instance");
}
''', 'Singleton with an enum: exactly one instance'),
    'builder': j('''
record Pizza(String size, String crust, List<String> toppings, boolean extraCheese) {
    static Builder builder(String size) { return new Builder(size); }

    static class Builder {
        private final String size;
        private String crust = "regular";
        private final List<String> toppings = new ArrayList<>();
        private boolean extraCheese;

        Builder(String size) { this.size = size; }
        Builder crust(String c) { crust = c; return this; }          // each step returns the builder
        Builder topping(String t) { toppings.add(t); return this; }
        Builder extraCheese() { extraCheese = true; return this; }

        Pizza build() {
            if (toppings.size() > 5) throw new IllegalStateException("at most 5 toppings");
            return new Pizza(size, crust, List.copyOf(toppings), extraCheese);
        }
    }
}

void main() {
    Pizza p = Pizza.builder("large").crust("thin").topping("paneer").topping("onion").extraCheese().build();
    IO.println(p);
    IO.println(Pizza.builder("small").build());
}
''', 'Builder: readable objects with many optional parts'),
    'factory': j('''
sealed interface Notifier permits Sms, Email, Push {
    void send(String to, String text);

    static Notifier of(String channel) {                 // a static factory method hides which class is made
        return switch (channel.toLowerCase()) {
            case "sms" -> new Sms();
            case "email" -> new Email();
            case "push" -> new Push();
            default -> throw new IllegalArgumentException("unknown channel " + channel);
        };
    }
}

record Sms() implements Notifier {
    public void send(String to, String text) { IO.println("SMS to " + to + ": " + text); }
}
record Email() implements Notifier {
    public void send(String to, String text) { IO.println("Email to " + to + ": " + text); }
}
record Push() implements Notifier {
    public void send(String to, String text) { IO.println("Push to " + to + ": " + text); }
}

void main() {
    for (String channel : List.of("sms", "EMAIL", "push")) {
        Notifier.of(channel).send("Asha", "your order has shipped");
    }
}
''', 'Factory: the caller asks for a kind, not a class'),
    'adapter': j('''
// An old payment library we cannot change: amounts in paise, answers with codes
class LegacyPayGateway {
    int makePayment(String cardNo, long paise) { return paise <= 500_000 ? 0 : 51; }   // 0 = ok, 51 = limit
}

// The interface our new code expects
interface PaymentService {
    boolean pay(String card, double rupees);
}

// The adapter translates between the two, like a travel plug adapter
class LegacyPayAdapter implements PaymentService {
    private final LegacyPayGateway old = new LegacyPayGateway();

    public boolean pay(String card, double rupees) {
        long paise = Math.round(rupees * 100);
        return old.makePayment(card, paise) == 0;
    }
}

void main() {
    PaymentService payments = new LegacyPayAdapter();
    IO.println("pay 1999.50 -> " + payments.pay("4111", 1999.50));
    IO.println("pay 9000    -> " + payments.pay("4111", 9000));
}
''', 'Adapter: make an old class fit a new interface'),
    'decorator': j('''
interface Coffee {
    double cost();
    String describe();
}

record Espresso() implements Coffee {
    public double cost() { return 120; }
    public String describe() { return "espresso"; }
}

// Each decorator wraps another Coffee and adds a little
record Milk(Coffee inner) implements Coffee {
    public double cost() { return inner.cost() + 30; }
    public String describe() { return inner.describe() + " + milk"; }
}

record Caramel(Coffee inner) implements Coffee {
    public double cost() { return inner.cost() + 45; }
    public String describe() { return inner.describe() + " + caramel"; }
}

void main() {
    Coffee order = new Caramel(new Milk(new Milk(new Espresso())));
    IO.println(order.describe() + " = " + order.cost() + " rupees");
}
''', 'Decorator: add features by wrapping, layer by layer'),
    'strategy': j('''
void main() {
    // Each strategy is one way to compute shipping. With lambdas they need no classes at all.
    Map<String, DoubleUnaryOperator> shipping = new LinkedHashMap<>();
    shipping.put("standard", kg -> 40 + 10 * kg);
    shipping.put("express", kg -> 90 + 20 * kg);
    shipping.put("member", kg -> 0);

    double kg = 2.5;
    for (var e : shipping.entrySet()) {
        IO.println(e.getKey() + " shipping for " + kg + " kg: " + e.getValue().applyAsDouble(kg));
    }

    // The JDK's favourite strategy: a Comparator chooses how to sort
    List<String> cities = new ArrayList<>(List.of("Pune", "Delhi", "Chennai", "Goa"));
    cities.sort(Comparator.comparing(String::length).thenComparing(Comparator.reverseOrder()));
    IO.println("by length, then Z to A: " + cities);
}
''', 'Strategy: swap the algorithm, keep the code that uses it'),
    'observer': j('''
record OrderPlaced(String id, double amount) {}

class EventBus {
    private final List<Consumer<OrderPlaced>> listeners = new ArrayList<>();
    void subscribe(Consumer<OrderPlaced> l) { listeners.add(l); }
    void publish(OrderPlaced e) { listeners.forEach(l -> l.accept(e)); }
}

void main() {
    EventBus bus = new EventBus();
    bus.subscribe(e -> IO.println("email: receipt for " + e.id()));
    bus.subscribe(e -> IO.println("stock: reserve items of " + e.id()));
    bus.subscribe(e -> { if (e.amount() > 5000) IO.println("fraud check: review " + e.id()); });

    bus.publish(new OrderPlaced("A-101", 1200));
    bus.publish(new OrderPlaced("A-102", 8800));
}
''', 'Observer: one event, many listeners, no direct links'),
    'command': j('''
interface Command {
    void run();
    void undo();
}

class TextEditor {
    final StringBuilder text = new StringBuilder();
    private final Deque<Command> history = new ArrayDeque<>();

    void type(String s) {
        Command c = new Command() {
            public void run() { text.append(s); }
            public void undo() { text.setLength(text.length() - s.length()); }
        };
        c.run();
        history.push(c);                       // remember it so it can be undone
    }

    void undo() {
        if (!history.isEmpty()) history.pop().undo();
    }
}

void main() {
    TextEditor ed = new TextEditor();
    ed.type("Hello");
    ed.type(", world");
    ed.type("!!!");
    IO.println(ed.text);
    ed.undo();
    IO.println(ed.text);
    ed.undo();
    IO.println(ed.text);
}
''', 'Command: actions as objects, so they can be undone'),
}

DG = {
    'families': {'t': 'Three families of patterns', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['gof', 340, 20, 220, 56, 'Gang of Four, 1994', {'c': 5, 'sub': '23 patterns'}],
              ['cre', 30, 170, 250, 80, 'Creational', {'c': 1, 'sub': 'Singleton, Factory, Builder'}],
              ['str', 325, 170, 250, 80, 'Structural', {'c': 2, 'sub': 'Adapter, Decorator, Facade, Proxy'}],
              ['beh', 620, 170, 250, 80, 'Behavioural', {'c': 3, 'sub': 'Strategy, Observer, Command, Template'}]],
        'e': [['gof', 'cre', {'id': 'a'}], ['gof', 'str', {'id': 'b'}], ['gof', 'beh', {'id': 'c'}]],
        'st': [[['gof'], 'In 1994 four authors, Gamma, Helm, Johnson and Vlissides, published 23 reusable designs. People call them the Gang of Four.'],
               [['cre', 'a'], 'Creational patterns are about making objects: how many, which class, and how to build complex ones.'],
               [['str', 'b'], 'Structural patterns are about fitting objects together: wrapping, translating and hiding complexity.'],
               [['beh', 'c'], 'Behavioural patterns are about how objects talk: who decides, who is told, and how actions are stored.']]},
}

PARTS = [
    part('why', '🧭', 'What design patterns are', '''
<p>Builders of houses do not invent a new kind of staircase for every home. They reuse designs that are known to work. A <b>design pattern</b> is the same idea for code: a named, tested answer to a problem that keeps coming back, such as "how do I add features without changing old code" or "how do many parts react to one event".</p>
<div class="viz" data-viz="flow" data-k="families"></div>
<p>Patterns give a team a shared vocabulary. Saying "put a decorator around the repository" in a code review explains a whole design in five words. Interviewers ask about them often, and frameworks such as Spring are built from them.</p>
''', kw=['design patterns', 'Gang of Four', 'GoF', 'creational patterns', 'structural patterns', 'behavioural patterns', 'shared vocabulary']),
    part('solid', '🧱', 'SOLID: five rules behind good design', '''
<p>Robert C. Martin gathered five principles that make code easy to change. The first letters spell <b>SOLID</b>.</p>
<div class="tw"><table class="jt"><tr><th>Letter</th><th>Principle</th><th>In plain words</th></tr>
<tr><td>S</td><td>Single responsibility</td><td>a class has one reason to change</td></tr>
<tr><td>O</td><td>Open closed</td><td>add new behaviour with new code, not by editing working code</td></tr>
<tr><td>L</td><td>Liskov substitution</td><td>a subclass must work wherever its parent works</td></tr>
<tr><td>I</td><td>Interface segregation</td><td>many small interfaces beat one huge one</td></tr>
<tr><td>D</td><td>Dependency inversion</td><td>depend on interfaces, not on concrete classes</td></tr></table></div>
[[solid]]
<p>Checkout has one job (S). A new sale is a new record, and Checkout is never edited (O). Every Discount can stand in for any other (L). The interface has a single method (I). Checkout holds a <code>List&lt;Discount&gt;</code>, not concrete classes (D). A classic Liskov break is a Square class that extends Rectangle: setting the width of a "rectangle" suddenly changes its height too.</p>
''', kw=['SOLID', 'single responsibility', 'open closed principle', 'Liskov substitution', 'interface segregation', 'dependency inversion', 'Robert C. Martin', 'square rectangle problem']),
    part('creational', '🏭', 'Creational: Singleton, Factory and Builder', '''
<p>A <b>Singleton</b> makes sure there is exactly one object of a class, such as one configuration or one connection pool. In Java the safest way is an <code>enum</code> with one value, which is thread safe and cannot be copied by serialization or reflection.</p>
[[singleton]]
<p>A <b>Factory</b> creates objects for you, so the caller asks for a kind ("sms") instead of naming a class. <code>List.of</code>, <code>Path.of</code> and <code>HttpClient.newHttpClient()</code> are factories in the JDK. A sealed interface lets the compiler check every kind is handled.</p>
[[factory]]
<p>A <b>Builder</b> helps when an object has many optional parts. Compare <code>new Pizza("large", "thin", list, true)</code>, where nobody remembers what <code>true</code> means, with the builder below that reads like an order at the counter.</p>
[[builder]]
<p>Use Singletons sparingly. A hidden global object makes testing hard, which is why frameworks such as Spring create one shared object for you and pass it in instead.</p>
''', kw=['Singleton', 'enum singleton', 'Factory method', 'static factory', 'Abstract factory', 'Builder pattern', 'fluent builder', 'telescoping constructor', 'sealed interface factory', 'List.of', 'HttpRequest.newBuilder']),
    part('structural', '🔌', 'Structural: Adapter and Decorator', '''
<p>An <b>Adapter</b> works like a travel plug adapter: your charger stays the same, the wall socket stays the same, and a small piece in between makes them fit. In code it wraps an old or third party class so it matches the interface your code expects.</p>
[[adapter]]
<p>A <b>Decorator</b> wraps an object to add something while keeping the same interface, like adding milk and caramel to a coffee. Each layer calls the one inside and adds its own part. Java's I/O classes work this way: <code>new BufferedReader(new InputStreamReader(new FileInputStream(f)))</code> is three decorators.</p>
<div class="viz" data-viz="jdecor"></div>
[[decorator]]
<p>Two more structural patterns to know by name. A <b>Facade</b> gives one simple door to a complex system, like a single <code>placeOrder()</code> that talks to stock, payment and delivery. A <b>Proxy</b> stands in front of an object to add checks, caching or lazy loading, which is how Spring adds transactions to your methods.</p>
''', kw=['Adapter pattern', 'Decorator pattern', 'wrapper', 'java.io decorators', 'BufferedReader', 'Facade pattern', 'Proxy pattern', 'dynamic proxy', 'Spring AOP']),
    part('behavioural', '📣', 'Behavioural: Strategy, Observer and Command', '''
<p>A <b>Strategy</b> is one of several ways to do a job, chosen at run time, like a map app offering the fastest, the shortest or the toll free route. With lambdas a strategy is just a function. <code>Comparator</code> is the strategy you will use most.</p>
[[strategy]]
<p>An <b>Observer</b> setup lets many listeners react to one event without the sender knowing them, like a YouTube channel and its subscribers. Adding a fraud check later means adding a listener, not editing the order code.</p>
<div class="viz" data-viz="jobserver"></div>
[[observer]]
<p>A <b>Command</b> turns an action into an object, so it can be queued, logged, retried or undone. The undo button in every editor works this way, and <code>Runnable</code> tasks given to an executor are commands too.</p>
[[command]]
''', kw=['Strategy pattern', 'Comparator', 'lambdas as strategies', 'Observer pattern', 'publish subscribe', 'event bus', 'listeners', 'Command pattern', 'undo', 'Runnable', 'Template method']),
    part('modern', '✨', 'Patterns in the JDK and in modern Java', '''
<p>You already use patterns every day in the JDK:</p>
<div class="tw"><table class="jt"><tr><th>Pattern</th><th>Where the JDK uses it</th></tr>
<tr><td>Iterator</td><td><code>for (x : list)</code> uses <code>list.iterator()</code></td></tr>
<tr><td>Builder</td><td><code>StringBuilder</code>, <code>HttpRequest.newBuilder()</code>, <code>Stream.builder()</code></td></tr>
<tr><td>Factory</td><td><code>List.of</code>, <code>Path.of</code>, <code>Executors.newFixedThreadPool</code></td></tr>
<tr><td>Decorator</td><td><code>BufferedReader</code>, <code>Collections.unmodifiableList</code></td></tr>
<tr><td>Adapter</td><td><code>Arrays.asList</code>, <code>InputStreamReader</code></td></tr>
<tr><td>Strategy</td><td><code>Comparator</code>, <code>RejectedExecutionHandler</code></td></tr>
<tr><td>Template method</td><td><code>AbstractList</code>, <code>HttpServlet.service</code></td></tr>
<tr><td>Proxy</td><td><code>java.lang.reflect.Proxy</code></td></tr></table></div>
<p>Modern Java makes many patterns shorter. <b>Records</b> remove boilerplate from value objects and decorators. <b>Lambdas</b> replace one method Strategy and Command classes. <b>Sealed interfaces</b> with pattern matching <code>switch</code> replace most uses of the Visitor pattern, because the compiler checks that every case is handled.</p>
<p>Patterns are tools, not goals. Adding a factory, a builder and three interfaces for a class that has one simple use makes code harder to read. Reach for a pattern when you feel the problem it solves.</p>
''', kw=['patterns in the JDK', 'Iterator', 'Template method', 'Visitor pattern', 'records', 'lambdas', 'sealed interfaces', 'pattern matching switch', 'over engineering', 'anti patterns']),
    part('scenario', '🎬', 'Real world scenario: a growing food delivery app', '''
<div class="scenario"><b>The situation</b>A food delivery app starts with one city, card payments and SMS updates. A year later it needs UPI, wallets, push notifications, festival discounts and an undoable cart.</div>
<div class="tw"><table class="jt"><tr><th>New need</th><th>Pattern</th><th>Result</th></tr>
<tr><td>UPI and wallets beside cards</td><td>Strategy with a Factory</td><td>a new payment method is one new class</td></tr>
<tr><td>An old bank library</td><td>Adapter</td><td>the rest of the code never sees its odd API</td></tr>
<tr><td>Email, push and analytics on every order</td><td>Observer</td><td>new listeners, the order code untouched</td></tr>
<tr><td>Combo discounts</td><td>Decorator or a list of rules</td><td>rules stack in any order</td></tr>
<tr><td>Undo in the cart</td><td>Command</td><td>every change can be reversed</td></tr>
<tr><td>Restaurant objects with 15 optional fields</td><td>Builder</td><td>readable, valid objects</td></tr></table></div>
<p>Each change touched new code rather than old, tested code. That is the real promise of patterns and SOLID: code that is safe to change.</p>
''', kw=['design patterns scenario', 'food delivery app', 'payment strategy', 'extensible design', 'maintainability', 'refactoring to patterns']),
]

INFO = {'title': 'Reusable answers to common problems', 'panels': [
    panel([['e', '🧱'], ['t', 'S O L I D', {'b': 1}]], 'Principles', 'Five rules for change.', 'Depend on interfaces.'),
    panel([['e', '🏭'], ['t', 'Pizza.builder("large")...build()', {'b': 1, 'size': 9}]], 'Creational', 'Make objects well.', 'Singleton, Factory, Builder.'),
    panel([['e', '🔌'], ['t', 'new Milk(new Espresso())', {'b': 1, 'size': 10}]], 'Structural', 'Fit and wrap objects.', 'Adapter, Decorator, Facade.'),
    panel([['e', '📣'], ['t', 'bus.publish(event)', {'b': 1}]], 'Behavioural', 'How objects talk.', 'Strategy, Observer, Command.')],
    'remember': 'SOLID keeps code safe to change. Creational patterns make objects, structural patterns fit and wrap them, behavioural patterns organise how they talk. Records, lambdas and sealed types make most patterns short in modern Java. Use a pattern only when you feel its problem.'}

REAL = [
    ['☕', 'The JDK', 'java.io is built from decorators, Comparator is a strategy, and List.of is a factory. Knowing the patterns makes the JDK easier to read.'],
    ['🌱', 'The Spring framework', 'Creates singleton beans, injects dependencies through interfaces, and wraps your classes in proxies to add transactions and security.'],
    ['📝', 'Every text editor', 'Stores each edit as a command object so that undo and redo can walk back and forth through the history.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to design principles and patterns in modern Java. Every pattern here is a small program that really runs.',
        'Modern Java में design principles और patterns में स्वागत है। यहाँ हर pattern एक छोटा program है जो सच में चलता है।',
        'Modern Java design pattern ಗಳಿಗೆ ಸ್ವಾಗತ.',
        'Modern Java design pattern କୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في مبادئ التصميم وأنماطه في Java الحديثة، وكل نمط هنا برنامج صغير يعمل فعلًا.',
        'Willkommen zu Entwurfsprinzipien und Mustern in modernem Java. Jedes Muster hier ist ein kleines Programm, das wirklich läuft.'),
    say('why', 'Patterns', 'A design pattern is a named, tested answer to a problem that keeps coming back. There are creational, structural and behavioural patterns.',
        'Design pattern बार बार आने वाली समस्या का नाम वाला, परखा हुआ हल है। Creational, structural और behavioural patterns होते हैं।',
        'Pattern ಪದೇ ಪದೇ ಬರುವ ಸಮಸ್ಯೆಗೆ ಪರಿಹಾರ.',
        'Pattern ବାରମ୍ବାର ଆସୁଥିବା ସମସ୍ୟାର ସମାଧାନ।',
        'نمط التصميم حل مُسمّى ومُجرّب لمشكلة تتكرر، وهناك أنماط إنشائية وبنيوية وسلوكية.',
        'Ein Entwurfsmuster ist eine benannte, erprobte Lösung für ein wiederkehrendes Problem: erzeugend, strukturell oder verhaltensbezogen.'),
    say('solid', 'SOLID', 'SOLID means single responsibility, open closed, Liskov substitution, interface segregation and dependency inversion. Together they make code safe to change.',
        'SOLID का मतलब single responsibility, open closed, Liskov substitution, interface segregation और dependency inversion है।',
        'SOLID ಐದು ನಿಯಮಗಳು.',
        'SOLID ପାଞ୍ଚ ନିୟମ।',
        'تعني SOLID المسؤولية الواحدة والانفتاح والانغلاق واستبدال ليسكوف وفصل الواجهات وعكس الاعتماديات.',
        'SOLID steht für Single Responsibility, Open Closed, Liskov, Interface Segregation und Dependency Inversion.'),
    say('creational', 'Creational', 'A singleton has exactly one object, best made with an enum. A factory picks the class for you. A builder makes objects with many optional parts readable.',
        'Singleton का एक ही object होता है, enum से सबसे अच्छा। Factory आपके लिए class चुनता है। Builder कई optional हिस्सों वाले objects को पढ़ने लायक बनाता है।',
        'Singleton ಒಂದೇ object, factory class ಆರಿಸುತ್ತದೆ, builder ಓದಲು ಸುಲಭ.',
        'Singleton ଗୋଟିଏ object, factory class ବାଛେ, builder ପଢ଼ିବା ସହଜ।',
        'للمفرد كائن واحد فقط ويُصنع بأفضل شكل بتعداد، ويختار المصنع الصنف لك، ويجعل الباني الكائنات كثيرة الأجزاء الاختيارية مقروءة.',
        'Ein Singleton hat genau ein Objekt, am besten per Enum. Eine Fabrik wählt die Klasse. Ein Builder macht Objekte mit vielen optionalen Teilen lesbar.'),
    say('structural', 'Structural', 'An adapter makes an old class fit a new interface. A decorator wraps an object to add features, layer by layer.',
        'Adapter पुरानी class को नए interface में फिट करता है। Decorator object को लपेटकर परत दर परत features जोड़ता है।',
        'Adapter ಹೊಂದಿಸುತ್ತದೆ, decorator ಸುತ್ತುತ್ತದೆ.',
        'Adapter ମେଳ କରେ, decorator ଘେରେ।',
        'يجعل المحوّل صنفًا قديمًا يلائم واجهة جديدة، ويغلّف المزخرف الكائن ليضيف ميزات طبقة بعد طبقة.',
        'Ein Adapter passt eine alte Klasse an eine neue Schnittstelle an. Ein Decorator umhüllt ein Objekt und fügt Schicht für Schicht Funktionen hinzu.'),
    say('behavioural', 'Behavioural', 'A strategy swaps the algorithm, an observer tells many listeners about one event, and a command stores an action so it can be undone.',
        'Strategy algorithm बदलता है, observer एक event के बारे में कई listeners को बताता है, और command action को सहेजता है ताकि undo हो सके।',
        'Strategy, observer, command.',
        'Strategy, observer, command।',
        'تبدّل الاستراتيجية الخوارزمية، ويخبر المراقب مستمعين كثيرين بحدث واحد، ويحفظ الأمر فعلًا ليمكن التراجع عنه.',
        'Eine Strategie tauscht den Algorithmus, ein Observer informiert viele Zuhörer über ein Ereignis, ein Command speichert eine Aktion für Undo.'),
    say('modern', 'Modern Java', 'The JDK uses patterns everywhere. Records, lambdas and sealed interfaces make most patterns much shorter. Use a pattern only when you feel its problem.',
        'JDK हर जगह patterns इस्तेमाल करता है। Records, lambdas और sealed interfaces ज़्यादातर patterns को छोटा बनाते हैं।',
        'Records, lambdas pattern ಚಿಕ್ಕದಾಗಿಸುತ್ತವೆ.',
        'Records, lambdas pattern ଛୋଟ କରନ୍ତି।',
        'تستخدم JDK الأنماط في كل مكان، وتجعل السجلات والتعابير اللامدية والواجهات المختومة معظم الأنماط أقصر بكثير.',
        'Das JDK nutzt überall Muster. Records, Lambdas und versiegelte Schnittstellen machen die meisten Muster viel kürzer.'),
    say('scenario', 'Scenario', 'As a delivery app grows, each new need becomes new code through a pattern, and old tested code stays untouched.',
        'जैसे जैसे delivery app बढ़ता है, हर नई ज़रूरत pattern के ज़रिए नया code बनती है और पुराना code वैसा ही रहता है।',
        'ಹೊಸ ಅಗತ್ಯ ಹೊಸ code ಆಗುತ್ತದೆ.',
        'ନୂଆ ଆବଶ୍ୟକତା ନୂଆ code ହୁଏ।',
        'مع نمو تطبيق التوصيل تصبح كل حاجة جديدة شيفرة جديدة عبر نمط، وتبقى الشيفرة القديمة المختبرة كما هي.',
        'Wenn eine Liefer-App wächst, wird jede neue Anforderung über ein Muster zu neuem Code, und alter getesteter Code bleibt unberührt.'),
]

QUIZ = [
    quiz('e', 'Which pattern lets many listeners react to one event?', ['Observer', 'Builder', 'Singleton', 'Adapter'], 0, 'Subscribers.', 'The sender does not need to know who listens.'),
    quiz('e', 'What does the S in SOLID stand for?', ['Single responsibility', 'Static', 'Simple', 'Subclass'], 0, 'One reason to change.', 'A class should do one job.'),
    quiz('e', 'Which pattern is like a travel plug adapter?', ['Adapter', 'Decorator', 'Command', 'Factory'], 0, 'It makes two shapes fit.', 'It translates one interface into another.'),
    quiz('m', 'What is the safest way to write a singleton in Java?', ['An enum with one value', 'A public static field set in main', 'A class with a public constructor', 'A static method that returns new objects'], 0, 'Effective Java advice.', 'An enum is thread safe and survives serialization and reflection.'),
    quiz('m', 'Which JDK type is the most common Strategy?', ['Comparator', 'String', 'Thread', 'Integer'], 0, 'It decides how to sort.', 'list.sort(comparator) uses whichever strategy you pass.'),
    quiz('m', 'Why use a Builder for an object with eight optional fields?', ['Calls stay readable and the object can be checked before it is made', 'It makes the object faster', 'It avoids garbage collection', 'Java requires it'], 0, 'Telescoping constructors.', 'Positional arguments like true, false, null are hard to read.'),
    quiz('m', '<code>new BufferedReader(new InputStreamReader(in))</code> is an example of which pattern?', ['Decorator', 'Singleton', 'Observer', 'Command'], 0, 'Wrapping layers.', 'Each wrapper adds a feature and keeps the Reader interface.'),
    quiz('h', 'A Square class extends Rectangle, and setting the width also changes the height. Which principle breaks?', ['Liskov substitution', 'Single responsibility', 'Interface segregation', 'Open closed'], 0, 'Substitutes must behave the same.', 'Code written for any Rectangle gets surprised by a Square.'),
    quiz('h', 'What modern Java feature replaces most uses of the Visitor pattern?', ['Sealed interfaces with pattern matching switch', 'var', 'Text blocks', 'Virtual threads'], 0, 'Exhaustive switch.', 'The compiler checks that every permitted type is handled.'),
    quiz('h', 'Which pattern makes undo and redo easy?', ['Command', 'Adapter', 'Singleton', 'Facade'], 0, 'Actions as objects.', 'Each command knows how to reverse itself.'),
]

CALC = [
    calc('e', 'An espresso costs 120 rupees, milk adds 30 and caramel adds 45. What does an espresso with milk and caramel cost?', '195', 'Add each layer.', ['<span class="eq">120 + 30 + 45 = 195</span>']),
    calc('e', 'How many patterns are in the Gang of Four book?', '23', 'Five creational, seven structural, eleven behavioural.', ['<span class="eq">5 + 7 + 11 = 23</span>']),
    calc('m', 'What does this print?', '1100.0', 'A 20 percent sale, then 100 off.', ['<span class="eq">1500 × 80 ÷ 100 = 1200</span>', '<span class="eq">1200 − 100 = 1100.0</span>'], code='double t = 1500;\nt = t * (100 - 20) / 100.0;\nt = Math.max(0, t - 100);\nSystem.out.println(t);', run=True),
    calc('m', 'Standard shipping is 40 plus 10 per kg. What does a 2.5 kg parcel cost?', '65', 'Fixed part plus weight part.', ['<span class="eq">40 + 10 × 2.5 = 65</span>']),
    calc('m', 'An app has 4 payment methods and 3 notification channels. Using one class per combination would need how many classes?', '12', 'Multiply.', ['<span class="eq">4 × 3 = 12</span>', 'With strategies for each side you need only 4 + 3 = 7.']),
    calc('h', 'With strategies for each side, how many classes do 4 payment methods and 3 channels need?', '7', 'Add instead of multiply.', ['<span class="eq">4 + 3 = 7</span>']),
    calc('h', 'An editor stores the commands "Hello", ", world" and "!!!". After two undos, how many characters are left?', '5', 'Undo removes the last two.', ['<span class="eq">"Hello" has 5 characters</span>']),
    calc('x', 'What does this print?', '[Goa, Pune, Delhi, Chennai]', 'Shortest first, then Z to A among equal lengths.', ['Goa (3), Pune (4), Delhi (5), Chennai (7).'], code='var c = new ArrayList<>(List.of("Pune", "Delhi", "Chennai", "Goa"));\nc.sort(Comparator.comparing(String::length).thenComparing(Comparator.reverseOrder()));\nSystem.out.println(c);', run=True),
]

T = {
    'slug': 'java-design-patterns', 'title': 'Design principles and patterns in modern Java', 'short': 'Design patterns', 'emoji': '🧩', 'module': MODULE, 'minutes': 30, 'added': '2026-12-15',
    'lead': 'Good code is code that is safe to change. This chapter explains the SOLID principles and the design patterns teams use every day, Singleton, Factory, Builder, Adapter, Decorator, Strategy, Observer and Command, each as a small program that runs, then shows where the JDK uses them and how records, lambdas and sealed types make them shorter.',
    'desc': 'Design principles and patterns in Java: SOLID with a running example, Singleton with an enum, factory methods with sealed interfaces, Builder, Adapter, Decorator, Facade and Proxy, Strategy with lambdas and Comparator, Observer with an event bus, Command with undo, patterns inside the JDK, how modern Java replaces Visitor, and when not to use a pattern.',
    'summary': 'What design patterns are and the three families, SOLID with a discount example, Singleton, Factory and Builder, Adapter and Decorator, Strategy, Observer and Command, patterns in the JDK and modern Java, and a food delivery app that grows with patterns.',
    'keywords': ['design patterns', 'SOLID', 'Singleton', 'Factory', 'Builder', 'Adapter', 'Decorator', 'Strategy', 'Observer', 'Command', 'Gang of Four', 'Liskov', 'dependency inversion', 'sealed interface', 'Visitor'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
