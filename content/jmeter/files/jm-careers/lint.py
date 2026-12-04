# 5.1 Tools, projects and careers in performance testing
# Example "lint" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# A tiny plan checker: read a .jmx and warn about things the JMeter best practices advise against
import xml.etree.ElementTree as ET
jmx = """<jmeterTestPlan><hashTree>
  <ThreadGroup testname="Shoppers" enabled="true"><stringProp name="ThreadGroup.num_threads">200</stringProp></ThreadGroup>
  <HTTPSamplerProxy testname="Home" enabled="true"><stringProp name="HTTPSampler.domain">shop.example.com</stringProp></HTTPSamplerProxy>
  <BeanShellPreProcessor testname="Make id" enabled="true"/>
  <ResultCollector guiclass="ViewResultsFullVisualizer" testname="View Results Tree" enabled="true"/>
  <ResultCollector guiclass="SummaryReport" testname="Summary Report" enabled="false"/>
</hashTree></jmeterTestPlan>"""
root = ET.fromstring(jmx)
for el in root.iter():
    on = el.get("enabled") != "false"
    name = el.get("testname")
    if on and el.get("guiclass") in ("ViewResultsFullVisualizer", "TableVisualizer"):
        print("WARN", name, ": heavy listener, disable it for load tests")
    if on and el.tag.startswith("BeanShell"):
        print("WARN", name, ": BeanShell, use JSR223 with Groovy")
    if el.get("name") == "HTTPSampler.domain" and el.text and "${" not in el.text:
        print("WARN host", el.text, ": hard coded, use HTTP Request Defaults with ${__P(host)}")
    if el.get("name") == "ThreadGroup.num_threads" and el.text.isdigit():
        print("WARN threads", el.text, ": fixed number, use ${__P(users,...)}")
