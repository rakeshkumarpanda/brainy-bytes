# 2.3 CDNs and the edge
# Program "regex.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.
def steps(pattern, text):
    count = 0

    def match(p, t):                                  # does the pattern from p on fit the text from t on
        nonlocal count
        count += 1
        if p == len(pattern):
            return True
        if pattern[p] == "*":                         # a star takes as much as it can, then gives back
            for end in range(len(text), t - 1, -1):
                if match(p + 1, end):
                    return True
            return False
        return t < len(text) and text[t] == pattern[p] and match(p + 1, t + 1)

    for start in range(len(text) + 1):                # try every place in the text
        if match(0, start):
            break
    return count

print("length   steps when = is there   steps when it is missing")
for n in (10, 20, 40, 80):
    print(f"{n:6d}   {steps('**=*', 'x=' + 'x' * (n - 2)):21,d}   {steps('**=*', 'x' * n):24,d}")
print("one star, 80 letters, no = in the text:", f"{steps('*=*', 'x' * 80):,d} steps")
print("'=' in text, 80 letters:", "=" in "x" * 80, "after at most 80 looks")
