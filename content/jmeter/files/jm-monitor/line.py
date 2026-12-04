# 2.2 Live monitoring with InfluxDB and Grafana
# Example "line" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Read one InfluxDB line the way the database does: measurement, tags, fields, time
line = "jmeter,application=brainyshop,transaction=Product,statut=ko count=3,avg=22.0,min=22.0,max=22.0 1796347407612000000"
head, fields, stamp = line.split(" ")
measurement, *tags = head.split(",")
print("measurement:", measurement)
print("tags       :", dict(t.split("=") for t in tags))
print("fields     :", {k: float(v) for k, v in (f.split("=") for f in fields.split(","))})
print("time (s)   :", int(stamp) // 10**9)
