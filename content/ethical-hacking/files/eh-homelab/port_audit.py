# 2.2 Your home defence lab: VirtualBox, Wazuh, Sysmon, Suricata and safe training apps
# Example "port_audit" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Audit "docker ps" style port lists: a practice app should listen on 127.0.0.1 only, never on every interface.
ports = [
    ("juice-shop", "127.0.0.1:3000->3000/tcp"),
    ("dvwa", "0.0.0.0:4280->80/tcp"),
    ("wazuh-dashboard", "0.0.0.0:443->5601/tcp"),
    ("notes-app", "[::]:8080->8080/tcp"),
]

for name, mapping in ports:
    bind = mapping.rsplit(":", 1)[0]
    if bind in ("127.0.0.1", "[::1]"):
        verdict = "ok: only this computer can reach it"
    else:
        verdict = "OPEN to the network: bind it to 127.0.0.1 or firewall it"
    print(f"{name:16s} {mapping:28s} {verdict}")
