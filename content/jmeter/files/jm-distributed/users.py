# 2.1 Distributed testing
# Example "users" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# JMeter does not split the load: every server runs every thread of the plan
def total_users(servers, threads_in_plan):
    return servers * threads_in_plan
def threads_per_server(goal, servers):
    return -(-goal // servers)          # round up
print("6 servers, plan has 1000 threads ->", total_users(6, 1000), "users (the manual's own example)")
for goal, servers in [(600, 3), (1000, 4), (2500, 6)]:
    t = threads_per_server(goal, servers)
    print(f"want {goal} on {servers} servers -> -Gusers={t} gives {total_users(servers, t)}")
