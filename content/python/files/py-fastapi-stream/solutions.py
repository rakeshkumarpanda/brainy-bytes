# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: Read an event stream
# Write parse_sse(text). The text is an event stream. Return a list of dicts with the keys id, event
# and data, one for each message. Lines that start with a colon are ignored. event is "message" if
# it is not given, and id is the last id seen so far or None. Several data lines are joined with a
# new line. A message without any data line is not returned, but its id counts.
# Why it works: The last test has no empty line at the end, so the message is not complete and must
# not be shown. The id lives longer than one message, because it is what the client sends after a
# break.

def parse_sse(text):
    out, last_id, event, data = [], None, "message", []
    for line in text.split("\n"):
        if line == "":
            if data:
                out.append({"id": last_id, "event": event, "data": "\n".join(data)})
            event, data = "message", []
        elif not line.startswith(":"):
            name, _, value = line.partition(": ")
            if name == "id":
                last_id = value
            elif name == "event":
                event = value
            elif name == "data":
                data.append(value)
    return out


# ================================================================== task 2: A queue with a rule for slow readers
# Write the class ReaderQueue(limit, rule). put(x) adds a message and returns "ok". If there are
# already limit messages, the rule decides. With "drop" the oldest is removed, the new one is added
# and "dropped" is returned. With "close" the queue is emptied and closed and "closed" is returned,
# and every later put also returns "closed". take() returns the oldest message, or None if there is
# none.
# Why it works: In both cases the memory has an upper limit. The difference is who notices: with
# drop the reader misses something and stays, with close he must come back with his last id.

from collections import deque


class ReaderQueue:
    def __init__(self, limit, rule):
        self.limit, self.rule = limit, rule
        self.items = deque()
        self.closed = False

    def put(self, x):
        if self.closed:
            return "closed"
        if len(self.items) < self.limit:
            self.items.append(x)
            return "ok"
        if self.rule == "drop":
            self.items.popleft()
            self.items.append(x)
            return "dropped"
        self.items.clear()
        self.closed = True
        return "closed"

    def take(self):
        return self.items.popleft() if self.items else None


def play(rule):
    q = ReaderQueue(2, rule)
    log = [q.put(1), q.put(2), q.put(3), q.take(), q.put(4)]
    return log + [q.take(), q.take(), q.take()]


# ================================================================== task 3: No gap between past and live
# A client comes back. It has everything up to last_id. The server first joins the live channel,
# then reads the history. So the two lists can overlap, and live messages may be older than the end
# of the history. Write catch_up(last_id, history, live). Both lists hold pairs (id, text), history
# is sorted by id, live is in the order of arrival. Return the texts that must be sent: each id only
# once, only ids larger than last_id, in growing order of the id.
# Why it works: Joining first and reading second makes overlaps and never gaps. Overlaps can be
# removed with the id. A gap cannot be repaired, because nobody knows that it is there.

def catch_up(last_id, history, live):
    new = {i: text for i, text in history + live if i > last_id}
    return [new[i] for i in sorted(new)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read an event stream", [('parse_sse("id: 1\\ndata: a\\n\\nid: 2\\nevent: end\\ndata: b\\n\\n")', [{'id': '1', 'event': 'message', 'data': 'a'}, {'id': '2', 'event': 'end', 'data': 'b'}]), ('parse_sse(": ping\\n\\ndata: x\\ndata: y\\n\\n")', [{'id': None, 'event': 'message', 'data': 'x\ny'}]), ('parse_sse("id: 9\\n\\ndata: z\\n\\n")', [{'id': '9', 'event': 'message', 'data': 'z'}]), ('parse_sse("data: not complete")', [])]))
    results.append(check("Task 2: A queue with a rule for slow readers", [('play("drop")', ['ok', 'ok', 'dropped', 2, 'ok', 3, 4, None]), ('play("close")', ['ok', 'ok', 'closed', None, 'closed', None, None, None])]))
    results.append(check("Task 3: No gap between past and live", [('catch_up(2, [(1, "a"), (2, "b"), (3, "c"), (4, "d")], [(4, "d"), (5, "e")])', ['c', 'd', 'e']), ('catch_up(0, [], [(2, "b"), (1, "a")])', ['a', 'b']), ('catch_up(5, [(4, "d"), (5, "e")], [(5, "e")])', []), ('catch_up(1, [(1, "a"), (3, "c")], [(2, "b"), (3, "c")])', ['b', 'c'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
