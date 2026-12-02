# 2.2 Your home defence lab: VirtualBox, Wazuh, Sysmon, Suricata and safe training apps
# Example "ram_plan" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Will my lab fit in my laptop's memory? Leave room for the laptop itself.
LAPTOP_RAM_GB = 16
HOST_NEEDS_GB = 4            # Windows or macOS plus a browser

lab = [
    ("Wazuh server (Ubuntu)", 8),
    ("Windows 11 evaluation with Sysmon", 4),
    ("Ubuntu target with Juice Shop", 2),
]

used = HOST_NEEDS_GB
for name, gb in lab:
    used += gb
    print(f"{name:36s} {gb:2d} GB   running total {used:2d} GB")
free = LAPTOP_RAM_GB - used
print("fits" if free >= 0 else "does not fit", f"(spare: {free} GB)")
print("Tip: run fewer machines at once, or give the Wazuh server the most memory.")
