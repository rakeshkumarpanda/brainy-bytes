# 8.3 Chat and presence
# Example "estimate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Chat in numbers: asking all the time against keeping a line open.
people = 100_000_000            # write or read on a normal day
online = 20_000_000             # have the app open at the same moment in the evening
messages = 40                   # sent by each person per day
DAY = 86_400

polls = online / 2                                 # everybody asks every 2 seconds
sent = people * messages / DAY * 5                 # busy hour
print(f"questions by polling  {polls:12,.0f} per second, {polls / 3000:,.0f} app servers")
print(f"messages              {sent:12,.0f} per second in the busy hour")
print(f"questions without any news: {1 - sent / polls:.1%}")
print(f"open lines            {online:12,} on {online / 100_000:,.0f} gateways of 100,000 lines")
print(f"signs of life         {online / 30:12,.0f} per second, one per line every 30 seconds")
size = people * messages * 200
print(f"text per day          {size / 1e12:.1f} TB, per year with 3 copies {size * 365 * 3 / 1e12:,.0f} TB")
