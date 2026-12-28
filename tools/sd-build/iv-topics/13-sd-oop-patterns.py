# Interviews 8.13: object oriented design and patterns, from zero to the ones that the low level design round needs. Checked
# against David L. Parnas, "On the Criteria To Be Used in Decomposing Systems into Modules" (Communications of the ACM 15,
# December 1972), Barbara Liskov and Jeannette Wing, "A Behavioral Notion of Subtyping" (ACM TOPLAS 16, November 1994),
# Robert C. Martin, "The Single Responsibility Principle" (8 May 2014), the Java API documentation of java.util.Properties and
# java.util.Observable (deprecated since version 9), the interview of Bill Venners with Erich Gamma, "How to Use Design
# Patterns" (Artima, 23 May 2005) and "Design Patterns 15 Years Later" (InformIT, 22 October 2009). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, story, field, cfg, setup, lab, tmpl
from lldkit import four

chapter('sd-oop-patterns')
K = Kit()

K.code('loose', r'''
# A lunch card as open data. Three places in the program change it, and each one looks right on its own.
card = {"owner": "Mira", "cents": 1200}

def canteen(card):                      # file canteen.py
    if card["cents"] > 0:
        card["cents"] -= 650

def kiosk(card):                        # file kiosk.py
    if card["cents"] >= 250:
        card["cents"] -= 250

def correction(card, cents):            # file office.py
    card["cents"] += cents

canteen(card)
print("after lunch:       ", card["cents"])
canteen(card)
print("after second lunch:", card["cents"])
correction(card, -900)                  # meant as plus 900
print("after correction:  ", card["cents"])
''')
K.code('card', r'''
# The same card as an object. The number and the rules for it live in one place.
class LunchCard:
    def __init__(self, owner, cents=0):
        self.owner = owner
        self._cents = 0
        if cents:
            self.top_up(cents)

    @property
    def cents(self):
        return self._cents

    def top_up(self, cents):
        if cents <= 0:
            raise ValueError("load an amount above zero")
        self._cents += cents

    def pay(self, cents):
        if cents <= 0:
            raise ValueError("pay an amount above zero")
        if cents > self._cents:
            return False
        self._cents -= cents
        return True


mira, tom = LunchCard("Mira", 1200), LunchCard("Tom", 500)
print("first lunch: ", mira.pay(650), mira.cents)
print("second lunch:", mira.pay(650), mira.cents)
print("Tom still has", tom.cents)
for wrong in (lambda: mira.top_up(-900), lambda: setattr(mira, "cents", 9999)):
    try:
        wrong()
    except (ValueError, AttributeError) as e:
        print("refused:     ", type(e).__name__)
print("at the end:  ", mira.cents)
''')
K.code('props', r'''
# A list that counts how many dishes were ever added. First by inheritance, then by composition.
class CountingList(list):
    def __init__(self):
        super().__init__()
        self.added = 0

    def append(self, dish):
        self.added += 1
        super().append(dish)


class Menu:
    def __init__(self):
        self._dishes = []
        self.added = 0

    def add(self, dish):
        self.added += 1
        self._dishes.append(dish)

    def add_all(self, dishes):
        for dish in dishes:
            self.add(dish)

    def __len__(self):
        return len(self._dishes)


a = CountingList()
a.append("soup")
a.extend(["rice", "fish"])
a += ["cake"]
print("inheritance: holds", len(a), "and counted", a.added)

b = Menu()
b.add("soup")
b.add_all(["rice", "fish", "cake"])
print("composition: holds", len(b), "and counted", b.added)
print("can somebody clear it:", hasattr(a, "clear"), hasattr(b, "clear"))
''')
K.code('open', r'''
# Prices by kind of guest. A new kind is a new class and one more entry, and total() is never opened again.
class FullPrice:
    name = "guest"
    def price(self, cents): return cents

class StudentPrice:
    name = "student"
    def price(self, cents): return cents * 70 // 100

class StaffPrice:
    name = "staff"
    def price(self, cents): return max(0, cents - 200)

RULES = {rule.name: rule for rule in (FullPrice(), StudentPrice(), StaffPrice())}

def total(kind, dishes):
    rule = RULES[kind]
    return sum(rule.price(cents) for cents in dishes)

lunch = [650, 250]
for kind in ("guest", "student", "staff"):
    print(f"{kind:8s}{total(kind, lunch):5d}")

class HappyHour:                                    # added on Friday, in a new file
    name = "happy"
    def price(self, cents): return cents // 2

RULES[HappyHour.name] = HappyHour()
print(f"{'happy':8s}{total('happy', lunch):5d}")
''')
K.code('lsp', r'''
# One test for the promise of a card, run against every kind of card.
class Card:
    def __init__(self, cents): self.cents = cents
    def pay(self, cents):
        """Returns True and takes the money, or returns False and changes nothing."""
        if cents > self.cents: return False
        self.cents -= cents
        return True

class BonusCard(Card):                       # keeps the promise and adds something
    points = 0
    def pay(self, cents):
        ok = super().pay(cents)
        if ok: self.points += cents // 100
        return ok

class WeekdayCard(Card):                     # asks for more than the promise says
    def pay(self, cents):
        if cents > 500: raise RuntimeError("only small amounts")
        return super().pay(cents)

class CreditCard(Card):                      # gives less than the promise says
    def pay(self, cents):
        self.cents -= cents
        return self.cents >= 0

def check(make):
    card = make(1000)
    if card.pay(650) is not True or card.cents != 350: return "took the wrong amount"
    if card.pay(650) is not False: return "said yes without money"
    if card.cents != 350: return "said no and took the money"
    return "keeps the promise"

for kind in (Card, BonusCard, WeekdayCard, CreditCard):
    try:
        result = check(kind)
    except RuntimeError as e:
        result = f"stops the caller: {e}"
    print(f"{kind.__name__:12s}{result}")
''')
K.code('ports', r'''
# The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.
class Reminder:
    def __init__(self, clock, sender):
        self.clock, self.sender = clock, sender

    def run(self, guests):
        if not 9 <= self.clock.hour() < 20:
            return "too late for messages"
        for name, cents in guests:
            if cents < 300:
                self.sender.send(name, f"Your card has {cents / 100:.2f} left")
        return "done"

class FixedClock:                                  # for tests: the hour is what we say
    def __init__(self, hour): self._hour = hour
    def hour(self): return self._hour

class Notebook:                                    # for tests: writes down instead of sending
    def __init__(self): self.sent = []
    def send(self, to, text): self.sent.append((to, text))

guests = [("Mira", 550), ("Tom", 120)]
for hour in (12, 23):
    book = Notebook()
    result = Reminder(FixedClock(hour), book).run(guests)
    print(f"{hour}:00  {result}, {len(book.sent)} sent", *book.sent)
''')
K.code('factory', r'''
# Three ways to send a lunch, chosen by a word from the settings file. The checkout knows only cost().
class Bike:
    def cost(self, km, grams): return 200 + 50 * km

class Van:
    def __init__(self, base=600): self.base = base
    def cost(self, km, grams): return self.base + 10 * km

class Free:
    def cost(self, km, grams): return 0

MAKERS = {"bike": Bike, "van": Van, "city-van": lambda: Van(base=450), "free": Free}

def make_delivery(name):
    if name not in MAKERS:
        raise ValueError(f"unknown delivery {name!r}, known are {', '.join(sorted(MAKERS))}")
    return MAKERS[name]()

def checkout(basket, delivery, km):
    grams = sum(g for price, g in basket)
    return sum(price for price, g in basket) + delivery.cost(km, grams)

basket = [(650, 500), (250, 200)]
for name in ("bike", "van", "city-van", "free"):
    way = make_delivery(name)
    print(f"{name:9s}", *(f"{km:2d} km {checkout(basket, way, km):5d}" for km in (2, 10)))
try:
    make_delivery("drone")
except ValueError as e:
    print("refused:", e)
''')
K.code('observer', r'''
# The sale announces an event. Whoever is interested has put his name on the list.
class Bus:
    def __init__(self):
        self.listeners, self.problems = {}, []

    def on(self, event, listener):
        self.listeners.setdefault(event, []).append(listener)

    def announce(self, event, data):
        for listener in list(self.listeners.get(event, [])):
            try:
                listener(data)
            except Exception as e:
                self.problems.append((listener.__name__, type(e).__name__))

def stock(order): print("  stock: minus", order["dishes"])
def points(order): print("  points: plus", order["cents"] // order["guests"])
def mail(order): print("  mail to", order["to"])

bus = Bus()
for listener in (stock, points, mail):
    bus.on("sold", listener)

for order in ({"dishes": 2, "cents": 900, "guests": 2, "to": "mira"}, {"dishes": 1, "cents": 650, "guests": 0, "to": "tom"}):
    print("sold for", order["cents"])
    bus.announce("sold", order)
print("problems to look at:", bus.problems)
''')
K.code('wrap', r'''
# Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.
class MenuService:
    def __init__(self, failures): self.failures, self.calls = failures, 0
    def get(self, day):
        self.calls += 1
        if self.failures:
            self.failures -= 1
            raise ConnectionError("no answer")
        return f"menu of {day}"

class Log:
    def __init__(self, inner): self.inner, self.lines = inner, []
    def get(self, day):
        self.lines.append(day)
        return self.inner.get(day)

class Cache:
    def __init__(self, inner): self.inner, self.kept = inner, {}
    def get(self, day):
        if day not in self.kept: self.kept[day] = self.inner.get(day)
        return self.kept[day]

class Retry:
    def __init__(self, inner, times=3): self.inner, self.times = inner, times
    def get(self, day):
        for n in range(self.times):
            try:
                return self.inner.get(day)
            except ConnectionError:
                if n == self.times - 1: raise

service = MenuService(failures=2)
log = Log(Cache(Retry(service)))
print(log.get("Monday"), "/", log.get("Monday"))
print("log outside:", len(log.lines), "lines,", service.calls, "real calls")

service = MenuService(failures=2)
log = Log(service)
menu = Cache(Retry(log))
print(menu.get("Monday"), "/", menu.get("Monday"))
print("log inside: ", len(log.lines), "lines,", service.calls, "real calls")
''')
K.code('state', r'''
# An order that accepts a wish only in the right state. The table is the whole rule.
NEXT = {
    "new":       {"pay": "paid", "cancel": "cancelled"},
    "paid":      {"cook": "cooking", "cancel": "refunding"},
    "cooking":   {"serve": "served"},
    "refunding": {"money_back": "cancelled"},
    "served":    {},
    "cancelled": {},
}

class Order:
    def __init__(self): self.state, self.story = "new", ["new"]
    def can(self): return sorted(NEXT[self.state])
    def do(self, wish):
        after = NEXT[self.state].get(wish)
        if after is None: return False
        self.state = after
        self.story.append(after)
        return True

for wishes in ("pay cook cancel serve", "pay cancel cook money_back", "cook pay pay"):
    order = Order()
    answers = [("yes" if order.do(w) else "no") for w in wishes.split()]
    print(f"{wishes:28s}{' '.join(answers):16s}{' > '.join(order.story)}")
print("a paid order can:", sorted(NEXT["paid"]))
''')

PAY = {
    'python': r'''
from abc import ABC, abstractmethod


class Payment(ABC):
    """The promise: take the money and return True, or change nothing and return False."""

    @abstractmethod
    def pay(self, cents): ...


class LunchCard(Payment):
    def __init__(self, cents):
        self._cents = cents

    def pay(self, cents):
        if cents > self._cents:
            return False
        self._cents -= cents
        return True


class Voucher(Payment):
    def __init__(self):
        self._used = False

    def pay(self, cents):
        if self._used or cents > 700:
            return False
        self._used = True
        return True


def buy(name, cents, ways):
    for way in ways:
        if way.pay(cents):
            return f"{name}: paid with {type(way).__name__}"
    return f"{name}: please pay in cash"


ways = [Voucher(), LunchCard(1000)]
print(buy("soup", 450, ways))
print(buy("fish", 650, ways))
print(buy("rice", 500, ways))
''',
    'java': r'''
import java.util.List;

public class Main {
    /** The promise: take the money and return true, or change nothing and return false. */
    interface Payment {
        boolean pay(int cents);
    }

    static class LunchCard implements Payment {
        private int cents;

        LunchCard(int cents) { this.cents = cents; }

        public boolean pay(int cents) {
            if (cents > this.cents) return false;
            this.cents -= cents;
            return true;
        }
    }

    static class Voucher implements Payment {
        private boolean used = false;

        public boolean pay(int cents) {
            if (used || cents > 700) return false;
            used = true;
            return true;
        }
    }

    static String buy(String name, int cents, List<Payment> ways) {
        for (Payment way : ways)
            if (way.pay(cents)) return name + ": paid with " + way.getClass().getSimpleName();
        return name + ": please pay in cash";
    }

    public static void main(String[] args) {
        List<Payment> ways = List.of(new Voucher(), new LunchCard(1000));
        System.out.println(buy("soup", 450, ways));
        System.out.println(buy("fish", 650, ways));
        System.out.println(buy("rice", 500, ways));
    }
}
''',
    'javascript': r'''
// JavaScript has no interfaces. The promise is a comment, and any object with a method pay() will do.
// pay(cents) takes the money and returns true, or changes nothing and returns false.
class LunchCard {
  #cents;
  constructor(cents) { this.#cents = cents; }
  pay(cents) {
    if (cents > this.#cents) return false;
    this.#cents -= cents;
    return true;
  }
}

class Voucher {
  #used = false;
  pay(cents) {
    if (this.#used || cents > 700) return false;
    this.#used = true;
    return true;
  }
}

function buy(name, cents, ways) {
  for (const way of ways)
    if (way.pay(cents)) return `${name}: paid with ${way.constructor.name}`;
  return `${name}: please pay in cash`;
}

const ways = [new Voucher(), new LunchCard(1000)];
console.log(buy('soup', 450, ways));
console.log(buy('fish', 650, ways));
console.log(buy('rice', 500, ways));
''',
    'typescript': r'''
/** The promise: take the money and return true, or change nothing and return false. */
interface Payment {
  pay(cents: number): boolean;
}

class LunchCard implements Payment {
  private cents: number;
  constructor(cents: number) { this.cents = cents; }
  pay(cents: number): boolean {
    if (cents > this.cents) return false;
    this.cents -= cents;
    return true;
  }
}

class Voucher implements Payment {
  private used = false;
  pay(cents: number): boolean {
    if (this.used || cents > 700) return false;
    this.used = true;
    return true;
  }
}

function buy(name: string, cents: number, ways: Payment[]): string {
  for (const way of ways)
    if (way.pay(cents)) return `${name}: paid with ${way.constructor.name}`;
  return `${name}: please pay in cash`;
}

const ways: Payment[] = [new Voucher(), new LunchCard(1000)];
console.log(buy('soup', 450, ways));
console.log(buy('fish', 650, ways));
console.log(buy('rice', 500, ways));
'''}

BOXES = '''+----------------------+          +----------------------+
|      Checkout        |  asks    |   <<interface>>      |
|----------------------|--------->|      Payment         |
| ways: list of Payment|          |----------------------|
|----------------------|          | pay(cents): yes / no |
| buy(name, cents)     |          +----------------------+
+----------------------+              ^            ^
                                      | keeps      | keeps
                                      | the promise| the promise
                            +----------------+  +----------------+
                            |   LunchCard    |  |    Voucher     |
                            |----------------|  |----------------|
                            | - cents        |  | - used         |
                            +----------------+  +----------------+'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('object', 'A number that anybody may change', f'''
<h3>The cash box on the counter</h3>
<p>A school canteen has a cash box. On the first day it stands open on the counter. The cook puts in the money for a lunch, the woman from the kiosk takes change out of it, and someone from the office corrects a mistake from yesterday. All of them are honest. In the evening 30 euros are missing, and nobody can say when it happened, because everybody could reach in.</p>
<p>On the second day a cashier sits behind the box. Nobody reaches in any more. You say what you want, she checks it, and she does it or says no. She knows two rules, that change is only given for money and that the box is never below zero. Because every coin passes through her hands, these two rules hold for the whole day.</p>
<p>In a program the coins are data, for example a number called balance. The people are the many places in the code that want to change it. The cashier with her box is an object: data together with the only actions that may touch it. The comparison stops at one point. A cashier gets tired and can be talked into an exception. An object does exactly what is written in it, and also when what is written is wrong.</p>
<h3>Why loose data goes wrong</h3>
<p>Small programs do not need any of this. You have some numbers, some functions, and you can see all of them on one screen. The trouble begins with the size. Take a program for lunch cards. The function for the canteen is in one file, the one for the kiosk in a second, and the corrections of the office in a third. Each was written by a different person in a different month.</p>
<p>Each of them must remember the rule that a card never goes below zero. If there are three places, three people must remember it. If there are thirty, somebody forgets. The program below shows it with only three. Read the three functions first and decide which of them is wrong.</p>
{run('loose')}
<p>The canteen checks something, but the wrong thing. It asks whether there is any money on the card and not whether there is enough. So after the first lunch the card has 550 cents, which is 5.50. The second lunch costs 6.50, the check says that 550 is above zero, and the card goes to minus 100. Then the office wants to give back 9.00, types a minus by mistake, and the card is at minus 1000. No error appears. The program is content, and the first person to notice is Mira&rsquo;s mother.</p>
<p>If you now search for the fault, you have to look at every line in the whole program that contains this number. That is the real price of open data. It is not only that something goes wrong. It is that afterwards everybody is a suspect.</p>
<h3>Building the box with a cashier</h3>
<p>So we want the number and its rules in one place. For this most languages have the class. A class is a plan, like the plan of a house. It says which data belongs together and which actions there are. From one plan you can build many houses, and each built one is an object. Mira&rsquo;s card and Tom&rsquo;s card are two objects of the class LunchCard. They have the same actions and different numbers.</p>
<p>The data inside an object is called its fields, and all their values at one moment are its state. The actions are called methods. A method is a function that belongs to an object and works on the state of that object. When you write mira.pay(650), you ask the object mira to do its action pay. Inside the method, a special word means &ldquo;the object that was asked&rdquo;. In Python and Rust it is self, in Java, JavaScript and TypeScript it is this. Go has no fixed word. There you choose a short name yourself and write it in front of the method.</p>
<p>Go and Rust do not have the word class. They use a struct, which holds the data, and write the methods beside it. The idea is the same: the data and the actions that may touch it belong together.</p>
<p>A special method runs once when an object is made. It is called the constructor, and its job is to make sure that the object is in order from its first moment. A card that begins with minus 3 would break the rule before anybody has paid.</p>
<p>Now the cashier&rsquo;s most important habit: nobody else reaches into the box. The number is marked as private. Java, TypeScript and JavaScript can enforce this. Python marks it with a leading underscore and trusts the readers. In Rust a field is private for everything outside its module unless you write pub. In Go a name with a small first letter is private for everything outside its package. To hide the inside of an object and to offer only a few actions is called encapsulation.</p>
<h3>Play a day in the canteen</h3>
<p>The animation runs through such a day. The card starts with 12.00. Watch the first tip with the open number, and look at the moment when the balance turns red. Then play the same day with the object in between and see who hears no.</p>
{viz('sdpatcard')}
<p>With the open number the day went 12.00, 5.50, minus 1.00, 4.00, minus 5.00. The strange part is the 4.00. After the loading the card looked healthy again, although a lunch had been given away in between. Errors in open data often repair themselves for a while and then come back in another place. With the object the second lunch was refused, the wrong correction was refused, and the card ended at 10.50. The same four wishes, and two answers of no.</p>
<h3>The same day by hand, and in code</h3>
<p>A rule that must be true at every moment when nobody is inside an object has a name, the invariant. Ours is: the balance is zero or more. Let us check by hand that no action can break it. A new card starts with 0, or with an amount above zero. Fine. The method top_up refuses amounts of zero and below, so it can only make the number larger. Fine. The method pay refuses more than there is, so in the worst case the number becomes 0. Fine. There is no fourth way to change the number. So the rule holds for ever, whatever the other twenty files do. We needed to read twelve lines to be sure of it.</p>
{run('card')}
<p>The first lunch works and leaves 550. The second returns False, and 550 is still there. Tom&rsquo;s card has 500, untouched, because each object has its own state. The next two lines come from two attempts to cheat. Loading minus 900 is refused with an error, a ValueError in Python, by our own check. Writing 9999 directly into the number is refused by the language itself, in Python with an AttributeError, because cents can be read from outside but not set. If you change the first amount from 1200 to 1300, both lunches are paid and the card ends at 0.</p>
<p>Notice that the two kinds of no are different. A lunch that costs too much is a normal event, so pay answers with False, and the canteen can ask for cash. A negative loading is a mistake of a programmer, so it raises an exception, which stops the code there and then. Decide for each no whether it is daily life or a bug.</p>
<h3>What the machine does with it</h3>
<p>There is no magic inside. An object is a small area in memory with its fields, and a hidden pointer to its class, where the code of the methods is stored once for all objects. A million cards have a million numbers and only one method pay. When you call mira.pay(650), the program follows the pointer from mira to the class, finds pay and runs it with mira as its first argument. This extra step costs a few nanoseconds. It also makes something else possible, and the next lesson is about that.</p>
<p>One thing the object does not give you. If two parts of the program run at the same time and both ask the card to pay, both may check the balance before either of them takes the money. Encapsulation tells you where to put the lock. It is not the lock. We will come back to this in the chapter on the low level design round.</p>
<h3>When a class is too much</h3>
<p>Not every piece of data needs a guard. The two coordinates of a point on a map have no rule between them, and a small record without methods is right for it. A calculation that takes numbers and returns a number is a function, and it should stay one. The sign that you need a class is a rule that connects data over time. If you cannot name the rule, you do not need the class yet.</p>
<p>There is a popular half measure: a class with private fields, and then a method to read and a method to write for each field. This looks tidy and guards nothing. If setCents exists, the box stands open on the counter again, with a label on it. Offer actions that mean something in the canteen, such as pay and top up, and not actions that mean something in the memory.</p>
<p>So the first idea of the chapter is small. Put the data and the rules that protect it into one place, and let the rest of the program ask instead of reach in.</p>
''', kw=['object', 'class', 'state', 'method', 'constructor', 'encapsulation', 'invariant', 'private'])

K.lesson('promise', 'Promises, and things that keep them', f'''
<h3>The plug in the wall</h3>
<p>You buy a lamp and put its plug into the wall. The lamp does not know whether the power comes from a river or from the wind. The power station does not know that you have bought a lamp. Between them there is a socket of a fixed shape with a fixed voltage, and both sides keep to it. That is why you could buy a lamp yesterday that was invented after your house was built.</p>
<p>The socket is a promise. It says what will be there and says nothing about how it is made. In code this is an interface: a list of actions with their meaning, and without any program behind them. The lamp is code that uses the promise. The power station is a class that keeps it. The picture is weak in one respect. A plug that does not fit cannot be pushed in. A class may have a method with the right name and do something quite different in it, and no language notices. We come to this in the lesson after the next.</p>
<h3>The pain: code that asks what it is dealing with</h3>
<p>Our canteen first takes only lunch cards. Then the school prints vouchers, each good for one meal of up to 7.00. So someone writes into the function for buying: if it is a card, do this, if it is a voucher, do that. In the next month comes the bank card, and then a guest account. The function that sells a soup now contains the inner life of four ways to pay. Whoever adds a fifth must open it, understand all of it and risk the other four.</p>
<p>But selling a soup needs to know only one thing, namely whether the payment worked or not. So we write exactly that down. There is a thing called Payment, it has one action pay with an amount, and it either takes the money and says yes, or changes nothing and says no. Everything that can do this may be used for buying.</p>
<h3>The same program in six languages</h3>
<p>Here are the promise, two classes that keep it, and a function that sells dishes. You will need to read programs like this in the next chapter, so look at your own first and then find the same parts in another one. The function buy is given a list of ways to pay and tries one after the other. Pay attention to what it does not contain.</p>
{four('payment', 'One promise and two classes that keep it', PAY, {
    'python': {4: 'ABC marks a class that is only a promise. Nobody can make an object of it.', 7: 'An abstract method has no body. A class that forgets it cannot be built.', 11: 'LunchCard says that it is a Payment and keeps the promise.', 34: 'buy never asks which kind it has. It only calls pay.'},
    'java': {5: 'interface is a word of the language. Methods have no body here.', 9: 'implements makes the compiler check that pay exists.', 10: 'private: code outside of the program file cannot read this field.', 31: 'List of Payment: the kinds may be mixed.'},
    'javascript': {4: 'The # makes the field private for real. Reading it from outside is an error before the program even runs.', 24: 'No interface is needed. If the object has a method pay, the call works.'},
    'typescript': {2: 'The interface exists only for the checker. It is gone when the program runs.', 6: 'implements is checked while you type.', 7: 'private is checked by TypeScript, not by the running program.'}})}
<p>The soup for 4.50 is paid with the voucher, because the voucher comes first in the list. For the fish the voucher says no, since it was used, and the card pays 6.50 of its 10.00. The rice costs 5.00, but only 3.50 are left, so both say no and the guest is asked for cash. Change the order of the list and the card pays for the soup instead. The function buy stays the same, letter for letter.</p>
<p>In buy there is one call, way.pay, and at that line two different pieces of code can run. Which one is decided at the moment of the call, by the class of the object that stands there. This is called polymorphism, a Greek word for many shapes. It uses the hidden pointer from the last lesson. The call follows it to the class, and each class has its own pay.</p>
<h3>Drawing it</h3>
<p>On a whiteboard you draw a class as a box with up to three parts: the name, the fields and the methods. A minus before a field means private. An arrow means &ldquo;knows&rdquo; or &ldquo;asks&rdquo;. An arrow with an open head towards an interface means &ldquo;keeps this promise&rdquo;. That is nearly all you need of the drawing language UML in an interview.</p>
{cfg('the classes of the canteen', BOXES, None, 'text')}
<p>Follow the arrows. The checkout points at the promise, and both classes point at the promise too. No arrow leads from the checkout to a concrete class. You can lay your hand over the lower half, and the upper half still makes sense. That is the picture you want to be able to draw.</p>
<h3>Has a, or is a</h3>
<p>There are two ways to build a new class out of an old one. With composition the new object holds the old one inside and asks it for help. A car has an engine. With inheritance the new class declares that it is a special kind of the old one and receives all its fields and methods. In the words of the trade it is a subclass, and the old one is its superclass or parent.</p>
<p>Inheritance looks attractive, because so much comes for free. That is exactly the danger. Everything comes, also what you did not want. The best known example stands in Java itself. There is a class Properties for settings, where names and values are texts. It was declared as a kind of Hashtable, the general table of the library.</p>
{story('A settings list that is also something else', 'Java documentation, still the same in current versions', '<p>Because Properties inherits from Hashtable, everybody may call the inherited methods put and putAll, which accept any object and not only text. The documentation says that their use is strongly discouraged. If someone did it all the same, it calls the object compromised, and saving the settings to a file will fail. The class cannot be repaired, because old programs may rely on it. So a warning in the documentation must do the work that a private field would have done.</p>', 'https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Properties.html')}
<p>You can see a similar accident in a few lines. We want a list of dishes that counts how many were ever added. The first class inherits from the list of the language and repeats only the method that adds one dish, append in Python. The second has a list inside.</p>
{run('props')}
<p>The inherited one holds four dishes and has counted one. The list has several other doors, in Python extend and the plus sign among them, and they do not pass through our own method. We guarded one door of a house that has ten. The class with composition offers two doors, both of our own making, and counts four. The last line shows the same in another way. On the inherited list anybody can call clear and empty the menu. Our own class has no such action, because we never wrote one.</p>
<p>To find out which one you need, say the sentence aloud. &ldquo;A menu is a list, and everything you can do to a list you may do to a menu.&rdquo; The second half is false, so it is not inheritance. &ldquo;A menu has a list&rdquo; is true. For most cases in daily work, an interface for what is promised and composition for what is reused is enough.</p>
{versus('Two ways to reuse a class', ['', 'Inheritance, is a', 'Composition, has a'], [
    ['You receive', 'every method of the parent, wanted or not', 'only what you pass on yourself'],
    ['When the parent changes', 'you change too, without being asked', 'you change only where you call it'],
    ['Can be swapped while running', 'no', 'yes, put another object in'],
    ['Good for', 'a real special case that keeps every promise', 'almost everything else']],
    'Begin with composition. Take inheritance when you can defend the sentence with is a, including its second half.')}
<h3>What a promise costs</h3>
<p>Each interface is one more jump for the reader. He sees way.pay and must find out what can stand there. An interface with only one class behind it, written &ldquo;in case we need another one&rdquo;, gives you the jump and no benefit. Wait for the second class, or for a test that needs a stand in. Then the interface pays for itself.</p>
<p>Some learners believe that object oriented design means building family trees: animal, mammal, dog. Real programs have few such trees, and they are flat. What matters is who asks whom for what. Remember the plug. Agree on a small promise, let several things keep it, and prefer having to being.</p>
''', kw=['interface', 'polymorphism', 'inheritance', 'composition', 'abstract class', 'UML', 'Properties', 'is a has a'])

K.lesson('change', 'Cut along the lines of change', f'''
<h3>The kitchen drawer</h3>
<p>In a shared flat all things lie in one large drawer: knives, batteries, stamps and medicine. As long as one person lives there, it works. With four people somebody is always looking for something, and whenever one tidies up, the others find nothing. Then they make four drawers. The interesting question is by which rule. By size would be possible, or by colour. The rule that brings peace is: things that are needed for the same reason lie together.</p>
<p>Dividing a program into classes is the same work. The things are functions, the drawers are classes and files, and the people are those who ask for changes. A program is not divided once and then finished. It is changed for years. So the drawers are good if each change opens as few of them as possible. The comparison fails a little, because a spoon can be moved to another drawer in a second, while moving code disturbs everyone who uses it.</p>
<h3>An old and very good question</h3>
<p>In 1972 David Parnas took a small program that prints an index of lines. He divided it in two ways. The first followed the steps of the work: read, shift, sort, print. This is how most people would do it. In the second way he began with a list of decisions that were difficult or likely to change, for example how the lines are kept in memory, and hid each decision in one module.</p>
<p>Then he went through possible changes. For some of them the first division needed a change in every module, and the second in only one. Both programs did the same thing. They differed only in what happens on the day when somebody wants something new. That is still the best test for a design: write down three likely changes and count the files.</p>
<h3>One boss for each class</h3>
<p>The first of five well known rules says it from the side of the people. The five are called SOLID after their first letters. S stands for the single responsibility principle.</p>
{story('One class and three bosses', '8 May 2014, Robert C. Martin', '<p>He takes a class Employee with three methods. One calculates the pay, one reports the hours, and one saves the person in the database. The rule says that a module should have only one reason to change. But what is a reason to change, he asks, and answers with people. The finance chief will ask for changes to the pay, the chief of operations for changes to the hours, and the chief of technology for changes to the saving. Three bosses, one class. If one of them asks for a change, the code of the other two is in danger.</p>', 'https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html')}
<p>So the principle does not say that a class should have one method or be very short. It says that one group of people should be able to ask for changes to it. A receipt that is calculated and printed by the same class has two bosses: the tax adviser, who cares for the sums, and the designer, who cares for the font. On the day when the receipt gets a new font, nobody wants to find the sums changed.</p>
<h3>Adding without opening</h3>
<p>O stands for open and closed. A part of the program should be open for something new and closed against changes of the old. That sounds like a riddle. We already did it in the last lesson. The function buy accepted a new way to pay without being opened, because it relied on a promise and not on a list of known kinds.</p>
<p>Here it is once more with prices. A guest pays the full price, a student 70 percent, and staff get 2.00 off each dish. Each rule is a small class with a method price. The function total looks for the right rule by its name and adds up.</p>
{run('open')}
<p>A lunch of 6.50 and 2.50 costs a guest 900 cents. The student pays 455 + 175 = 630, and the staff member 450 + 50 = 500. Then on Friday the happy hour comes with half the price. Its class and its entry stand below the line, and the function total above did not change by a letter. The last line prints 325 + 125 = 450. In a real project this lower part would be a new file, and the tests of the three old rules would not even need to run again in your head.</p>
<h3>But it depends on what is new</h3>
<p>Here most books stop, and here it becomes interesting. The animation shows a table. The rows are kinds of customers, and the columns are things that the shop does with them, such as calculating a price or printing a receipt. Each square is a bit of code that somebody must write. There are two ways to cut the table into files, by columns or by rows. Play the three tips and count the red frames.</p>
{viz('sdpatgrid')}
<p>With one function for each thing, a new kind of customer opened all four functions, because each contains an if for every kind. With one class for each kind, it was one new file. That is the case that O was made for. But then the shop wanted a new thing to do with all kinds, and now the five classes had to be opened one after the other, while a new function would have been a single file.</p>
<p>So neither cut is better in itself. The number of squares is the same. You choose which kind of change will be cheap, and you pay with the other one. Ask what has been added more often in the last year. In our canteen, kinds of guests come every few months, and the things we do with them stay the same for years. So the rows win. In a program that reads formulas, the kinds of signs are fixed, and new things to do are invented all the time. There the columns win, and a plain function with a few ifs is the better design.</p>
<h3>Working it out before you write</h3>
<p>Take ten minutes and a sheet of paper. We write down the wishes of the last half year for the canteen: two new price rules, one new way to pay, one new text on the receipt, one fix in the price for students. Now two designs. In design A everything is in one class Till with 600 lines. All five changes open this one class, and each time all of it must be tested. In design B there are price rules, ways to pay and a receipt printer. The two new rules and the new way to pay are three new files. The text and the fix open one small old file each. Five changes, two old files opened, and no wish touched the code of another.</p>
<p>You could go further and make a class for each line of the receipt. Then the change of the text would touch a file with four lines. But whoever wants to understand the receipt must now open eleven files. Small pieces are not free. Reading becomes slower with each jump, and that is the counterweight that is missing in many discussions of these rules.</p>
{field('code that is cut in the wrong place', [
    ['One small wish always touches the same six files', 'These files belong together. Put what changes together into one place'],
    ['Two teams always have conflicts in the same file', 'The file has two bosses. Divide it between their reasons'],
    ['A class is called Manager, Helper or Util', 'Nobody knew what it is for. List its methods and ask who would want each of them changed'],
    ['A new kind needs an if in many places', 'Collect the ifs in one class for each kind, if new kinds are what usually comes']])}
<h3>What the rules are not</h3>
<p>SOLID is often treated as a law, and code is called wrong because it has an if. An if with two branches that has not changed for three years is excellent code. The principles answer one question, how a program can be changed cheaply. Where nothing changes, they have nothing to say.</p>
<p>And they cannot see the future. If you guess that new currencies will come and build everything for it, and what comes is a new tax, you carry the unused openness around for years. So do it in this order. Write it plainly. When the second change of the same kind arrives, cut there. Then you are not guessing, you have seen where the paper folds.</p>
<p>To take along: things that change for the same reason belong together, things that change for different reasons belong apart, and only the history of the changes tells you which are which.</p>
{see('system-design', 'sd-microservices', 'Monolith to microservices and back', 'The same question one size larger: where to cut a system between teams.')}
''', kw=['single responsibility', 'open closed', 'SOLID', 'Parnas', 'information hiding', 'reason to change', 'cohesion', 'coupling'])

K.lesson('trust', 'Stand ins you can trust', f'''
<h3>The substitute teacher</h3>
<p>Mrs Rao is ill, and a substitute takes her class. The children hardly notice. He comes at eight, he accepts the homework that she has asked for, and at the end the marks are in the book. He may do more than she does, for example play the guitar. But if he says that he only accepts homework written in blue ink, the children who did what they were told are in trouble. And if he does not enter the marks, the headmaster is in trouble, although he never spoke with the substitute.</p>
<p>In the program Mrs Rao is a class or an interface with its promise, and the substitute is another class that stands in for it. The children and the headmaster are the code that calls. The rule is: a stand in may not ask for more than the original did, and it may not deliver less. People can explain an exception to each other in the corridor. The calling code cannot be told. That is why programs need the rule more strictly than schools.</p>
<h3>L, or what is a promise worth</h3>
<p>The letter L in SOLID stands for Barbara Liskov. She and Jeannette Wing wrote the idea down in 1994: what can be proved about objects of a type must also be true for objects of its subtype. In plain words, if my code is correct with the original, it must be correct with every stand in, without knowing about it.</p>
<p>The compiler checks only the form. It sees that there is a method pay that takes a number and returns yes or no. It cannot see whether a no really left the money alone. That is a part of the promise which stands only in the comment. So the way to check it is a test. We write one test for the promise and run it against every class that claims to keep it.</p>
<p>The test does three things. It makes a card with 10.00 and pays 6.50, and expects a yes and 3.50 left. It tries to pay 6.50 again and expects a no. And then it looks whether the 3.50 are still there. Before you look at the output, read the four classes and guess which ones fail.</p>
{run('lsp')}
<p>The plain card passes. The BonusCard passes too, although it does more: it also counts points. More is allowed. The WeekdayCard refuses amounts above 5.00 by raising an error. A caller who follows the old promise is prepared for yes and for no, but not for an explosion. This stand in asks for more than the original. The CreditCard says no and has taken the money all the same. It delivers less than was promised, and it is the more dangerous one, because nothing crashes. The caller hears no, asks for cash, and the guest pays twice.</p>
<p>A famous small example is the square and the rectangle. In school a square is a rectangle. In code a rectangle promises that you can change the width and the height stays. A square cannot keep this. So a class Square that inherits from a changeable Rectangle breaks callers. If neither of them can be changed after it was made, the problem disappears. It was never about geometry, only about what the methods promise.</p>
<h3>I, or promises that are not too large</h3>
<p>Suppose the interface for payment had not one method but nine: pay, refund, print a statement, block the card, and so on. The voucher can do only one of them. For the other eight it has nothing sensible to write. Most people write a line that raises an error, and we are back at the substitute who explodes.</p>
<p>The letter I stands for interface segregation, and it means simply that nobody should have to promise things that no caller asks of him. Cut the large promise into small ones that belong to the callers. The checkout needs something that can pay. The office needs something that can be blocked. The lunch card can keep both promises, the voucher only the first. You recognise a promise that is too large by methods which do nothing or say &ldquo;not supported&rdquo;.</p>
<h3>D, or who points at whom</h3>
<p>D stands for dependency inversion. A program that sends reminders about nearly empty cards should do so only between nine and eight in the evening. In the simplest form the function asks the clock of the computer, and then it calls the company that sends text messages. Now try to test it. You must wait until eleven at night, and each run sends a real message to a real person.</p>
<p>The rule about the reminders is the valuable part. The clock and the message company are details that could be exchanged. But in the simple form the valuable part depends on the details. We turn it around. The rule says which two small promises it needs: something that tells the hour, and something that sends a text. The real clock and the real company keep these promises, and so do two stand ins for tests. Whoever starts the program hands them in.</p>
{run('ports')}
<p>At 12 o&rsquo;clock one message was sent, to Tom, who has 1.20 left. Mira has 5.50 and hears nothing. At 23 o&rsquo;clock nothing was sent. Both cases ran within a millisecond, in the afternoon or at night, and no phone rang. If you change the limit from 300 to 600, Mira gets a message too, and the test tells you at once.</p>
<p>Handing the helpers in from outside is called dependency injection. It needs no framework. It is an ordinary parameter of the constructor. The chapter on the anatomy of a service showed it for databases and pools. There is one place, usually the start of the program, where the real parts are put together. Everywhere else the code knows only promises.</p>
<h3>Testing the promise by hand</h3>
<p>Let us design a stand in and check it with the rule. The school wants a family card: two children share one amount, and each child may spend at most 8.00 per day. We want to know whether it can stand in for a Card, since it may answer no although there is money on the card. So we read the promise. It says: returns True and takes the money, or returns False and changes nothing. It does not say when the no comes. So the family card is allowed, as long as the caller treats every no the same.</p>
<p>Now look at the caller. Somewhere the display says &ldquo;not enough money, please load your card&rdquo; whenever pay returns False. With the family card this sentence is wrong. The class kept its promise, but the caller had assumed more than was promised. Such hidden assumptions are the usual reason why a new stand in breaks an old program. The repair is to make the promise more precise. The method pay could return a reason with the no, and the display shows the reason.</p>
{table(['Letter', 'In a sentence', 'You notice that it is broken when'], [
    ['S, single responsibility', 'One group of people asks for changes to a class', 'a change for one person breaks something for another'],
    ['O, open and closed', 'What often comes new can be added without opening the old', 'every new kind means an if in many places'],
    ['L, Liskov substitution', 'A stand in asks for no more and delivers no less', 'callers check which class they have'],
    ['I, interface segregation', 'Promises are as small as what the caller needs', 'methods say that they are not supported'],
    ['D, dependency inversion', 'Valuable rules know promises, not details', 'you cannot test without a real clock or network']])}
<p>In words: S and O tell you where to cut. L and I tell you what a good cut surface looks like. D tells you in which direction the arrows across it should point.</p>
<h3>The price, and a wrong belief</h3>
<p>All this indirection has a cost. If every class gets its interface and every helper is handed in through four layers, nobody finds the code that does the work. A good limit is the border of your program. The clock, the network, the disk, chance and other companies are worth a promise, because they are slow, expensive or different on each run. Two classes that you wrote yourself, that are fast and always do the same, may simply know each other.</p>
<p>Many people think that these principles are about beauty. They are about trust. The caller wants to forget who is behind the socket. He can do that only if everybody who stands there keeps the full promise, also the part that no compiler can read.</p>
''', kw=['Liskov substitution', 'interface segregation', 'dependency inversion', 'dependency injection', 'contract', 'test double', 'SOLID'])

K.lesson('choose', 'Choosing and making: strategy and factory', f'''
<h3>Three ways to the airport</h3>
<p>Your sister asks how she should get to the airport. You do not give her one answer. You say: by train if you have time, by taxi if you have luggage, by bicycle if you are brave. Each way has a different price and a different duration, but all of them answer the same request. She chooses one in the morning, and the rest of her day, the suitcase, the passport and the goodbye, is the same in all three cases.</p>
<p>This is the first pattern. A pattern is a solution that many people have found independently for the same kind of trouble, and that has been given a name so that we can speak about it in one word. The best known collection appeared in the book Design Patterns by Erich Gamma, Richard Helm, Ralph Johnson and John Vlissides, with 23 of them. We need about six. The way to the airport is called strategy: several ways to do the same thing, behind one promise, chosen from outside.</p>
<h3>The choice inside the work</h3>
<p>Our canteen now delivers lunches. By bicycle it costs 2.00 plus 0.50 for each kilometre. By van it costs 6.00 plus 0.10 for each kilometre. For good customers it is free. Written plainly, the checkout contains an if for the three ways. Next to it stands the sum of the dishes, the discount and the tax. With each new way the function grows, and whoever tests the tax must think about bicycles.</p>
<p>We see two different questions in one place. Which way do we take, and what do we do after it is taken. Strategy pulls them apart. Each way becomes a small class with the same method cost. The checkout is given one of them and asks it. It neither knows nor cares which one it is. You have seen this twice already, with the ways to pay and with the price rules. Patterns are often only a name for something you would have found yourself.</p>
<h3>Somebody must still decide</h3>
<p>The if did not disappear. It moved. Somewhere the word bike from a settings file or from a button must become an object of the class Bike. If each of ten callers does this itself, we have ten ifs. So we make one place whose only job is to make the right object. It is called a factory. The factory knows the classes, and everybody else knows only the promise.</p>
<p>The simplest factory is a table from names to classes. It also has a second advantage: it can say which names it knows. A spelling mistake in the settings then leads to a helpful message at the start and not to a strange price in the evening.</p>
{run('factory')}
<p>Read the table by rows. The basket costs 9.00. By bicycle over 2 km it is 900 + 200 + 100 = 1200, and over 10 km 1600. By van it is 900 + 600 + 20 = 1520 and 1600. So at 10 km bicycle and van cost the same, and that is a point worth knowing for the person who sets the prices. The line city-van is interesting for another reason. There is no class of that name. The table holds a small function that makes a Van with a lower base price of 4.50. From outside nobody can see the difference. And the drone is refused with a list of what there is.</p>
<p>If you want a fourth way, you write a class and one entry in the table. If the city van should cost 5.00, you change one number in one place. The function checkout is opened in neither case.</p>
<h3>In languages with functions, a strategy may be a function</h3>
<p>The book was written in 1994 with C++ and Smalltalk in mind. A strategy with a single method is, in the languages of today, often just a function. In Python you could write a dictionary of functions, in Java a lambda, in JavaScript an arrow function. When you sort a list and hand over a function that says what to sort by, that is the strategy pattern. Millions of people use it each day without its name.</p>
<p>Take a class when the strategy has something to remember, such as the base price of the van, or when it has more than one method. Take a function in all other cases. In an interview you can say this in one sentence, and it shows that you understand the idea and not only the drawing.</p>
<h3>Making things that need many parts</h3>
<p>The word factory is used for several related ideas, and it helps to keep them apart. The table above is a simple factory. When a class has a method that makes a helper, and subclasses replace this method to make another helper, it is called the factory method. When one object makes a whole matching set, for example buttons and windows for one operating system, it is an abstract factory. You will need the first one often and the other two rarely.</p>
<p>There is a neighbour, the builder. Imagine an order with a customer, dishes, a delivery, a voucher, a note and a time. A constructor with six values in a row is easy to mix up, and half of them are optional. A builder collects them one by one with names and makes the finished object at the end, after it has checked that everything fits together. In Python and TypeScript named arguments or an options object do the same job, so there you rarely need a builder. In Java you see it everywhere.</p>
<h3>Walk through one decision</h3>
<p>Let us use it once with thinking aloud, as you would at a whiteboard. The question is: the price of the delivery should depend on the weather. First idea, a new class RainyBike. Then we also need RainyVan, and with snow SnowyBike. The number of classes is multiplied: three ways times three kinds of weather make nine. That is a warning sign. When two things vary independently of each other, they need two promises and not one.</p>
<p>So the weather becomes its own small strategy with a method extra. The checkout, or better a class Delivery, has one way and one weather rule and adds the two. Three classes plus three classes are six, and with a fourth kind of weather seven and not twelve. The habit behind it: before you add a class, multiply. If the number of classes is a product, look for a second promise.</p>
{field('choices in real code', [
    ['The same switch over a type stands in several files', 'Give the kinds one promise, and keep a single switch in the factory'],
    ['A strategy asks which other strategy is active', 'They are not independent. Join them, or pass the needed fact in as a value'],
    ['The settings file contains a typing mistake', 'Make all objects at the start of the program, so that it fails before the first customer'],
    ['There is a factory for a class with one constructor and no choice', 'Remove it and call the constructor']])}
<h3>What it costs</h3>
<p>With a strategy the reader of checkout no longer sees how the price comes about. He must look up which object was handed in. For two short formulas that never change, an if is clearer, and nobody should be ashamed of it. The pattern begins to pay when there are three or more, when they are tested separately, or when somebody other than you adds new ones.</p>
<p>A common error is to believe that the factory removes the coupling between the parts. The names of all classes still stand somewhere. What you gain is that they stand in one place, and that this place contains nothing else.</p>
<p>Keep the two apart in your head. Strategy is about using one of several ways without knowing which. Factory is about making the right one in a single place.</p>
''', kw=['strategy', 'factory', 'builder', 'abstract factory', 'design patterns', 'Gang of Four', 'registry'])

K.lesson('tell', 'Telling others and wrapping up: observer and decorator', f'''
<h3>The bell on the bakery door</h3>
<p>When fresh bread is ready, the baker rings a bell. He does not run through the street to tell each neighbour. He does not even know who listens. The teacher comes for rolls, the café sends a boy, and a dog has learned that crumbs are falling now. If the café closes, the baker changes nothing. If a new family moves in, they learn what the bell means and come too.</p>
<p>The bell is an event, a short message that something has happened. The baker is the one who announces, and the neighbours are listeners. The pattern is called observer. Without it the baker would keep a list of names in his head, and each change in the street would be a change in the bakery. In one respect a program is worse off than a baker. If a neighbour stumbles on the way, the baker goes on baking. In a program the stumbling of a listener can reach the baker, and we will see how.</p>
<h3>The sale that knew too much</h3>
<p>In our canteen a sale begins as ten clean lines. Then the stock must be reduced. Then points are counted, then a mail is sent, then the report wants a number. After a year the function sell calls five other parts, and it cannot be tested without all of them. None of these calls has to do with selling.</p>
<p>So the sale says only: something was sold, here are the facts. A small object, often called a bus, keeps for each kind of event a list of functions. Whoever is interested puts a function on the list. When an event is announced, the bus calls all functions on the list. The arrow between the parts has turned round. Earlier the sale knew the points. Now the points know that there are sales.</p>
<p>The animation shows four listeners, of which one has a bug. Choose the plain way first and watch who gets hurt. Then play the other two ways and compare how long the buyer waits.</p>
{viz('sdpatobs')}
<p>In the plain way the points threw an error, and the error climbed up through the bus into the sale. The buyer could not buy because of bonus points, and mail and report never heard anything. This is the most frequent mistake with this pattern. In the second way each call is protected. All other listeners were told, the buyer was served, and he waited 165 milliseconds, 5 for the order and 40 for each of the four. In the third way the news was written into the database together with the order and brought to the listeners later. The buyer waited 6 milliseconds, and the points get their news again when the bug is repaired. You know this one from the chapter on delivery guarantees. It is the outbox.</p>
{run('observer')}
<p>The first sale of 900 cents for two guests goes through all three listeners. At the second sale the number of guests is 0, because somebody forgot to fill it in, and the listener that shares out the points fails. The bus catches it, the mail to Tom goes out all the same, and the problem is written on a list. That list is important. An error that is caught and not recorded is worse than a crash, because nobody ever learns of it. Change 0 to 1 in the second order, and the list at the end is empty.</p>
<h3>What the bell hides</h3>
<p>Java had this pattern built in from its first years, with the classes Observer and Observable. Since version 9 they are marked as deprecated, which means that new programs should not use them.</p>
{story('A bell that was not good enough', 'Java documentation, deprecated since Java 9', '<p>The documentation gives the reasons itself. The kind of events that these classes support is quite limited. The order in which the listeners are told is not fixed. And the changes of state do not correspond one to one with the notifications, so several changes may arrive as one. For richer events it points to other packages, and for reliable and ordered messages between threads to the queues in java.util.concurrent.</p>', 'https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Observable.html')}
<p>These three points are a good checklist for every such mechanism, large or small. What does the event contain? In which order do listeners hear it? Can an event be lost or merged? If you use the pattern between two servers instead of two objects, the same questions return under the names schema, ordering and delivery guarantee.</p>
<p>And there is the price for the reader. In the function sell nobody can see any more what happens when something is sold. He must search for all places that say bus.on. So use the pattern when the listeners are really optional. If the sale is wrong without the reduction of the stock, then the stock is no listener. It is a part of the sale and should be called directly, visible to everyone.</p>
<h3>A coat over a coat</h3>
<p>In winter you put a jumper over your shirt and a coat over the jumper. You are still you, people talk to you in the same way, and each layer adds one property. You can put them on in another order, although a shirt over a coat has a strange effect.</p>
<p>The decorator is this coat. It is an object with the same promise as another object, which it holds inside. When it is called, it does something small and passes the call on. Because it looks the same from outside, it can be put around anything that keeps the promise, and also around another decorator. In our case a service gives the menu of the day over the network. It is slow, it sometimes fails, and we would like a log. None of this belongs in the service. So we write three wrappers: Log, Cache and Retry.</p>
<p>In the animation, type the wrappers from the outside to the inside. Try the order log, cache, retry first, then cache, retry, log.</p>
{viz('sdpatwrap')}
<p>The service failed twice before it gave an answer. With the log outside there were two lines, one for each question of the caller, and the log knew nothing of the trouble below. With the log inside there were three lines, one for each real try, and the second question of the caller did not appear, because the cache had answered it. Neither is wrong. Outside you measure what the user feels, inside you measure what the service has to bear. Serious systems do both.</p>
<h3>By hand, then in code</h3>
<p>Follow the first question through Log, Cache and Retry with two failures. Log writes line 1 and passes on. The cache is empty and passes on. Retry calls the service, real call 1, failure. Again, real call 2, failure. Again, real call 3, answer. On the way back the cache stores the menu, and the log returns it. Now the second question. Log writes line 2. The cache has the menu and returns it. Retry and the service do not hear of it. Sum: 2 lines, 3 real calls.</p>
{run('wrap')}
<p>The output agrees: 2 lines and 3 real calls with the log outside, 3 lines and 3 real calls with the log inside. The class MenuService was written once and never opened. Set failures to 3 and the third try fails too. Then Retry gives the error to the caller, because it was told to try three times and not for ever.</p>
<p>Look at the line that puts them together: Log(Cache(Retry(service))). You read it from outside to inside like the layers of a coat. This line is the only place that knows the order. One dangerous order is a retry around something that has a retry inside. Three tries times three tries are nine calls to a service that is already in trouble. The chapter on resilience called this a retry storm.</p>
{versus('Four patterns that look alike on paper', ['', 'What the inner object is', 'What the wrapper is for'], [
    ['Decorator', 'the same promise', 'add a behaviour, such as a log or a cache'],
    ['Proxy', 'the same promise', 'control the access: load it late, check rights, reach it over a network'],
    ['Adapter', 'a different promise', 'translate, so that a foreign class fits our socket'],
    ['Facade', 'many objects', 'give one simple door to a complicated house']],
    'Ask what the wrapper changes: the behaviour, the access, the shape or the number of doors.')}
<p>In words: if you own the promise and want to add something, it is a decorator. If another company&rsquo;s library calls the method charge and you need pay, an adapter with three lines keeps their word out of your code. This is the one you will write most often.</p>
<p>So the two patterns of this lesson solve opposite problems. The observer lets an object speak without knowing who listens. The decorator lets you add something to an object without its knowing.</p>
{see('system-design', 'sd-delivery', 'Delivery guarantees', 'The outbox in full: how the news and the order are stored together, and why listeners must accept repeats.')}
''', kw=['observer', 'decorator', 'event bus', 'adapter', 'proxy', 'facade', 'Observable', 'wrapper', 'retry'])

K.lesson('state', 'State, and when to leave patterns out', f'''
<h3>The traffic light</h3>
<p>A traffic light shows one of a few pictures, and from each picture only certain others can follow. After green comes yellow, never red at once. It would be easy to build one with three switches, one for each lamp. Then there would be eight combinations of on and off, and most of them would be dangerous. Real lights are built so that the wrong combinations cannot happen.</p>
<p>Many things in programs are such lights: an order, a trip, a door, a payment. At each moment they are in one state, and an event leads to the next. The lamps are usually fields such as paid, cooked and cancelled, each true or false. Three of them allow eight combinations, for example an order that is cancelled and cooked and not paid. With six fields there are 64. Nobody has thought about 64 combinations, but the program will visit them. A traffic light changes only by its clock, while an order gets its wishes from people, who press everything at any time.</p>
<h3>Write the rule as a table</h3>
<p>Instead of six yes and no fields we take one field with one word. And we write down for each word which wishes are allowed and where they lead. This is called a state machine. It is no more than a table, and the table can be read by somebody who does not program. For our order it says: a new order can be paid or cancelled. A paid order can be cooked or cancelled, and when it is cancelled, the money must be returned. Once the cook has begun, there is no way back.</p>
<p>The last sentence is a decision of the canteen and not of a programmer. That is the beauty of the table. You can put it before the cook and ask whether it is right. With thirty ifs that is impossible.</p>
{run('state')}
<p>In the first row the guest wants to cancel while the food is being cooked. The answer is no, and the order goes on to served. In the second row he cancels in time. The order goes to refunding, a wish to cook is refused, and when the money is back, it is cancelled. In the third row somebody wants to cook before the payment, and somebody presses pay twice. Both extra wishes are refused, and the order is paid once. The last line shows a small gift of the table: the program can ask it which buttons to show.</p>
<p>Try to add a wish. The guest may change the dish as long as the order is new. You add one entry to one row, and the state stays new. Everything else follows. Then try to find out what happens with a wish that nobody has foreseen, such as serve for a new order. It is not in the table, so the answer is no. The unknown is forbidden. With ifs it is usually the other way round.</p>
<h3>Table or classes</h3>
<p>The pattern named state in the book goes one step further. Each state becomes a class with the same promise. The order holds an object for its present state and passes every wish to it, and the state object decides what follows. This is worth it when each state does a lot of its own. A lift that is moving reacts to a button in a completely different way than a lift with open doors.</p>
<p>If the states only differ in what is allowed, take the table. If they differ in what they do, take classes. It looks like strategy, because in both cases an object is exchanged behind a promise. The difference is who exchanges it. A strategy is chosen from outside and usually stays. A state changes itself, by what happens to it.</p>
<h3>Singleton, the pattern with a bad name</h3>
<p>One more pattern belongs in this chapter, because you will be asked about it. A singleton is a class that makes sure that there is only one object of it, and that everybody can reach it from everywhere. People use it for settings, for the database connection and for logs.</p>
<p>The first half is often reasonable. There is one pool of connections in a program. The second half is the trouble. An object that can be reached from everywhere is the open cash box from the first lesson. Its use does not appear in any constructor, so nobody sees who depends on it. Tests disturb each other, because they share it. And when one day you need two of them, for two databases, the assumption is spread over a hundred files.</p>
<p>The alternative is simple. Make one object at the start of the program and hand it in. There is still only one, and it is so because you made one and not because the class forbids a second. If someone asks you for a singleton that is safe with several threads, know the answer in your language. In Python a module is loaded once, in Java an enum with one value or a static holder does it. Then add in one sentence that you would rather hand the object in.</p>
{story('What the authors would change', '22 October 2009, fifteen years after the book', '<p>In an interview Erich Gamma said that he was in favour of dropping Singleton, because its use is almost always a sign of a problem in the design. The group had also thought about sorting the patterns anew. A small core of important ones would come first, some rarely used ones would move to the back, and new ones would come in, among them dependency injection. He called it notes in a draft state, not a new edition.</p>', 'https://www.informit.com/articles/article.aspx?p=1404056')}
<h3>When not to use a pattern</h3>
<p>There is an illness that nearly everyone catches after the first book about patterns. Every if becomes a strategy, every call an event, and a program that adds two numbers has nine classes. The people are not stupid. They have learned solutions, and now they look for problems that fit.</p>
<p>The cure is to turn the order round. First comes a pain that you can point at: this function has been opened five times this year, or this cannot be tested without a network. Then you look for a cut that removes the pain. If that cut has a name, use the name, because it saves explanations. In 2004 Bill Venners asked Erich Gamma about this, and his advice was not to throw patterns into a design at the start, but to use them as you go and understand more of the problem. And where you do not need them, he said, keep the design simple.</p>
<p>Here is a test for each class you want to add. Say what change it makes cheaper, and who asked for that change. If the answer begins with &ldquo;maybe one day&rdquo;, leave it out. Adding an interface later takes an hour with the tools of today. Removing a wrong one that forty files use takes a week.</p>
{table(['The pain you can point at', 'The cut that helps', 'Do without it when'], [
    ['Several ways to do the same thing, and more come', 'Strategy', 'there are two, and they never change'],
    ['The right object depends on a setting or an input', 'Factory', 'there is nothing to choose'],
    ['Others want to know that something happened', 'Observer', 'the thing is wrong without them, then call them directly'],
    ['Logs, caches, retries around something', 'Decorator', 'there is one place and one of them'],
    ['A foreign class has the wrong shape', 'Adapter', 'you can change the foreign class'],
    ['Yes and no fields that contradict each other', 'State machine', 'there are two states'],
    ['Only one object should exist', 'Make one and hand it in', 'always do this instead of a global singleton']])}
<p>To use the table, start in the left column and never in the middle. If you do not find your pain on the left, you probably do not need a pattern. You need a function with a good name.</p>
<h3>How to speak about it</h3>
<p>Say the reason first and the name second. &ldquo;The price rules change every month, so I give them one promise and choose by name, a strategy with a small factory&rdquo; is a good sentence. &ldquo;I use strategy, factory and observer here&rdquo; is a list of vocabulary. In a design round the first speaker is asked an interesting next question, and the second one is asked why.</p>
{ladder(
    '<p>Put things and the rules for them into one box, and let others ask the box instead of reaching in. Boxes that keep the same promise can be exchanged.</p>',
    '<p>A class bundles state and methods and protects an invariant. Interfaces are promises, and polymorphism picks the code at the moment of the call. SOLID gives five questions about change, and strategy, factory, observer, decorator and state are named answers to common troubles.</p>',
    '<p>Every cut makes one axis of change cheap and the other expensive. Substitution is about behaviour and not about signatures, so it is checked with contract tests. Prefer composition, inject dependencies at the borders, and model life cycles as explicit tables.</p>',
    '<p>The same forces act between services: contracts, versions, events and ownership. A pattern is justified by the history of changes and by who asks for them, and good reviewers remove abstractions as often as they add them.</p>')}
{grow('Write the lunch card with its two rules and try to break it from outside.', 'Take a function with a long if over kinds, and give the kinds one promise and a table that makes them.', 'Go through the last fifty changes of a real project, count the files for each, and propose one cut with numbers.')}
{setup('Four languages on one machine', [
    ('Python', 'Version 3.12 or newer. Check with <code>python3 --version</code>. On Windows install it with <code>winget install Python.Python.3.14</code>, on macOS with <code>brew install python</code>, on Debian or Ubuntu with <code>sudo apt install python3</code>.'),
    ('Java', 'A JDK of version 21 or newer. On Windows <code>winget install EclipseAdoptium.Temurin.21.JDK</code>, on macOS <code>brew install openjdk@21</code>, on Debian or Ubuntu <code>sudo apt install openjdk-21-jdk</code>. A single file runs with <code>java payment.java</code>.'),
    ('JavaScript and TypeScript', 'Node.js 22.18 or newer runs both. A TypeScript file runs with <code>node payment.ts</code>, because Node removes the types. Install it from <code>nodejs.org</code> or with your package manager.')])}
{lab('The happy hour in your language', 'Download the payment program in your language. Add a third way to pay, a guest account that may go down to minus 20.00 and never lower. Change the function buy as little as possible, best not at all. Then write the promise test from the lesson on stand ins in your language and run it against all three classes. At last let a friend read your class for two minutes and ask him what its invariant is.')}
''', kw=['state machine', 'state pattern', 'singleton', 'over engineering', 'when not to use patterns', 'Erich Gamma', 'YAGNI'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Objects</b>: data and the rules that protect it live in one place. The rule that is always true is the invariant.',
    '<b>Promises</b>: callers know an interface, and classes keep it. Prefer to have an object inside over being a kind of it.',
    '<b>Cuts</b>: things that change for the same reason belong together. Each cut makes one kind of change cheap and another one dear.',
    '<b>Stand ins</b>: ask for no more and deliver no less. Check the promise with one test for all classes, and hand in clocks and networks from outside.',
    '<b>Strategy and factory</b>: use one of several ways without knowing which, and make the right one in one place.',
    '<b>Observer and decorator</b>: speak without knowing who listens, and add behaviour without opening the object.',
    '<b>State</b>: one word and a table of allowed steps instead of many yes and no fields. First the pain, then the pattern.'],
    'Next: The low level design round, where these pieces become a parking lot, a lift and a shared holiday budget.')}
{files('Two tasks: a card that keeps its promise, and wrappers around a function that fails.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the main reason to put the balance of a card inside an object?', ['The program runs faster', 'The rule for the balance stands in one place and nobody can go around it', 'It uses less memory', 'Every number must be in a class'], 1, 'The cashier behind the box.', 'If only two methods can change the number, you check two methods and know that the rule holds. Speed and memory become slightly worse, not better. And plain numbers without a rule need no class at all.')
K.quiz('e', 'What is an interface?', ['A class with many fields', 'A list of actions with their meaning, without saying how they are done', 'The screen of a program', 'A private method'], 1, 'The socket in the wall.', 'It is the promise on which caller and class agree. The word also names what a user sees on a screen, which is why this option tempts, but here it means the promise between two pieces of code.')
K.quiz('e', 'A class called Menu should use a list inside. Which sentence speaks for composition?', ['A menu is a list and can do all that a list can', 'A menu has a list and offers only its own actions', 'Lists are slow', 'Inheritance is forbidden'], 1, 'Say the second half of the sentence aloud.', 'With inheritance everybody could also clear or sort the menu, and our counter would miss dishes, as the program showed. Inheritance is not forbidden, but it gives away all doors of the parent.')
K.quiz('e', 'Which fields are the best model for the progress of an order?', ['paid, cooked, served and cancelled as yes or no', 'One field with the present state and a table of allowed steps', 'A text that everybody may write', 'The time of the last change'], 1, 'The traffic light.', 'Four yes or no fields allow sixteen combinations, and most of them make no sense. One word can never contradict itself, and the table refuses every step that nobody has planned.')
K.quiz('m', 'A stand in for a payment class throws an error for amounts above 5.00, although the promise knows only yes and no. Which principle is broken?', ['Single responsibility', 'Liskov substitution', 'Open and closed', 'None, since the method name is the same'], 1, 'The substitute who wants blue ink.', 'It asks for more than the original did, so callers that were correct now crash. The same method name satisfies the compiler, and that is exactly why the mistake is easy to overlook.')
K.quiz('m', 'A shop adds new kinds of customers every month and almost never a new thing to do with them. How should the code be cut?', ['One function for each thing, with an if for each kind', 'One class for each kind', 'Everything in one class', 'One file for each line'], 1, 'Count the red frames in the table.', 'A new kind is then one new file. With one function for each thing, every new kind opens all functions. If new things to do were frequent, the first answer would be right, so the reason matters more than the answer.')
K.quiz('m', 'What does the factory in the delivery example do for the design?', ['It makes objects faster', 'It keeps the choice of the class in one place', 'It removes all knowledge about classes from the program', 'It replaces the interface'], 1, 'The if did not disappear, it moved.', 'All names stand in one table, and the checkout knows none of them. The knowledge is not gone, it is collected. The interface is still needed, since it is what the checkout relies on.')
K.quiz('m', 'A listener for bonus points fails, and now nobody can buy anything. What went wrong?', ['The observer pattern is always wrong', 'The announcement calls the listeners directly and lets their errors through', 'There are too few listeners', 'The points must be counted first'], 1, 'The stumbling neighbour.', 'The error climbs through the bus into the sale. Catch and record errors for each listener, or write the news down and deliver it later. Another order would only change which listeners are hurt.')
K.quiz('m', 'In which order do you wrap a service if the log should show every real try?', ['Log(Cache(Retry(service)))', 'Cache(Retry(Log(service)))', 'Retry is not needed', 'The order does not matter'], 1, 'The log sees what passes through it.', 'The log must sit inside of the retry, next to the service. In the first order it sees only the questions of the caller. That order is useful too, but it answers another question.')
K.quiz('h', 'Why does the reminder class receive a clock as a parameter?', ['Because the clock of the computer is wrong', 'So that the rule can be tested at any hour, and depends on a promise and not on a detail', 'Because constructors need two parameters', 'To save battery'], 1, 'Testing 23 o clock in the afternoon.', 'The valuable rule should not depend on something that is different at each run. With a fixed clock both cases run in a millisecond. The clock may be perfectly right, and the class would still be hard to test without this.')
K.quiz('h', 'You have 3 ways to deliver and 4 kinds of weather, and somebody writes a class for each combination. What is the better design?', ['Twelve classes are fine', 'Two promises, one for the way and one for the weather, so 3 + 4 = 7 classes', 'One class with twelve ifs', 'Inheritance with three levels'], 1, 'Before you add a class, multiply.', 'When the number of classes is a product, two independent things were pressed into one promise. With two promises they add up. One class with twelve ifs has the same twelve cases, only harder to see.')
K.quiz('x', 'A colleague proposes an interface for a class that has one implementation, does no input or output, and has not changed in two years. What do you answer?', ['Yes, every class needs an interface', 'Not now. It adds a jump for the reader, makes no known change cheaper, and can be added in an hour when a second one comes', 'No, interfaces are bad', 'Yes, and also a factory'], 1, 'Say which change it makes cheaper, and who asked for it.', 'An abstraction is paid for by every reader. Here nobody gets anything for it. The opposite rule, never use interfaces, is as wrong. At the border to a clock, a network or a second implementation it pays at once.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A card has 12.00. Lunch costs 6.50, and the object refuses what it cannot pay. After two attempts to buy lunch and one loading of 5.00, how much is on the card?', '10.50', 'The second lunch is refused.', ['12.00 − 6.50 = 5.50.', 'The second lunch costs 6.50, which is more than 5.50, so nothing changes.', eq('5.50 + 5.00 = 10.50')], check=10.5)
K.calc('e', 'An order is described by 5 fields that are each yes or no. How many combinations are possible?', '32', 'Each field doubles the number.', ['One field has 2 combinations, two fields have 4.', 'Each further field doubles it.', eq('2 × 2 × 2 × 2 × 2 = 32')], check=32)
K.calc('m', 'A shop has 6 kinds of customers and 4 things it does with each. The code has one function for each thing. A 7th kind is added. How many old functions must be opened?', '4', 'Each function contains an if for every kind.', ['There are 4 functions, one for each thing.', 'Each of them needs a branch for the new kind.', eq('4 old functions. With one class for each kind it would be 0')], check=4)
K.calc('m', 'A service fails 2 times and then works. It is wrapped as Log(Cache(Retry(service))) with up to 3 tries. The caller asks 5 times for the same thing. How many lines does the log have, and how many real calls are there? Add the two numbers.', '8', 'The cache answers from the second question on.', ['Log lines: one for each question, 5.', 'Real calls: 2 failures and 1 success for the first question, none later, 3.', eq('5 + 3 = 8')], check=8)
K.calc('m', 'An outer wrapper tries 3 times, and inside it another wrapper also tries 3 times. The service is down. How many real calls does one question of the caller cause?', '9', 'Each outer try starts a full inner round.', ['One outer try causes 3 inner tries.', 'There are 3 outer tries.', eq('3 × 3 = 9 calls to a service that is already in trouble')], check=9)
K.calc('m', 'A sale saves the order in 5 ms and then calls 6 listeners one after the other, 40 ms each. How many ms does the buyer wait? ', '245', 'He waits for all of them.', ['Six listeners need 6 × 40 = 240 ms.', 'Add the saving of the order.', eq('240 + 5 = 245 ms. With the news written down first it would be about 6 ms')], check=245)
K.calc('h', 'There are 4 ways to deliver, 3 kinds of weather and 2 kinds of customers, all independent. How many classes are saved if you use three small promises instead of one class for each combination?', '15', 'A product against a sum.', ['One class for each combination: 4 × 3 × 2 = 24.', 'Three promises: 4 + 3 + 2 = 9.', eq('24 − 9 = 15 classes')], check=15)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cardbox', 'm', 'A card with a daily limit',
         '<p>Write a class <code>LimitCard(cents, limit)</code> with the methods <code>top_up(cents)</code>, <code>pay(cents)</code>, <code>new_day()</code> and <code>balance()</code>. The method pay takes the money and returns True only if the amount is above zero, there is enough on the card, and the sum paid since the last new_day does not go above limit. Otherwise it returns False and changes nothing. The method top_up returns True and adds the amount if it is above zero, else it returns False. The function <code>play(card, steps)</code> is given. It runs a list of steps and returns the answers.</p>',
         '''
class LimitCard:
    def __init__(self, cents, limit):
        pass

    def top_up(self, cents):
        return False

    def pay(self, cents):
        return False

    def new_day(self):
        pass

    def balance(self):
        return 0


def play(card, steps):
    return [getattr(card, name)(*args) for name, *args in steps]
''', [('play(LimitCard(2000, 800), [("pay", 650), ("pay", 250), ("pay", 150), ("balance",)])', [True, False, True, 1200]),
      ('play(LimitCard(2000, 800), [("pay", 800), ("pay", 1), ("new_day",), ("pay", 800), ("balance",)])', [True, False, None, True, 400]),
      ('play(LimitCard(100, 800), [("pay", 200), ("pay", -5), ("top_up", -5), ("top_up", 200), ("pay", 300), ("balance",)])', [False, False, False, True, True, 0])],
         '''
class LimitCard:
    def __init__(self, cents, limit):
        self._cents, self._limit, self._today = cents, limit, 0

    def top_up(self, cents):
        if cents <= 0:
            return False
        self._cents += cents
        return True

    def pay(self, cents):
        if cents <= 0 or cents > self._cents or self._today + cents > self._limit:
            return False
        self._cents -= cents
        self._today += cents
        return True

    def new_day(self):
        self._today = 0

    def balance(self):
        return self._cents


def play(card, steps):
    return [getattr(card, name)(*args) for name, *args in steps]
''', 'Check everything first, and change something only when all checks have passed.', '<p>The three conditions stand together in one line, before the first change. A solution that takes the money first and gives it back when the limit is reached also passes these tests, but it is wrong for a moment, and another thread may look in that moment. In the first test the 2.50 are refused and must not count for the day, otherwise the 1.50 would be refused as well.</p>')
K.assign('wrappers', 'm', 'Put the wrappers on in the given order',
         '<p>A service is a function that takes a key and returns a value or raises ConnectionError. Write <code>wrap(service, names, log)</code>. names lists wrappers from the outside to the inside and may contain "log", "cache" and "retry". The wrapper log appends the key to the list log and passes on. The wrapper cache remembers values by key and never remembers an error. The wrapper retry tries up to 3 times and then lets the last error through. Return the wrapped function. The helper <code>trial(names, failures, keys)</code> is given. It returns the answers, the log and the number of real calls.</p>',
         '''
def wrap(service, names, log):
    return service


def trial(names, failures, keys):
    calls, left, log = [], [failures], []

    def service(key):
        calls.append(key)
        if left[0] > 0:
            left[0] -= 1
            raise ConnectionError
        return key.upper()

    f, answers = wrap(service, names, log), []
    for key in keys:
        try:
            answers.append(f(key))
        except ConnectionError:
            answers.append("error")
    return answers, log, len(calls)
''', [('trial(["log", "cache", "retry"], 2, ["a", "a", "b"])', [['A', 'A', 'B'], ['a', 'a', 'b'], 4]),
      ('trial(["cache", "retry", "log"], 2, ["a", "a", "b"])', [['A', 'A', 'B'], ['a', 'a', 'a', 'b'], 4]),
      ('trial(["cache", "log"], 1, ["a", "a", "a"])', [['error', 'A', 'A'], ['a', 'a'], 2]),
      ('trial(["retry"], 5, ["a", "a"])', [['error', 'A'], [], 6])],
         '''
def wrap(service, names, log):
    def with_log(inner):
        def f(key):
            log.append(key)
            return inner(key)
        return f

    def with_cache(inner):
        kept = {}
        def f(key):
            if key not in kept:
                kept[key] = inner(key)
            return kept[key]
        return f

    def with_retry(inner):
        def f(key):
            for n in range(3):
                try:
                    return inner(key)
                except ConnectionError:
                    if n == 2:
                        raise
        return f

    makers = {"log": with_log, "cache": with_cache, "retry": with_retry}
    for name in reversed(names):
        service = makers[name](service)
    return service


def trial(names, failures, keys):
    calls, left, log = [], [failures], []

    def service(key):
        calls.append(key)
        if left[0] > 0:
            left[0] -= 1
            raise ConnectionError
        return key.upper()

    f, answers = wrap(service, names, log), []
    for key in keys:
        try:
            answers.append(f(key))
        except ConnectionError:
            answers.append("error")
    return answers, log, len(calls)
''', 'Begin with the innermost wrapper, so go through the names from the end.', '<p>Each wrapper takes a function and returns a function of the same kind. That is the whole decorator pattern, and here it needs no class. The makers stand in a table, which is a small factory. In the third test the first question fails and must not be remembered, otherwise the cache would repeat the error for ever.</p>')

K.must('Invariant', 'The rule that is true whenever nobody is inside the object. If you cannot name one, you may not need a class.')
K.must('Interface and composition', 'Rely on a small promise. Hold the helper inside instead of inheriting from it.')
K.must('SOLID', 'One boss for each class, add without opening, stand ins keep the whole promise, small promises, rules do not know details.')
K.must('Strategy, factory', 'Several ways behind one promise. One place that makes the right one.')
K.must('Observer, decorator, adapter', 'Announce without knowing who listens. Add behaviour with the same shape. Translate a foreign shape.')
K.must('State machine', 'One word and a table of allowed steps. What is not in the table is refused.')

T = K.topic(
    slug='sd-oop-patterns', topic='sd-oop-patterns', step=(3, 'The other rounds and the levels', 'sd-i3', 'Low level design, staff level work and full mock interviews.', 'Advanced to staff'),
    title='Object oriented design and patterns', short='OOP and patterns', badge='8.13', minutes=150,
    lead='From a number that anybody may change to a design that can be changed without fear. You build objects that protect their rules, promises that several classes keep, the five SOLID principles with a test for each, and the patterns that the low level design round needs: strategy, factory, observer, decorator, adapter and state. Every one starts with a pain, and the last lesson says when to leave them out.',
    desc='object oriented programming, class, object, encapsulation, invariant, interface, polymorphism, inheritance, composition, SOLID principles, single responsibility, open closed, Liskov substitution, interface segregation, dependency inversion, dependency injection, design patterns, strategy, factory, builder, observer, decorator, adapter, proxy, facade, state machine, singleton',
    summary='Classes, interfaces, SOLID and the patterns that matter, built from everyday pictures and small programs, with the price of each and when not to use it.',
    keywords=['object oriented design', 'SOLID', 'design patterns', 'strategy', 'factory', 'observer', 'decorator', 'state machine', 'composition'],
    recap='<p>Guard data with its rules, rely on small promises, cut where changes come, and name a pattern only after you can name the pain.</p>',
    added='2026-12-25')
