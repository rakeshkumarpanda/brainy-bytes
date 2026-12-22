# 1.2 The engagement life cycle
# Example "plan90" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Does the plan fit a 90 day sprint to production? Add up the phases in working weeks and calendar days
phases = [("Scope", 2), ("Validate", 4), ("Deliver", 5), ("Hand over", 1)]
total_weeks = 0
for name, weeks in phases:
    total_weeks += weeks
    print(f"{name:10s} {weeks} weeks, running total {total_weeks} weeks = {total_weeks * 7} days")
days = total_weeks * 7
print("Fits in 90 days" if days <= 90 else f"Over by {days - 90} days, cut scope or merge phases")
