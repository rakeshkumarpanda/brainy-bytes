# 1.1 What edge AI is: AI on the device in your hand
# Example "trip" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Cloud or edge? Add up the time for one request both ways.
def cloud_ms(data_kb, upload_mbps, rtt_ms, server_ms):
    upload = data_kb * 8 / (upload_mbps * 1000) * 1000   # kilobytes to kilobits, then to milliseconds
    return rtt_ms + upload + server_ms

def edge_ms(device_ms):
    return device_ms

photo_kb = 300           # one camera photo, compressed
for name, mbps, rtt in [("home wifi", 50, 20), ("4G", 10, 50), ("weak signal", 1, 150)]:
    c = cloud_ms(photo_kb, mbps, rtt, server_ms=15)
    e = edge_ms(device_ms=40)
    winner = "edge" if e < c else "cloud"
    print(f"{name:12s} cloud {c:6.1f} ms   edge {e:5.1f} ms   faster: {winner}")
