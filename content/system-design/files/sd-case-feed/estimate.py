# 8.2 News feed and notifications
# Example "estimate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The feed in numbers: is it cheaper to deliver every post or to collect at every reading?
people = 100_000_000                 # open the app on a normal day
opens = 10                           # feeds opened by each of them per day
posts = 20_000_000                   # new posts per day
followers = follows = 200            # on average
DAY = 86_400

reads = people * opens / DAY
writes = posts / DAY
deliver = writes * followers
collect = reads * follows
print(f"feeds opened      {reads:12,.0f} per second, {reads * 5:12,.0f} in the busy hour")
print(f"new posts         {writes:12,.0f} per second, {writes * 5:12,.0f} in the busy hour")
print(f"deliver: writes   {deliver:12,.0f} per second, {deliver * 5:12,.0f} in the busy hour")
print(f"collect: looks    {collect:12,.0f} per second, {collect * 5:12,.0f} in the busy hour")
print(f"collecting is {collect / deliver:.0f} times as much work")
print(f"stored feeds      {people * 800 * 16 / 1e12:.2f} TB for 800 entries of 16 bytes each")
