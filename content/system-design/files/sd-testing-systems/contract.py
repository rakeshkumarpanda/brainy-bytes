# 6.9 Testing distributed systems
# Example "contract" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The shop writes down what it needs by testing itself against a stand-in. The price service then has to pass the list.
contract = []

class StandIn:
    """Answers like the price service and remembers what was asked and what was used."""
    def __init__(self, path, answer):
        self.path, self.answer, self.used = path, answer, set()
    def get(self, path):
        assert path == self.path
        return self
    def __getitem__(self, field):
        self.used.add(field)
        return self.answer[field]
    def write_down(self):
        contract.append({"path": self.path, "needs": {f: type(self.answer[f]).__name__ for f in sorted(self.used)}})

def label(prices, item):                              # the code of the shop
    p = prices.get(f"/price/{item}")
    return f"{p['title']}: {p['cents'] / 100:.2f}"

prices = StandIn("/price/7", {"title": "Atlas", "cents": 1250, "currency": "EUR"})
print("test of the shop:", label(prices, 7))
prices.write_down()
print("contract:", contract)

def verify(service):                                  # runs in the build of the price service
    problems = []
    for c in contract:
        answer = service(c["path"])
        for field, kind in c["needs"].items():
            got = type(answer.get(field)).__name__
            if got != kind:
                problems.append(f"{field} should be {kind}, is {'missing' if got == 'NoneType' else got}")
    return problems or "all fine"

versions = {
    "today": lambda path: {"title": "Atlas", "cents": 1250, "currency": "EUR"},
    "new field weight, currency dropped": lambda path: {"title": "Atlas", "cents": 1250, "weight": 800},
    "cents became text": lambda path: {"title": "Atlas", "cents": "1250", "currency": "EUR"},
    "cents renamed to amount": lambda path: {"title": "Atlas", "amount": 1250, "currency": "EUR"},
}
for name, service in versions.items():
    print(f"{name:36s}", verify(service))
