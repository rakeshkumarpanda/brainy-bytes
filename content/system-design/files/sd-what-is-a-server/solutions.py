# 1.1 What happens when you open a link
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Add up the time of one request
# Write request_time(rtt, dns_cached, reuse, cache_hit). Use these rules: a DNS lookup costs rtt +
# 20 ms unless dns_cached is True. Without reuse, the TCP and the TLS handshakes cost rtt each. The
# request out and the response back cost rtt / 2 each. Load balancer and app code cost 6 ms, the
# cache lookup 1 ms, and a database query 10 ms unless cache_hit is True. Return the total in ms as
# a number.
# Why it works: Writing the path as a sum is how you find which stop to make cheaper first.

def request_time(rtt, dns_cached, reuse, cache_hit):
    total = 0.0
    if not dns_cached:
        total += rtt + 20
    if not reuse:
        total += 2 * rtt
    total += rtt / 2 + 6 + 1
    if not cache_hit:
        total += 10
    total += rtt / 2
    return total


# ================================================================== task 2: Read an HTTP request
# Write parse_request(raw). raw is the text of an HTTP/1.1 request: a request line, header lines, an
# empty line and a body, with lines ending in \r\n. Return a dict with method, path (without the
# query), query (the part after ? or an empty string), headers (a dict with lower case names and
# stripped values) and body.
# Why it works: Every web framework does exactly this before your handler runs.

def parse_request(raw):
    head, _, body = raw.partition("\r\n\r\n")
    lines = head.split("\r\n")
    method, target, _ = lines[0].split(" ")
    path, _, query = target.partition("?")
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()
    return {"method": method, "path": path, "query": query, "headers": headers, "body": body}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Add up the time of one request", [('request_time(40, False, False, False)', 197.0), ('request_time(40, True, True, True)', 47.0), ('request_time(100, True, False, True)', 307.0), ('request_time(10, False, True, False)', 57.0)]))
    results.append(check("Task 2: Read an HTTP request", [('parse_request("GET /a?x=1 HTTP/1.1\\r\\nHost: s.example\\r\\n\\r\\n")', {'method': 'GET', 'path': '/a', 'query': 'x=1', 'headers': {'host': 's.example'}, 'body': ''}), ('parse_request("POST /orders HTTP/1.1\\r\\nHost: s\\r\\nContent-Type: text/plain\\r\\n\\r\\ntwo pizzas")', {'method': 'POST', 'path': '/orders', 'query': '', 'headers': {'host': 's', 'content-type': 'text/plain'}, 'body': 'two pizzas'}), ('parse_request("DELETE /x HTTP/1.1\\r\\nX-Id:   7  \\r\\n\\r\\n")["headers"]', {'x-id': '7'})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
