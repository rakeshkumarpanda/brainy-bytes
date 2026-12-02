# 1.3 Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging
# Example "exposure" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Which computers expose risky Windows services to the internet? (made up scan of your own address range)
RISKY = {3389: "RDP", 445: "SMB", 5985: "WinRM", 135: "RPC"}
seen = [("vpn-gw", 443, True), ("app-01", 3389, True), ("file-01", 445, False), ("hr-pc-12", 3389, False),
        ("old-srv", 445, True), ("web-02", 443, True)]
for host, port, internet in seen:
    if port in RISKY and internet:
        print(f"URGENT {host}: {RISKY[port]} ({port}) reachable from the internet -> close it, use VPN or a gateway")
    elif port in RISKY:
        print(f"ok     {host}: {RISKY[port]} only inside the network, still limit who can reach it")
