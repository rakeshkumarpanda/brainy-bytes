# 2.2 Threat modelling AI systems: STRIDE, trust boundaries and ATLAS
# Example "stride" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# STRIDE for each part of a small RAG chatbot: which threats apply, and one defence for each
STRIDE = {
    "S": ("Spoofing", "strong login for users and services"),
    "T": ("Tampering", "sign documents and model files, check hashes"),
    "R": ("Repudiation", "keep tamper evident logs of prompts and tool calls"),
    "I": ("Information disclosure", "access control on documents, output filters"),
    "D": ("Denial of service", "rate limits and token caps"),
    "E": ("Elevation of privilege", "least privilege tools, human approval"),
}
parts = {
    "user": "S R",
    "document store": "T I",
    "LLM": "T I D",
    "tool: send email": "E R",
}
for part, letters in parts.items():
    print(part)
    for L in letters.split():
        name, fix = STRIDE[L]
        print(f"   {name:24s} -> {fix}")
