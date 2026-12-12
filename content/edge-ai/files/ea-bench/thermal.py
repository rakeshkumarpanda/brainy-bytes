# 3.2 Benchmarking on devices: latency, heat, energy and accuracy
# Example "thermal" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A phone gets warm and slows down: simulate 10 minutes of steady use
import numpy as np

temp, t_ms, log = 30.0, 9.0, []
for minute in range(11):
    if temp > 42:                      # above this the phone lowers its clock speed
        t_ms *= 1.12
    log.append((minute, temp, t_ms))
    temp += 3.0 if temp < 45 else 0.3  # heats up, then levels off as the clock drops
for minute, temp, t in log:
    print(f"minute {minute:2d}: {temp:5.1f} C, {t:5.2f} ms per run, {1000 / t:6.1f} runs per second")
