# 1.1 What performance testing is and why it matters
# Example "lost" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# A shop gets 10,000 visitors an hour. If a page gets slower, more people leave.
visitors = 10000
for load_s, leave_pct in [(1, 10), (3, 13.2), (5, 18)]:   # made up bounce rates for practice
    stay = visitors * (100 - leave_pct) / 100
    print(f"page loads in {load_s} s: {leave_pct:4.1f}% leave, {stay:7.0f} visitors stay")
