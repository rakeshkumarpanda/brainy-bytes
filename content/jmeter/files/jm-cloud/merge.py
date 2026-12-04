# 4.1 JMeter in the cloud: engines, Kubernetes, Azure and AWS
# Example "merge" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Merge the CSV results of several engines into one file: keep the header of the first file only
engines = {
    "engine1.jtl": ["timeStamp,elapsed,label,success", "1700000000000,21,Home,true", "1700000000300,22,Search,true"],
    "engine2.jtl": ["timeStamp,elapsed,label,success", "1700000000100,20,Home,true"],
    "engine3.jtl": ["timeStamp,elapsed,label,success", "1700000000200,23,Search,false"],
}
merged = []
for i, (name, lines) in enumerate(engines.items()):
    merged += lines if i == 0 else lines[1:]
for line in merged:
    print(line)
print(len(merged) - 1, "samples. Now run: jmeter -g all.jtl -o report")
