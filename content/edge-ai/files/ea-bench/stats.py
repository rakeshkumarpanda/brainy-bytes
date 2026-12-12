# 3.2 Benchmarking on devices: latency, heat, energy and accuracy
# Example "stats" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Turn raw timings into honest numbers: drop the warm up, then median and tail percentiles
import numpy as np

rng = np.random.default_rng(4)
times = np.concatenate([[38.0, 21.5, 14.9],                          # first runs: setup, caches, shader compile
                        rng.normal(9.0, 0.4, 297) + (rng.random(297) < 0.03) * rng.uniform(5, 15, 297)])
steady = times[3:]
print(f"mean of everything: {times.mean():.2f} ms   (pulled up by warm up and hiccups)")
print(f"median after warm up: {np.median(steady):.2f} ms")
for q in [90, 99]:
    print(f"p{q}: {np.percentile(steady, q):.2f} ms")
print(f"runs slower than 16.7 ms (a dropped frame at 60 fps): {(steady > 16.7).sum()} of {steady.size}")
