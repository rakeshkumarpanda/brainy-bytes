# 2.2 Edge vision: real time detection on cameras and boards
# Example "pipeline" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Run camera, model and drawing as a pipeline: each stage works on a different frame at the same time
stages = {"capture and resize": 6.0, "model": 22.0, "post process and draw": 5.0}   # ms per frame

serial = sum(stages.values())
pipelined = max(stages.values())                     # the slowest stage sets the pace
print(f"one after another: {serial:.0f} ms per frame = {1000 / serial:.1f} fps")
print(f"as a pipeline:     {pipelined:.0f} ms per frame = {1000 / pipelined:.1f} fps")
print(f"each frame still takes {serial:.0f} ms from camera to screen (the latency)")
