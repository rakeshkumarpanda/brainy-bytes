# 1.3 Onsite, travel and ambiguity
# Example "travel" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# What a posted travel range means in days away from home, for a year of 230 working days
WORKING_DAYS = 230
posts = {
    "Palantir FDSE": (0.25, 0.50),
    "OpenAI FDE": (0.00, 0.50),
    "Cohere FDE": (0.20, 0.40),
}
for name, (low, high) in posts.items():
    print(f"{name:14s} {low * WORKING_DAYS:5.0f} to {high * WORKING_DAYS:5.0f} days a year away")
weeks = 52
print("Databricks, one trip every 4 to 8 weeks:", weeks // 8, "to", weeks // 4, "trips a year")
