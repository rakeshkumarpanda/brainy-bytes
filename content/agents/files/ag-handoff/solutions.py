# 1.3 Handoffs and agents as tools
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Name the handoff tool
# Write handoff_name(agent_name). Return "transfer_to_" plus the agent name in lower case with
# spaces turned into underscores. For example "Billing agent" gives "transfer_to_billing_agent".
# Why it works: This is the same naming the OpenAI Agents SDK uses by default.

def handoff_name(agent_name):
    return "transfer_to_" + agent_name.lower().replace(" ", "_")


# ================================================================== task 2: Filter the history
# Write keep_chat(items). items is a list of dicts with a "role". Return a new list with only the
# items whose role is "user" or "assistant", in the same order.
# Why it works: Filtering on handoff keeps the next agent focused and cuts token cost.

def keep_chat(items):
    return [i for i in items if i["role"] in ("user", "assistant")]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Name the handoff tool", [('handoff_name("Billing agent")', 'transfer_to_billing_agent'), ('handoff_name("Tech")', 'transfer_to_tech'), ('handoff_name("Loans Desk Agent")', 'transfer_to_loans_desk_agent')]))
    results.append(check("Task 2: Filter the history", [('keep_chat([{"role": "user"}, {"role": "tool_call"}, {"role": "assistant"}])', [{'role': 'user'}, {'role': 'assistant'}]), ('keep_chat([])', []), ('keep_chat([{"role": "tool_result"}])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
