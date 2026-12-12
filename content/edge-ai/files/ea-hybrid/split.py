# 1.1 Hybrid edge and cloud: cascades, routers and split computing
# Example "split" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Split computing: run the first layers on the device, send the middle tensor, finish in the cloud
layers = [("conv1", 6.0, 800), ("conv2", 5.0, 400), ("conv3", 4.0, 200), ("conv4", 4.0, 50), ("head", 1.0, 4)]
# (name, ms on device, KB of output); the cloud finishes any layer in 0.5 ms
uplink_mbps, rtt_ms, input_kb = 10, 40, 1500

def total(cut):
    dev = sum(l[1] for l in layers[:cut])
    sent_kb = input_kb if cut == 0 else layers[cut - 1][2]
    if cut == len(layers):
        return dev, 0
    net = sent_kb * 8 / uplink_mbps + rtt_ms
    return dev + net + 0.5 * (len(layers) - cut), sent_kb

for cut in range(len(layers) + 1):
    t, kb = total(cut)
    where = "all in the cloud" if cut == 0 else "all on the device" if cut == len(layers) else f"cut after {layers[cut - 1][0]}"
    print(f"{where:22s} {t:7.1f} ms, sends {kb:5d} KB")
