# 2.3 Database testing with JDBC
# Example "rows" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How the JDBC Request turns a SELECT into variables with Variable Names "pid,pname"
rows = [(1, "Blue Pen"), (2, "Notebook"), (6, "Crayons")]
names = ["pid", "pname"]
vars_ = {}
for col, name in enumerate(names):
    if not name:
        continue
    vars_[f"{name}_#"] = str(len(rows))
    for r, row in enumerate(rows, 1):
        vars_[f"{name}_{r}"] = str(row[col])
for k, v in vars_.items():
    print(k, "=", v)
