# 1.2 The tool loop in depth: parallel calls, retries and side effects
# Example "idem" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Idempotency: a retried booking must not book twice
done = {}                      # idempotency key -> earlier result
bookings = []

def book_ticket(train, key):
    if key in done:
        return done[key] + " (repeat, nothing new booked)"
    bookings.append(train)
    done[key] = f"booked {train}, PNR {4500 + len(bookings)}"
    return done[key]

print(book_ticket("Intercity", key="run42-step3"))
print(book_ticket("Intercity", key="run42-step3"))     # the network failed, the harness retried
print("bookings made:", len(bookings))
