# 2.1 LLM APIs: calling models from code
# Example "sse" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Streaming arrives as server sent events: lines that start with "event:" and "data:".
# Here is a shortened, made up stream. The SDK does this parsing for you.
import json
raw = """event: message_start
data: {"type": "message_start"}

event: content_block_delta
data: {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello"}}

event: content_block_delta
data: {"type": "content_block_delta", "delta": {"type": "text_delta", "text": " there!"}}

event: message_stop
data: {"type": "message_stop"}"""

text = ""
for line in raw.splitlines():
    if line.startswith("data:"):
        event = json.loads(line[5:])
        if event["type"] == "content_block_delta":
            text += event["delta"]["text"]
            print("chunk:", repr(event["delta"]["text"]), "-> screen shows:", repr(text))
print("final:", text)
