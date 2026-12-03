# 1.3 ISO/IEC 42001 and the AI standards family
# Example "pdca" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Plan, Do, Check, Act: the loop that every ISO management system follows
loop = {
    "Plan": "Set AI policy, objectives, risks and controls",
    "Do": "Run the controls: impact assessments, data checks, monitoring",
    "Check": "Internal audit, metrics, management review",
    "Act": "Fix nonconformities and improve",
}
for step, what in loop.items():
    print(step.ljust(6), what)
