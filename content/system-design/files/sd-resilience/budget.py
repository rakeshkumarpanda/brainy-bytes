# 6.7 Resilience: when the neighbours are in trouble
# Example "budget" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One deadline for the whole journey. Every step looks at the time that is left. The clock is a number we move ourselves.
class TooLate(Exception): pass
now = 0

def call(name, takes, deadline, usual):
    """takes: how long it lasts today. usual: how long it normally lasts."""
    global now
    left = deadline - now
    if left < usual:
        print(f"  {now:5d} ms  {name}: {left} ms left, usually needs {usual}. Not even started")
        raise TooLate(name)
    spent = min(takes, left)
    now += spent
    if takes > left:
        print(f"  {now:5d} ms  {name}: stopped after {spent} ms, the time is up")
        raise TooLate(name)
    print(f"  {now:5d} ms  {name}: done, {deadline - now} ms left")

def order(stock_ms, payment_ms, deadline=1000):
    global now
    now = 0
    try:
        call("stock", stock_ms, deadline, usual=100)
        call("payment", payment_ms, deadline, usual=400)
        call("save", 50, deadline, usual=50)
        return "order accepted"
    except TooLate as e:
        return f"sorry, please try again ({e})"

for stock_ms, payment_ms in ((100, 400), (700, 400), (100, 5000)):
    print(f"stock takes {stock_ms} ms, payment {payment_ms} ms")
    print("  ->", order(stock_ms, payment_ms))
