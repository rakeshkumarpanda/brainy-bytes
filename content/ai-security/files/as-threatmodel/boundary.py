# 2.2 Threat modelling AI systems: STRIDE, trust boundaries and ATLAS
# Example "boundary" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Find every data flow that crosses a trust boundary: those are where checks must go
zone = {"user": "internet", "web page": "internet", "app": "company", "LLM API": "vendor", "vector DB": "company"}
flows = [("user", "app"), ("app", "LLM API"), ("web page", "app"), ("app", "vector DB"), ("LLM API", "app")]
for a, b in flows:
    cross = zone[a] != zone[b]
    print(f"{a:9s} -> {b:9s} {'CROSSES ' + zone[a] + ' to ' + zone[b] if cross else 'same zone'}")
print("checks needed:", sum(zone[a] != zone[b] for a, b in flows))
