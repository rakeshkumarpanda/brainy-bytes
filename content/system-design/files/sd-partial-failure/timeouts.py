# 4.1 The trouble with distributed systems
# Example "timeouts" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Which timeout is right? 10,000 answers of a healthy server, most of them quick, a few slow.
import random

random.seed(4)
answers = []
for _ in range(10000):
    ms = random.lognormvariate(3.0, 0.4)       # around 20 ms
    if random.random() < 0.01:                 # one in a hundred meets a queue or a pause
        ms += random.uniform(100, 900)
    answers.append(ms)
answers.sort()

def percentile(p):
    return answers[int(len(answers) * p / 100) - 1]

print("half are done in", round(percentile(50)), "ms, 99 percent in", round(percentile(99)),
      "ms, 99.9 percent in", round(percentile(99.9)), "ms")
print("timeout   healthy answers given up   wait for a dead server, 3 attempts")
for timeout in (30, 60, 100, 300, 1000, 5000):
    given_up = sum(a > timeout for a in answers)
    print(f"{timeout:5d} ms   {given_up:6d} = {given_up / len(answers):6.2%}            {3 * timeout / 1000:7.2f} s")
