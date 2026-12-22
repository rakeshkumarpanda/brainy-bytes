# 4.7 Data pipelines for FDEs
# Example "cdc" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Change data capture: apply a change log (like Debezium events) and compare with polling on updated_at
log = [  # op: r = snapshot read, c = create, u = update, d = delete. lsn is the position in the database log
    {"lsn": 100, "op": "r", "after": {"id": 1, "status": "pending"}},
    {"lsn": 101, "op": "r", "after": {"id": 2, "status": "pending"}},
    {"lsn": 205, "op": "u", "before": {"id": 1, "status": "pending"}, "after": {"id": 1, "status": "approved"}},
    {"lsn": 206, "op": "u", "before": {"id": 1, "status": "approved"}, "after": {"id": 1, "status": "paid"}},
    {"lsn": 207, "op": "c", "after": {"id": 3, "status": "pending"}},
    {"lsn": 208, "op": "d", "before": {"id": 2, "status": "pending"}},
]

target, applied_lsn, history = {}, 0, []
def apply(event):
    global applied_lsn
    if event["lsn"] <= applied_lsn:          # replayed after a restart: already applied, skip
        return "skip"
    if event["op"] == "d":
        target.pop(event["before"]["id"], None)
    else:
        target[event["after"]["id"]] = event["after"]["status"]
    history.append((event["lsn"], event["op"], event.get("after", event.get("before"))["id"]))
    applied_lsn = event["lsn"]
    return "applied"

for e in log:
    apply(e)
print("after the log:", target, "position", applied_lsn)
print("replay of the last 3 events:", [apply(e) for e in log[-3:]])
print("every change kept:", history)

# Polling on updated_at sees only the latest state at each poll, so two things go missing
poll_1 = {1: "pending", 2: "pending"}
poll_2 = {1: "paid", 3: "pending"}           # row 2 is simply gone from the source table
print("polling saw for row 1:", [poll_1[1], poll_2[1]], " the 'approved' step is lost")
print("polling knows row 2 was deleted:", False, " it cannot tell a delete from a row it did not ask for")
