# 1.2 Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging
# Example "sysctl_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Compare kernel network and memory settings with a hardened baseline (made up current values)
current = {"net.ipv4.ip_forward": 1, "net.ipv4.tcp_syncookies": 1, "kernel.randomize_va_space": 2,
           "net.ipv4.conf.all.accept_redirects": 1, "net.ipv4.conf.all.rp_filter": 0, "fs.suid_dumpable": 2}
baseline = {"net.ipv4.ip_forward": (0, "not a router, so do not forward packets"),
            "net.ipv4.tcp_syncookies": (1, "survive floods of half open connections"),
            "kernel.randomize_va_space": (2, "full address randomisation"),
            "net.ipv4.conf.all.accept_redirects": (0, "ignore ICMP redirects that change routes"),
            "net.ipv4.conf.all.rp_filter": (1, "drop packets with spoofed source addresses"),
            "fs.suid_dumpable": (0, "no memory dumps from privileged programs")}
bad = 0
for key, (want, why) in baseline.items():
    if current[key] != want:
        bad += 1
        print(f"set {key} = {want}   ({why})")
print(f"{bad} of {len(baseline)} settings to change. Put them in /etc/sysctl.d/99-hardening.conf and run sysctl --system")
