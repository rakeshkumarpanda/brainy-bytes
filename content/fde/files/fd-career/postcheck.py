# 6.5 The FDE career path
# Example "postcheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Is this job post a real FDE role or a relabelled sales role? Count signals, pull out the travel figure, decide.
import re

REAL = ["production code", "customer's infrastructure", "deploy", "own the outcome", "product team", "roadmap"]
SALES = ["quota", "commission", "pipeline", "win the deal", "pre-sales", "upsell"]

def check_post(post):
    text = post.lower()
    real = [w for w in REAL if w in text]
    sales = [w for w in SALES if w in text]
    travel = re.search(r"(\d+)\s*(?:-|to)?\s*(\d+)?\s*(?:%|percent) travel", text)
    if "quota" in sales or len(sales) >= 2:
        verdict = "relabelled sales role"
    elif len(real) >= 3:
        verdict = "real FDE role"
    else:
        verdict = "unclear, ask in the interview"
    return verdict, real, sales, travel.group(0) if travel else "not stated"

posts = {
    "Post A": "Write production code on the customer's infrastructure, deploy agents and own the outcome. "
              "Feed lessons to the product team. 25 to 50 percent travel.",
    "Post B": "Forward deployed engineer. Carry a quota, build the pipeline and run demos to win the deal. "
              "Commission paid quarterly.",
    "Post C": "Forward deployed engineer working with customers on AI. Deploy our tools.",
}
for name, post in posts.items():
    verdict, real, sales, travel = check_post(post)
    print(f"{name}: {verdict}")
    print(f"   real signals {len(real)}: {', '.join(real) or 'none'}")
    print(f"   sales signals {len(sales)}: {', '.join(sales) or 'none'}   travel: {travel}")
