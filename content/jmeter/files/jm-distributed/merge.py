# 2.1 Distributed testing
# Example "merge" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Independent CLI runs on many machines, then one report: join the CSV files and keep one header
a = ["timeStamp,elapsed,label,success", "1000,21,Home,true", "1100,22,Search,true"]
b = ["timeStamp,elapsed,label,success", "1005,23,Home,true", "1120,800,Search,false"]
merged = a[:1] + a[1:] + b[1:]
for line in merged:
    print(line)
print("rows:", len(merged) - 1, "-> then: jmeter -g merged.jtl -o report")
