# 1.1 What an AI agent is: from chatbot to coworker
# Example "parts" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# The six parts of an agent in about 30 lines. The "model" is scripted, so this runs anywhere without a key.
goal = "Book the cheapest train from Pune to Mumbai on Friday"

seats = {"Deccan Express": 420, "Intercity": 375, "Pragati": 390}     # the environment: made up fares
booked = []

def search_trains(day):                    # tool 1: look, change nothing
    return dict(seats)

def book_ticket(train):                     # tool 2: changes the world, so it needs a yes
    booked.append(train)
    return "booked " + train

tools = {"search_trains": search_trains, "book_ticket": book_ticket}

def model(memory):                          # the brain: decides the next step from what it has seen
    if not memory:
        return ("search_trains", {"day": "Friday"})
    fares = memory[-1][2]
    if isinstance(fares, dict):
        cheapest = min(fares, key=fares.get)
        return ("book_ticket", {"train": cheapest})
    return ("final", "Done: " + memory[-1][2])

memory, LIMIT = [], 5                       # the harness: a loop, a step limit and an approval rule
for step in range(1, LIMIT + 1):
    action, arg = model(memory)
    if action == "final":
        print("final answer:", arg)
        break
    if action == "book_ticket":
        print("ask the human: may I book", arg["train"], "? -> yes")
    result = tools[action](**arg)
    memory.append((action, arg, result))
    print("step", step, action, arg, "->", result)
print("world now has bookings:", booked)
