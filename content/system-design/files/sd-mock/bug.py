# 8.16 Mock interviews and the final exam
# Example "bug" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The debug round. The report of single days does not fit the report of the month. The program is given, the fault is not.
import random

def day_report(sales, day):                       # sales are (minute since the start of the month, cents)
    start, end = day * 1440, (day + 1) * 1440
    return sum(cents for minute, cents in sales if start <= minute <= end)

def month_report(sales):
    return sum(cents for _, cents in sales)

def wrong(sales):                                 # the complaint, written as a question with yes or no
    return sum(day_report(sales, d) for d in range(30)) != month_report(sales)

random.seed(4)
sales = [(random.randrange(30 * 1440), random.randrange(100, 9000)) for _ in range(4000)]
print("month:", month_report(sales), " sum of days:", sum(day_report(sales, d) for d in range(30)))

small, looks = sales, 0                           # cut in half while one half still shows the fault
while len(small) > 1:
    half = len(small) // 2
    small = small[:half] if wrong(small[:half]) else small[half:]
    looks += 1
minute, cents = small[0]
print("after", looks, "cuts one sale is left:", small[0], " minute", minute, "=", minute // 1440, "x 1440 +", minute % 1440)
print("day", minute // 1440 - 1, "counts", day_report(small, minute // 1440 - 1), " day", minute // 1440, "counts", day_report(small, minute // 1440))
print("sales at midnight in all:", sum(m % 1440 == 0 for m, _ in sales))
