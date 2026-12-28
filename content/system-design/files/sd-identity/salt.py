# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Example "salt" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three users, two of them with the same password. What does somebody see who gets hold of the table?
import hashlib

people = {"asha": "tea-and-rain-7", "ben": "sunshine", "carl": "sunshine"}
salts = {"asha": "9f31", "ben": "c07a", "carl": "51de"}      # random in real life, and much longer

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]    # shortened, so that it fits on the page

print("without a salt")
for name, password in people.items():
    print(f"  {name:5s} {digest(password)}")

ready = {digest(p): p for p in ("123456", "password", "sunshine")}      # computed once, years ago
print("  one ready list opens:", [n for n, p in people.items() if digest(p) in ready])

print("with a salt")
for name, password in people.items():
    print(f"  {name:5s} {salts[name]} {digest(salts[name] + password)}")
print("  the ready list opens:", [n for n, p in people.items() if digest(salts[n] + p) in ready])

print("one letter changed:", digest("sunshine"), "and", digest("sunshinf"))
