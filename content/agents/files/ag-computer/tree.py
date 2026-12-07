# 2.3 Computer use and browser agents
# Example "tree" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A page as an accessibility tree: roles and names. The agent finds targets by meaning, not by pixels.
page = [
    {"role": "textbox", "name": "Search products", "id": 1},
    {"role": "button", "name": "Search", "id": 2},
    {"role": "link", "name": "Steel water bottle, 1 litre, 349 rupees", "id": 3},
    {"role": "button", "name": "Add to cart", "id": 4},
    {"role": "button", "name": "Buy now", "id": 5},
]

def find(role, words):
    for el in page:
        if el["role"] == role and all(w.lower() in el["name"].lower() for w in words):
            return el
    return None

plan = [("type", find("textbox", ["search"]), "water bottle"),
        ("click", find("button", ["search"]), None),
        ("click", find("button", ["add", "cart"]), None)]
for action, el, text in plan:
    print(action, "->", el["name"], "(id", str(el["id"]) + ")", "with", repr(text) if text else "")
