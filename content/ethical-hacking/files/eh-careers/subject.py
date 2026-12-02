# 2.3 Careers, certifications and revision: your path in defensive security
# Example "subject" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# The whole Ethical Hacking (Defence) subject at a glance: chapters per section
sections = [("1 Foundations", 4), ("2 Web defence", 10), ("3 Network defence", 4), ("4 Identity and endpoint", 6),
            ("5 Security operations", 7), ("6 Cloud, devices and crypto", 5), ("7 Purple teaming and programmes", 5)]
total = 0
for name, n in sections:
    total += n
    print(f"{name:34} {'#' * n} {n}")
print("total chapters:", total)
