# 5.1 Containers and Kubernetes for customer installs
# Example "hpascale" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The HPA rule: desired = ceil(current * metric / target), skipped when the ratio is within 10 percent of 1
import math

def desired(current, metric, target, lo, hi, tolerance=0.1):
    ratio = metric / target
    if abs(ratio - 1) <= tolerance:
        return current
    return max(lo, min(hi, math.ceil(current * ratio)))

print("A web API scaled on CPU, target 60 percent")
for cpu in (30, 58, 90, 150):
    print(f"  CPU {cpu:3d}% on 4 pods -> {desired(4, cpu, 60, 2, 10)} pods")

print("An LLM service on 2 GPU pods: CPU stays low while the GPU is full")
low = desired(2, 20, 60, 1, 6)
print(f"  CPU 20% -> HPA on CPU goes from 2 pods to {low}, so it scales DOWN during the rush")
waiting = 48
print(f"  {waiting} requests waiting, target 8 per pod -> {desired(2, waiting / 2, 8, 1, 6)} pods")
load_minutes, gpu_nodes_free = 4, 2
print(f"  each new pod loads the model for {load_minutes} min and needs a free GPU node, {gpu_nodes_free} are free")
print("  so set minReplicas for the busy hour, and scale on queue depth, not CPU")
