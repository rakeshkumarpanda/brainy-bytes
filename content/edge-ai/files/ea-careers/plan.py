# 3.2 Careers in edge AI, and revision
# Example "plan" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A 12 week plan that walks through the six parts of this subject, then two weeks for a portfolio project
parts = ["Foundations", "Small models", "Compression",
         "ONNX and runtimes", "Deploying on devices", "Production and careers"]
for week in range(1, 13):
    if week <= 10:
        print("week", week, "->", parts[(week - 1) * len(parts) // 10])
    else:
        print("week", week, "-> portfolio project and mock interviews")
