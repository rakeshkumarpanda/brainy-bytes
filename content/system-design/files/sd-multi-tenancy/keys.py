# 6.5 Multi-tenancy: many customers on one system
# Example "keys" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The database is right, and still a customer sees foreign numbers. Three places that forgot the tenant.
from contextvars import ContextVar

orders = [("north", 1, 40), ("south", 1, 900), ("south", 2, 70)]
tenant = ContextVar("tenant")                                 # set once at the entrance of each request
cache = {}

def total(key):
    if key not in cache:
        cache[key] = sum(s for t, n, s in orders if t == tenant.get())
    return cache[key]

for name in ("north", "south"):
    tenant.set(name)
    print(f"{name}: key 'total' gives {total('total')}, key with tenant gives {total((name, 'total'))}")

def order(number):                                            # the lookup forgets the tenant
    return next(o for o in orders if o[1] == number)

def order_safe(number):
    return next((o for o in orders if o[0] == tenant.get() and o[1] == number), None)

print("south asks for order 1:", order(1), "| with the tenant:", order_safe(1))

queue = [{"job": "send invoice", "order": 1}]                 # which order 1?
queue_safe = [{"job": "send invoice", "order": 1, "tenant": "south"}]
tenant.set("nobody")                                          # the worker runs later, outside of any request
job = queue_safe[0]
tenant.set(job["tenant"])
print("the worker with the tenant in the job:", order_safe(job["order"]))
print("the worker without it:", "does not know whose order", queue[0]["order"], "is meant")
