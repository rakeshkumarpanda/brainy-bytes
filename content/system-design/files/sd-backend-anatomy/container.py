# 6.6 Anatomy of a production service
# Example "container" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Dependency injection by hand and by a container of a few lines.
import inspect

class Config:
    def __init__(self): self.db = "db.internal"
class Pool:
    def __init__(self, config: Config): self.name = "pool to " + config.db
class Clock:
    def today(self): return "Monday"
class Orders:
    def __init__(self, pool: Pool, clock: Clock): self.pool, self.clock = pool, clock
    def place(self): return f"saved with {self.pool.name} on {self.clock.today()}"

# by hand: one place that builds everything
by_hand = Orders(Pool(Config()), Clock())
print("by hand  :", by_hand.place())

# by a container: it reads the parameters of each class and builds what is needed first
def get(cls, ready):
    if cls not in ready:
        needs = [p.annotation for p in inspect.signature(cls.__init__).parameters.values() if inspect.isclass(p.annotation) and p.annotation is not p.empty]
        ready[cls] = cls(*[get(n, ready) for n in needs])
        print("built    :", cls.__name__, "from", [n.__name__ for n in needs])
    return ready[cls]

ready = {}
print("container:", get(Orders, ready).place())

# in a test: the same class, handed a false clock
class Sunday:
    def today(self): return "Sunday"
print("in a test:", Orders(Pool(Config()), Sunday()).place())
