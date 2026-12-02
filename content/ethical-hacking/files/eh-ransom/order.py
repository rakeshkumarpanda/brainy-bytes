# 2.3 Ransomware readiness: prevention, backups, early detection and recovery
# Example "order" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Restore services in the right order: each one only after the things it needs (made up dependencies)
needs = {"web shop": ["SQL", "DNS"], "SQL": ["AD", "DNS"], "email": ["AD", "DNS"],
         "AD": [], "payroll app": ["SQL"], "DNS": ["AD"]}
done = []
while len(done) < len(needs):
    for service, deps in needs.items():
        if service not in done and all(d in done for d in deps):
            done.append(service)
            print(f"{len(done)}. restore {service}" + (f" (needs {', '.join(deps)})" if deps else " (needs nothing)"))
