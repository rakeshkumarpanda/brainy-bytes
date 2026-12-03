# 1.1 Install Java and JMeter on Windows, macOS and Linux
# Example "javaver" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Which Java works with which JMeter?
need = {"5.6.3": 8, "6.0 (in development)": 17}
installed = 21
for jm, minimum in need.items():
    print(f"JMeter {jm:22s} needs Java {minimum}+ -> Java {installed} OK? {installed >= minimum}")
