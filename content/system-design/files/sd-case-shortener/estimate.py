# 8.1 URL shortener and pastebin
# Example "estimate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The shortener in numbers. Everything in the first block is an assumption that you should say aloud.
new_links_a_month = 100_000_000
clicks_per_link = 100
bytes_per_link = 500
years = 5

DAY = 86_400
writes = new_links_a_month / (30 * DAY)
reads = writes * clicks_per_link
links = new_links_a_month * 12 * years
print(f"new links   {writes:8,.0f} per second")
print(f"clicks      {reads:8,.0f} per second, {reads * 5:,.0f} in the busy hour")
print(f"links kept  {links / 1e9:8,.0f} billion after {years} years, {links * bytes_per_link / 1e12:.0f} TB")
print()
print("length   possible codes   used after five years   one guess in ... is right")
for length in (5, 6, 7, 8, 11):
    codes = 62 ** length
    used = links / codes
    print(f"{length:6d}   {codes:14.2e}   {min(used, 1):21.4%}   {'every one' if used >= 1 else format(1 / used, ',.0f')}")
