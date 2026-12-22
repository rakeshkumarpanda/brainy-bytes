# 6.4 Build vs custom: what to productise and what to throw away
# Example "ratio" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Reuse ratio per engagement and the monthly upkeep of everything custom
engagements = [("Bank", 2, 8), ("Hospital", 5, 5), ("Retailer", 7, 3), ("Insurer", 8, 2), ("Logistics", 9, 2)]
HOURS_PER_CUSTOM_MODULE = 4   # made up hours a month to keep one custom module working

load = 0
for name, shared, custom in engagements:
    ratio = shared / (shared + custom)
    load += custom * HOURS_PER_CUSTOM_MODULE
    print(f"{name:10s} reuse {ratio:4.0%}  custom upkeep now {load:3d} hours a month")
print(f"With no reuse at all, the same work would carry {sum(s + c for _, s, c in engagements) * HOURS_PER_CUSTOM_MODULE} hours a month")
