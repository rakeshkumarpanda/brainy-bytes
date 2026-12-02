# 2.3 Tool calling: letting the model use your functions
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: A safe tool dispatcher
# Write dispatch(block, registry). block is a dict with "id", "name" and "input". registry maps
# names to functions. Call the function with the input as keyword arguments and return
# {"tool_use_id": id, "content": str(result)}. If the name is unknown or the call raises, return
# {"tool_use_id": id, "content": the error text, "is_error": True}. For an unknown name the text is
# "unknown tool NAME".
# Why it works: Every tool loop has a function like this at its heart.

def dispatch(block, registry):
    fn = registry.get(block["name"])
    if fn is None:
        return {"tool_use_id": block["id"], "content": "unknown tool " + block["name"], "is_error": True}
    try:
        return {"tool_use_id": block["id"], "content": str(fn(**block["input"]))}
    except Exception as e:
        return {"tool_use_id": block["id"], "content": str(e), "is_error": True}


# ================================================================== task 2: Count the tool calls in a history
# Write tool_calls(messages). messages is a list of dicts with "role" and "content". content is
# either a string or a list of blocks (dicts with "type"). Return a dict {"tool_use": count of
# tool_use blocks in assistant messages, "tool_result": count of tool_result blocks in user
# messages}.
# Why it works: Counting tool calls is the first metric in any agent dashboard.

def tool_calls(messages):
    out = {"tool_use": 0, "tool_result": 0}
    for m in messages:
        if isinstance(m["content"], str):
            continue
        for b in m["content"]:
            if m["role"] == "assistant" and b.get("type") == "tool_use":
                out["tool_use"] += 1
            if m["role"] == "user" and b.get("type") == "tool_result":
                out["tool_result"] += 1
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A safe tool dispatcher", [('dispatch({"id": "t1", "name": "add", "input": {"a": 2, "b": 3}}, {"add": lambda a, b: a + b})', {'tool_use_id': 't1', 'content': '5'}), ('dispatch({"id": "t2", "name": "fly", "input": {}}, {})', {'tool_use_id': 't2', 'content': 'unknown tool fly', 'is_error': True}), ('dispatch({"id": "t3", "name": "num", "input": {"s": "abc"}}, {"num": lambda s: int(s)})', {'tool_use_id': 't3', 'content': "invalid literal for int() with base 10: 'abc'", 'is_error': True})]))
    results.append(check("Task 2: Count the tool calls in a history", [('tool_calls([{"role": "user", "content": "hi"}])', {'tool_use': 0, 'tool_result': 0}), ('tool_calls([{"role": "user", "content": "sum"}, {"role": "assistant", "content": [{"type": "tool_use"}, {"type": "tool_use"}]}, {"role": "user", "content": [{"type": "tool_result"}, {"type": "tool_result"}]}, {"role": "assistant", "content": [{"type": "text"}]}])', {'tool_use': 2, 'tool_result': 2})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
