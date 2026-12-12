# 2.1 TinyML: neural networks on microcontrollers
# Example "battery" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Battery life of a sensor that wakes up, listens, runs a model and sleeps again
def days(battery_mah, volts, active_mw, sleep_mw, active_share):
    avg_mw = active_mw * active_share + sleep_mw * (1 - active_share)
    hours = battery_mah * volts / avg_mw
    return hours / 24

for share in [1.0, 0.1, 0.01]:
    print(f"awake {share * 100:5.1f}% of the time: {days(220, 3.0, 30, 0.01, share):7.1f} days on a coin cell")
