# 2.3 Scaling vector search
# Example "replicas" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How many read replicas for a target query rate, with headroom
import math

def replicas(qps_target, qps_per_node, headroom=0.7):
    return math.ceil(qps_target / (qps_per_node * headroom))

for target in [200, 1_000, 5_000]:
    print(f"{target:5d} QPS target, 400 QPS per node at 70% load -> {replicas(target, 400)} nodes")
