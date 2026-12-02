# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
# Example "limits" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Business rules belong on the server: a gift card redemption with limits checked server side (made up data)
CARDS = {"GC-1001": 500, "GC-1002": 0}
REDEEMED = set()

def redeem(order_total, code, amount):
    if code in REDEEMED:
        return "refused: card already used"
    balance = CARDS.get(code)
    if balance is None:
        return "refused: unknown card"
    if amount <= 0:
        return "refused: amount must be positive"
    if amount > balance or amount > order_total:
        return "refused: more than the card or the order is worth"
    REDEEMED.add(code)
    return f"ok: {amount} taken off, order now {order_total - amount}"

print(redeem(800, "GC-1001", 500))
print(redeem(800, "GC-1001", 500))
print(redeem(300, "GC-1002", -50))
