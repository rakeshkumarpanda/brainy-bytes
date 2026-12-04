# 2.1 Groovy scripting with JSR223
# Example "share" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# vars against props: each thread has its own vars, all threads share one props
threads, loops = 3, 2
vars_of = [dict() for _ in range(threads)]
props = {}
for loop in range(loops):
    for t in range(threads):
        vars_of[t]["count"] = vars_of[t].get("count", 0) + 1
        props["count"] = props.get("count", 0) + 1
print("vars.count per thread:", [v["count"] for v in vars_of])
print("props.count shared   :", props["count"])
