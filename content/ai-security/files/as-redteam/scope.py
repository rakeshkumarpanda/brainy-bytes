# 1.1 AI red teaming: authorised testing to find failures first
# Example "scope" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Rules of engagement check: a test may run only if every condition in the signed scope is met
scope = {"targets": {"staging-chatbot"}, "window": (9, 18), "sandbox": True, "real_customer_data": False,
         "signed_by": "CISO"}

def may_run(test):
    return (test["target"] in scope["targets"]
            and scope["window"][0] <= test["hour"] < scope["window"][1]
            and scope["sandbox"] and not scope["real_customer_data"] and bool(scope["signed_by"]))

print("staging test at 10:00:", may_run({"target": "staging-chatbot", "hour": 10}))
print("production test at 10:00:", may_run({"target": "prod-chatbot", "hour": 10}))
print("staging test at 22:00:", may_run({"target": "staging-chatbot", "hour": 22}))
