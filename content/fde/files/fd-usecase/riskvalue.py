# 2.3 Choosing the use case and the business case
# Example "riskvalue" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Risk adjusted value: the same accuracy is fine in one flow and costly in another, because errors cost different amounts
flows = [
    # (flow, tasks a month, value of a correct answer, error rate, cost of one error)
    ("FAQ answers", 10000, 1.5, 0.05, 2),
    ("Refund decisions", 2000, 6.0, 0.05, 150),
    ("Refunds with a human check on the top 20 percent", 2000, 4.0, 0.01, 150),
]
for name, tasks, gain, err, cost in flows:
    value = tasks * (1 - err) * gain
    loss = tasks * err * cost
    print(f"{name:48s} value {value:8,.0f}  error cost {loss:7,.0f}  net {value - loss:8,.0f}")
