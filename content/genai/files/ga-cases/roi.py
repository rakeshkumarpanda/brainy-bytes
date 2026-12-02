# 2.2 Case studies: GenAI in the real world
# Example "roi" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A simple business case for a support assistant
tickets_per_month = 40_000
share_handled = 0.5                 # half the tickets solved without a person
minutes_saved = 8                   # agent minutes saved per handled ticket
agent_cost_per_hour = 6.0           # dollars, example value
llm_cost_per_ticket = 0.03          # dollars
build_cost = 30_000                 # one time, dollars

handled = tickets_per_month * share_handled
saving = handled * minutes_saved / 60 * agent_cost_per_hour
running = tickets_per_month * llm_cost_per_ticket
net = saving - running
print(f"monthly saving ${saving:,.0f}, running cost ${running:,.0f}, net ${net:,.0f}")
print(f"pays back the build in {build_cost / net:.1f} months")
