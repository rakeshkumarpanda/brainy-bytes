# 2.2 Live monitoring with InfluxDB and Grafana
# Example "window" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# One line per label per interval: how many writes a test makes
labels, statuses, interval, minutes = 12, 3, 5, 60      # all, ok, ko per label
writes = minutes * 60 // interval
lines_per_write = labels * statuses + 3 + 1             # plus all/all, errors and the thread line, roughly
print("writes:", writes, " lines per write about", lines_per_write, " lines in total about", writes * lines_per_write)
