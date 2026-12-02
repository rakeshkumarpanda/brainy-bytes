# 2.1 Injection defence: parameterised queries, safe commands and detection (OWASP A05:2025)
# Example "shell_split" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Why programs should not hand a glued command line to a shell: even a harmless file name is misread
import shlex

filename = "my report 2026.pdf"
glued = "convert " + filename + " out.png"        # one string, split by the shell's rules
print("glued string is split into:", shlex.split(glued))
print("the program would look for files: my, report, 2026.pdf")

safe_args = ["convert", filename, "out.png"]      # a list: each item is exactly one argument
print("argument list keeps it whole:", safe_args)
print("In real code: subprocess.run(safe_args) with no shell, or better, a library call instead of a command.")
