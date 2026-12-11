# 3.1 Edge AI case studies: phones, homes, PCs, farms and roads
# Example "wake" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Why a wake word runs on the device: compare always streaming audio with listening locally
hours_per_day = 24
kbps = 32                                # compressed speech audio
stream_gb = kbps * 1000 / 8 * 3600 * hours_per_day / 1e9
wake_events = 20                         # times a day the wake word is heard
clip_s = 8
local_gb = kbps * 1000 / 8 * clip_s * wake_events / 1e9
print(f"stream everything: {stream_gb:.2f} GB per device per day")
print(f"send only after the wake word: {local_gb * 1000:.2f} MB per device per day")
print(f"for 10 million devices that is {stream_gb * 1e7 / 1e6:,.1f} PB against {local_gb * 1e7 / 1e3:,.1f} TB per day")
