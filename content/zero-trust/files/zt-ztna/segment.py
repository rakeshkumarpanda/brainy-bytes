ALLOW = {("web", "api", 443), ("api", "db", 5432), ("backup", "db", 5432)}

def flow_ok(src, dst, port):
    return (src, dst, port) in ALLOW

tests = [("web", "api", 443), ("web", "db", 5432), ("api", "db", 5432), ("web", "backup", 22)]
for src, dst, port in tests:
    print(f"{src:6} -> {dst:6} :{port:<5} {'allow' if flow_ok(src, dst, port) else 'drop and alert'}")
