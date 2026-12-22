# 5.1 Containers and Kubernetes for customer installs
# Example "backoff" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A pod in CrashLoopBackOff: the kubelet waits 10 s, then doubles the wait each time, up to five minutes
def restart_delays(crashes, first=10, cap=300):
    delays, wait = [], first
    for _ in range(crashes):
        delays.append(wait)
        wait = min(wait * 2, cap)
    return delays

delays = restart_delays(8)
clock = 0
for n, wait in enumerate(delays, start=1):
    clock += wait
    print(f"crash {n}: wait {wait:3d} s, next start at {clock // 60} min {clock % 60:02d} s")
print("A crash loop does not fix itself. Read the logs of the last run: kubectl logs POD --previous")
