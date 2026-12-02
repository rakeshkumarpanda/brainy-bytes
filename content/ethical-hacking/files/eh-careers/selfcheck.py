# 2.3 Careers, certifications and revision: your path in defensive security
# Example "selfcheck" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Rate yourself 1 to 5 per section and find where to revise first (made up ratings)
ratings = {"Foundations": 4, "Web defence": 3, "Network defence": 4, "Identity and endpoint": 2,
           "Security operations": 3, "Cloud, devices and crypto": 2, "Purple and programmes": 4}
order = sorted(ratings.items(), key=lambda kv: kv[1])
print("revise first:", ", ".join(k for k, v in order if v <= 2))
print(f"average confidence: {sum(ratings.values()) / len(ratings):.1f} / 5")
