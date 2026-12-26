# 8.3 Chat and presence
# Example "sync" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A phone comes back after three weeks. What does it load?
chats = {f"chat{n}": 120 + 35 * n for n in range(1, 41)}       # the last number in each chat, on the server
phone = {name: last - missed for (name, last), missed in zip(chats.items(), [0] * 20 + [3] * 10 + [400] * 10)}
PAGE = 30

everything = sum(chats[c] - phone[c] for c in chats)
changed = {c: chats[c] - phone[c] for c in chats if chats[c] > phone[c]}
first = {c: min(PAGE, missed) for c, missed in changed.items()}
print(f"{len(chats)} chats, {len(changed)} of them have news")
print(f"everything that was missed: {everything:,} messages")
print(f"last page of each changed chat: {sum(first.values())} messages")
c = "chat40"
print(f"{c}: phone has up to {phone[c]}, server has up to {chats[c]}")
print(f"  load {chats[c] - PAGE + 1} to {chats[c]} now, and remember the hole {phone[c] + 1} to {chats[c] - PAGE}")
