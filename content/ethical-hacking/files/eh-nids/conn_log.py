# 1.2 Network detection with Suricata and Zeek: alerts, logs and hunting patterns
# Example "conn_log" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Zeek conn.log style records: find long lived and very large outbound connections (made up records)
conns = [  # (uid, orig_h, resp_h, resp_p, duration_s, orig_bytes, resp_bytes)
    ("C1", "10.0.4.21", "198.51.100.9", 443, 2.1, 900, 52_000),
    ("C2", "10.0.4.21", "203.0.113.50", 443, 14_400.0, 3_200, 4_100),
    ("C3", "10.0.3.30", "192.0.2.80", 443, 610.0, 2_400_000_000, 9_000),
    ("C4", "10.0.4.40", "198.51.100.9", 443, 0.8, 700, 30_000),
]
for uid, src, dst, port, dur, out_b, in_b in conns:
    notes = []
    if dur > 3600:
        notes.append(f"long connection ({dur/3600:.1f} h)")
    if out_b > 100_000_000 and out_b > 10 * in_b:
        notes.append(f"large upload ({out_b/1e9:.1f} GB out)")
    if notes:
        print(uid, src, "->", f"{dst}:{port}", "|", ", ".join(notes))
