# 1.1 What a forward deployed engineer is
# Example "hours" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Where the week goes: a software engineer and an FDE, using the ranges PostHog publishes
week_hours = 40
roles = {"Software engineer": (0.10, 0.20), "Forward deployed engineer": (0.60, 0.80)}
for role, (low, high) in roles.items():
    print(f"{role:26s} {low * week_hours:4.0f} to {high * week_hours:4.0f} hours a week with customers")
