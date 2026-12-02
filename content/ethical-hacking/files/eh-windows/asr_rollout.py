# 1.3 Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging
# Example "asr_rollout" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Rolling out attack surface reduction rules safely: audit first, then block where few real apps are affected (made up counts)
audit_hits = {"Block Office apps from creating child processes": {"WINWORD.EXE -> legacy_addin.exe": 3},
              "Block credential stealing from LSASS": {},
              "Block executable content from email and webmail": {},
              "Block Win32 API calls from Office macros": {"EXCEL.EXE finance_tool.xlsm": 41}}
for rule, hits in audit_hits.items():
    total = sum(hits.values())
    if total == 0:
        plan = "no real apps affected -> switch to Block"
    elif total < 10:
        plan = f"{total} hits from one known app -> add a narrow exclusion, then Block"
    else:
        plan = f"{total} hits -> keep Audit or Warn, ask the owners to fix the workflow"
    print(f"{rule}: {plan}")
