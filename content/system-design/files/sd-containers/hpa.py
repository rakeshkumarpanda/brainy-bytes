# 7.6 Containers and Kubernetes from zero
# Example "hpa" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The rule of the Horizontal Pod Autoscaler, minute by minute. Each pod uses 1 percent of its request for each request per second.
from math import ceil

target = 60                      # percent of the requested processor time
lowest, highest = 2, 20
pods = 3
traffic = [150, 180, 190, 420, 900, 900, 400, 120]      # requests per second in each minute

for minute, rps in enumerate(traffic):
    use = rps / pods                                    # average percent for each pod
    ratio = use / target
    want = pods if abs(ratio - 1) <= 0.1 else ceil(pods * ratio)
    want = max(lowest, min(highest, want))
    print(f"minute {minute}: {rps:4d} per second, {pods:2d} pods at {use:4.0f}%, ratio {ratio:4.2f}, next: {want:2d} pods")
    pods = want
