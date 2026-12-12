# 2.1 Edge MLOps: shipping and watching models on device fleets
# Example "rollout" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A staged rollout that stops itself when the new model crashes or slows down too often
stages = [0.01, 0.05, 0.20, 0.50, 1.00]
baseline_crash, baseline_ms = 0.002, 18.0
observed = [(0.002, 18.5), (0.0025, 18.9), (0.009, 19.2)]   # what telemetry showed at each stage

for share, (crash, ms) in zip(stages, observed):
    ok = crash <= baseline_crash * 1.5 and ms <= baseline_ms * 1.1
    print(f"{share:5.0%} of devices: crash rate {crash:.2%}, median {ms} ms -> {'continue' if ok else 'HALT and roll back'}")
    if not ok:
        break
