# 2.2 IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring
# Example "exposure" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Which of our devices answer on industrial ports from the internet? (made up scan of our own addresses)
OT_PORTS = {502: "Modbus", 102: "S7comm", 20000: "DNP3", 44818: "EtherNet/IP", 47808: "BACnet"}
seen = [("198.51.100.10", 443), ("198.51.100.11", 502), ("198.51.100.12", 47808), ("198.51.100.13", 22)]
for ip, port in seen:
    if port in OT_PORTS:
        print(f"{ip:15} port {port:5} {OT_PORTS[port]:11} EXPOSED: remove from the internet, use VPN or a jump host")
    else:
        print(f"{ip:15} port {port:5} {'':11} review as normal IT")
