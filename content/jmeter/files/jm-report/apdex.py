# 1.2 The HTML dashboard report
# Example "apdex" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# APDEX as the dashboard computes it: errors count as frustrated
def apdex(times, t=500, f=1500):
    sat = sum(1 for x in times if x != "ERR" and x <= t)
    tol = sum(1 for x in times if x != "ERR" and t < x <= f)
    return (sat + tol / 2) / len(times)
print("all fast      :", apdex([120, 200, 300]))
print("mixed         :", round(apdex([120, 480, 650, 900, 1700, 300, "ERR", 2200]), 3))
print("Product, real : 111 fast and 25 errors ->", round(apdex([22] * 111 + ["ERR"] * 25), 3))
