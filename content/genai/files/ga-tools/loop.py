# 2.3 Tool calling: letting the model use your functions
# Example "loop" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The tool loop, with a scripted stand in for the model so it runs anywhere
replies = iter([
    {"stop_reason": "tool_use", "content": [
        {"type": "tool_use", "id": "t1", "name": "add", "input": {"a": 1250, "b": 375}},
        {"type": "tool_use", "id": "t2", "name": "multiply", "input": {"a": 12, "b": 4}}]},
    {"stop_reason": "end_turn", "content": [{"type": "text", "text": "1250 + 375 = 1625 and 12 x 4 = 48."}]},
])
def model(messages):                      # in real code: client.messages.create(...)
    return next(replies)

FUNCS = {"add": lambda a, b: a + b, "multiply": lambda a, b: a * b}
messages = [{"role": "user", "content": "What is 1250 + 375, and 12 x 4?"}]
while True:
    reply = model(messages)
    messages.append({"role": "assistant", "content": reply["content"]})
    if reply["stop_reason"] != "tool_use":
        break
    results = []
    for block in reply["content"]:
        if block["type"] == "tool_use":
            value = FUNCS[block["name"]](**block["input"])
            print("ran", block["name"], block["input"], "->", value)
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(value)})
    messages.append({"role": "user", "content": results})
print("final:", reply["content"][0]["text"])
print("messages in history:", len(messages))
