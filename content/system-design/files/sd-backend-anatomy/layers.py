# 6.6 Anatomy of a production service
# Example "layers" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One order through three layers. Each layer has its own words for what goes wrong.
class SoldOut(Exception): pass
class StorageDown(Exception): pass

class Repository:                              # knows how tickets are stored
    def __init__(self, left, broken=False):
        self.left, self.broken = left, broken
    def tickets_left(self):
        if self.broken:
            raise StorageDown("no answer from the database")
        return self.left
    def save_order(self, quantity):
        self.left -= quantity

class TicketService:                           # knows the rules of the business
    def __init__(self, repo):
        self.repo = repo
    def order(self, quantity):
        left = self.repo.tickets_left()
        if quantity > left:
            raise SoldOut(f"wanted {quantity}, left {left}")
        self.repo.save_order(quantity)
        return left - quantity

def handler(service, form):                    # knows HTTP, and nothing else
    if not str(form.get("quantity", "")).isdigit():
        return 400, "quantity is missing or not a number"
    try:
        left = service.order(int(form["quantity"]))
    except SoldOut as e:
        return 409, f"not enough tickets: {e}"
    except StorageDown:
        return 503, "please try again later"
    return 201, f"order accepted, {left} left"

service = TicketService(Repository(left=3))
for form in ({"quantity": "2"}, {"quantity": "2"}, {}, {"quantity": "1"}):
    print(form, "->", *handler(service, form))
print("database down ->", *handler(TicketService(Repository(3, broken=True)), {"quantity": "1"}))
