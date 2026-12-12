# 1.1 MCP: one standard plug for tools
# Example "glue" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Count the connectors a company must build, with and without one shared protocol.
apps = ["chat app", "code editor", "support bot", "phone app"]
tools = ["GitHub", "calendar", "database", "drive", "weather", "tickets"]

custom = 0
for app in apps:
    for tool in tools:
        custom += 1          # one hand made connector for every pair

with_mcp = len(apps) + len(tools)   # each app has one MCP client, each tool one MCP server
print("without a standard:", custom, "connectors")
print("with MCP:", with_mcp, "pieces")
print("saved:", custom - with_mcp)
