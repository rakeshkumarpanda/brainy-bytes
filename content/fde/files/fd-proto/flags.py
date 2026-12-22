# 3.1 Rapid prototyping on customer data
# Example "flags" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Feature flags keep half built or faked features out of the demo path, and make the fake visible in code
FLAGS = {"real_search": True, "real_login": False, "export": False}

def login(user):
    if FLAGS["real_login"]:
        return f"{user} signed in with the customer's single sign on"
    return f"{user} signed in as a demo user (FAKED: no single sign on yet)"

def menu():
    items = ["Search claims"]
    if FLAGS["export"]:
        items.append("Export to Excel")
    return items

print(login("asha"))
print("Menu:", menu())
faked = [name for name, on in FLAGS.items() if not on]
print("Say in the demo that these are not real yet:", ", ".join(faked))
